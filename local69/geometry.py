"""Research-only dose prediction from weighted physical target points (xyz in mm, quadrature weights in mm³). No clinical/TPS or network access."""

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.special import softmax

FEAT = [
    "occupancy_0.85",
    "occupancy_1.7",
    "occupancy_3.4",
    "slope_1.7",
    "relative_fill",
    "gap_mm",
    "sphere2_mm",
    "surround",
    "radius_mm",
    "log_volume",
    "log_count",
    "nearest_radius_normalized",
    "dose_blend",
    "gradient_ratio",
]


class FieldGeometry:
    def __init__(self, shapes, rx):
        self.rx = np.asarray(rx, dtype=float)
        if not (
            len(shapes) == len(rx) > 0
            and np.all(np.isfinite(self.rx))
            and np.min(self.rx) > 0
        ):
            raise ValueError("Provide one positive prescription per target.")
        self.center = []
        self.radius = []
        self.parts = []
        for p, w in shapes:
            if not (
                p.ndim == 2
                and p.shape == (len(w), 3)
                and np.isfinite(p).all()
                and np.isfinite(w).all()
                and (w > 0).all()
            ):
                raise ValueError("Bad geometry or quadrature")
            self.center.append(np.average(p, axis=0, weights=w))
            self.radius.append((3 * w.sum() / (4 * np.pi)) ** (1 / 3))
            lo = np.floor(2 * p.min(0)) / 2 - 12.0
            hi = np.ceil(2 * p.max(0)) / 2 + 12
            size = tuple(np.rint((hi - lo) * 2 + 1).astype(int))
            if max(size) > 600 or np.prod(size) > 12000000:
                raise ValueError("Target extent exceeds the implementation limit")
            q = (p - lo) * 2
            v = np.floor(q).astype(int)
            t = q - v
            m = np.zeros(size, np.float32)
            for step in np.ndindex(2, 2, 2):
                ix = v + step
                np.add.at(m, tuple(ix.T), w * 8 * np.where(step, t, 1 - t).prod(1))
            assert np.isclose(m.sum() * 0.125, w.sum(), rtol=2e-5)
            gs = [
                gaussian_filter(m, x * 2, mode="constant", truncate=3.45)
                for x in [0.85, 1.7, 3.4]
            ]
            gs.append(np.sqrt(sum(x * x for x in np.gradient(gs[1], 0.5))))
            self.parts.append((lo, hi, gs))
        self.center = np.array(self.center)
        self.radius = np.array(self.radius)
        self.total = 4 * np.pi / 3 * np.sum(self.radius**3) / 1000

    def design(self, x):
        x = np.asarray(x, float)
        assert len(x) > 0 and x.shape == (len(x), 3) and np.isfinite(x).all()
        a = np.zeros((len(x), 4), np.float32)
        b = np.zeros((len(x), len(self.rx)), np.float32)
        dis = np.empty_like(b)
        for j, (lo, hi, g) in enumerate(self.parts):
            use = np.all((x >= lo) & (x <= hi), axis=1)
            dis[:, j] = np.linalg.norm(x - self.center[j], axis=1) - self.radius[j]
            if use.any():
                ix = ((x[use] - lo) * 2).T
                for m, gg in enumerate(g):
                    val = map_coordinates(
                        gg, ix, order=1, prefilter=False, mode="constant"
                    )
                    a[use, m] += val
                    if m == 1:
                        b[use, j] = val
        # The geometry determines the local prescription scale everywhere. No measured dose is fed back.
        near = softmax(-dis / 1.5, axis=1)
        b += 0.005 * near
        b /= b.sum(1, keepdims=True)
        sc = b @ self.rx
        rg = b @ self.radius
        sd = dis.min(1)
        sd2 = (
            np.partition(dis, 1, axis=1)[:, 1]
            if dis.shape[1] > 1
            else np.full(len(x), 100)
        )
        extras = np.exp(-np.maximum(dis, 0) / 7.0).sum(1)
        by = np.maximum(rg, 0.4)
        feat = np.column_stack(
            [
                a,
                a[:, 0] / (0.005 + a[:, 2]),
                sd,
                sd2,
                extras,
                rg,
                np.full(len(x), np.log1p(self.total)),
                np.full(len(x), np.log1p(len(self.rx))),
                sd / by,
                sc / np.mean(self.rx),
                a[:, 3] / (0.01 + a[:, 1]),
            ]
        ).astype(np.float32)
        assert feat.shape[1] == len(FEAT) and np.isfinite(feat).all()
        return feat, sc


def coords(p, margin=3.5, step=0.5):
    lo = np.floor(p.min(0) / step) * step - margin
    hi = np.ceil(p.max(0) / step) * step + margin
    shape = tuple(np.rint((hi - lo) / step + 1).astype(int))
    return lo, shape, np.indices(shape).reshape(3, -1).T * step + lo


def regress(model, x):
    return np.clip(model.predict(x), 0, 1.8)


def localpatch(model, f, scale, shape, sigma=0.4):
    return gaussian_filter(
        (regress(model, f) * scale).reshape(shape),
        sigma / 0.5,
        mode="nearest",
        truncate=3.0,
    )


def sample_patch(arr, lo, xyz):
    ix = (np.asarray(xyz) - lo) * 2
    if not np.all((ix >= 3.0) & (ix <= np.array(arr.shape) - 4.0)):
        raise ValueError("Outside verified interpolation support")
    return map_coordinates(
        arr, ix.T, order=1, mode="constant", cval=np.nan, prefilter=False
    )
