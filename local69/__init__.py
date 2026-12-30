"""Local multi-target research simulator. No clinical use."""

import hashlib
import json
from pathlib import Path

import numpy as np

from .geometry import FEAT, FieldGeometry, coords, localpatch, sample_patch

SHA256 = "e3714b210c8ad40c24489f90fc9a8c17cfa985c10ebf1cf1f257f7f521dace32"


class _Forest:
    """Numeric tree traversal for finite inputs. No pickle or runtime downloads."""

    def __init__(self):
        raw = Path(__file__).with_name("forest.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != SHA256:
            raise ValueError("Unexpected local69 model checksum")
        self.card = json.loads(raw)
        if self.card["features"] != FEAT or self.card["step_mm"] != 0.5:
            raise ValueError("Unexpected feature schema or spacing")

    def predict(self, x):
        y = np.full(len(x), self.card["intercept"])
        # Cast before comparing with the original double-precision split thresholds.
        columns = np.ascontiguousarray(x.T, dtype=np.float64)
        rows = np.arange(len(x))

        def add(tree, index, ids):
            node = tree[index]
            if len(node) == 1:
                y[ids] += node[0]
                return
            j, threshold, left, right = node
            mask = columns[j, ids] <= threshold
            if mask.any():
                add(tree, left, ids[mask])
            if not mask.all():
                add(tree, right, ids[~mask])

        for tree in self.card["trees"]:
            add(tree, 0, rows)
        return y


def profile_factor(rx, peaks, ratio):
    if len(rx) < 5 or np.ptp(rx) != 0 or rx[0] not in (18, 20):
        return 1.0
    excess = np.median(peaks / rx) - 1.03
    return float(np.clip((ratio - 1.03) / max(excess, 0.05), 0.6, 1.8))


class Simulator:
    """Fit-free prediction from one complete set of targets in a shared mm frame."""

    def __init__(self, targets, rx):
        self.rx = np.asarray(rx, dtype=float).copy()
        if (
            self.rx.ndim != 1
            or len(targets) != len(self.rx)
            or not 2 <= len(targets) <= 11
            or not np.all((self.rx >= 15) & (self.rx <= 24))
        ):
            raise ValueError(
                "Expected 2–11 targets, one single-fraction Rx of 15–24 Gy per target"
            )
        self.targets = []
        for xyz, weights in targets:
            p, w = np.array(xyz, float), np.array(weights, float)
            if (
                w.ndim != 1
                or p.shape != (w.size, 3)
                or not w.size
                or not np.isfinite(p).all()
                or not (w > 0).all()
                or not 13 <= w.sum() <= 10879
                or np.max(np.ptp(p, axis=0)) > 100
            ):
                raise ValueError(
                    "Check xyz in mm and positive volume weights in mm³ (13–10879 mm³ per target)"
                )
            self.targets.append((p, w))
        model = _Forest()
        self.version = model.card["version"]
        geometry = FieldGeometry(self.targets, self.rx)
        self.patches = []
        peaks = []
        for p, _ in self.targets:
            origin, shape, points = coords(p)
            features, scale = geometry.design(points)
            patch = localpatch(model, features, scale, shape, model.card["sigma_mm"])
            patch *= model.card["scale"]
            self.patches.append((origin, patch))
            peaks.append(sample_patch(patch, origin, p).max())
        self.factor = profile_factor(
            self.rx, np.asarray(peaks), model.card["profile_peak"]
        )

    def values(self, index, offset=(0, 0, 0)):
        """Return Gy at the target's input points translated within a fixed field."""
        offset = np.asarray(offset, dtype=float)
        if offset.shape != (3,) or not np.linalg.norm(offset) <= 1.0:
            raise ValueError("Expected one finite xyz offset with length ≤ 1 mm")
        if not 0 <= index < len(self.targets):
            raise IndexError(index)
        origin, patch = self.patches[index]
        raw = sample_patch(patch, origin, self.targets[index][0] + offset)
        return raw + (self.factor - 1) * np.maximum(0, raw - 1.03 * self.rx[index])

    def summary(self, offset=(0, 0, 0)):
        """One record per target, listed in input order."""
        results = []
        for i, (_, w) in enumerate(self.targets):
            d = self.values(i, offset)
            idx = np.argsort(d)
            positions = np.searchsorted(
                w[idx].cumsum(), w.sum() * np.array([0.02, 0.50, 0.98])
            )
            d98, d50, d2 = d[idx[positions]]
            results.append(
                {
                    "index": i,
                    "rx_Gy": float(self.rx[i]),
                    "volume_cc": float(w.sum() / 1000),
                    "D98_Gy": float(d98),
                    "D50_Gy": float(d50),
                    "D2_Gy": float(d2),
                    "sampled_max_Gy": float(d.max()),
                    "V100_pct": float(100 * w[d >= self.rx[i]].sum() / w.sum()),
                }
            )
        return results


def load(path):
    with np.load(path, allow_pickle=False) as data:
        rx = data["rx"]
        if rx.ndim != 1 or not 2 <= len(rx) <= 11:
            raise ValueError("Expected a vector of 2–11 prescriptions")
        return Simulator([(data[f"q{i}"], data[f"w{i}"]) for i in range(len(rx))], rx)


def spheres(items):
    """Sample artificial spheres. Every item is [x_mm, y_mm, z_mm, radius_mm, rx_Gy]."""
    data = np.asarray(items, float)
    if (
        data.ndim != 2
        or data.shape[1] != 5
        or not 2 <= len(data) <= 11
        or not np.isfinite(data).all()
        or not np.all((data[:, 3] > 0) & (data[:, 3] <= 14))
    ):
        raise ValueError("Expected 2–11 finite [x,y,z,radius,rx] rows in mm and Gy")
    targets = []
    for x, y, z, radius, _ in data:
        axis = np.arange(-np.ceil(radius * 4), np.ceil(radius * 4)) * 0.25 + 0.125
        grid = np.stack(np.meshgrid(axis, axis, axis, indexing="ij"), -1).reshape(-1, 3)
        p = grid[np.sum(grid**2, axis=1) <= radius**2] + [x, y, z]
        targets.append((p, np.full(len(p), 0.25**3)))
    return Simulator(targets, data[:, 4])
