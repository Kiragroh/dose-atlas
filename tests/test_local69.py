"""Synthetic-only tests for the standalone local field."""

import json
import subprocess
import sys

import numpy as np
import pytest

import local69


def test_study_roundtrip(tmp_path):
    spheres = [[-12, 0, 3, 3, 18], [12, 0, 7, 4, 20]]
    model = local69.spheres(spheres)
    assert model.factor == 1
    inp = tmp_path / "source.npz"
    (a, b), (c, d) = model.targets
    np.savez(inp, rx=model.rx, q0=a, w0=b, q1=c, w1=d)
    dst = tmp_path / "trial"
    cmd = [
        sys.executable,
        "-m",
        "local69",
        "--input",
        str(inp),
        "--out",
        str(dst),
        "--offset",
        "0",
        "0",
        "0.3",
    ]
    stdout = subprocess.check_output(cmd)
    assert json.loads(stdout) == json.loads((dst / "metrics.json").read_text())
    assert json.loads(stdout)["research_only"]
    with np.load(dst / "points.npz", allow_pickle=False) as out:
        np.testing.assert_allclose(out["q0"], a + [0, 0, 0.3])
        np.testing.assert_allclose(out["d1"], model.values(1, [0, 0, 0.3]))
    assert subprocess.run(cmd, capture_output=True, check=False).returncode != 0
    for v in ([0, 0, 1.1], [1, 1, 0], [np.nan, 0, 0]):
        with pytest.raises(ValueError):
            model.values(0, v)


def test_profile_preserves_threshold():
    sim = local69.spheres(
        [
            [-20, 0, 0, 3, 20],
            [0, 20, 5, 4, 20],
            [20, 1, -2, 3.5, 20],
            [12, -20, 18, 4, 20],
            [-15, 10, 20, 2.4, 20],
        ]
    )
    assert sim.factor == 1.8
    for i, record in enumerate(sim.summary()):
        origin, patch = sim.patches[i]
        raw = local69.sample_patch(patch, origin, sim.targets[i][0])
        dose = sim.values(i)
        np.testing.assert_array_equal(raw >= 20, dose >= 20)
        np.testing.assert_allclose(raw[raw <= 20.6], dose[raw <= 20.6])
        assert (
            record["D98_Gy"]
            <= record["D50_Gy"]
            <= record["D2_Gy"]
            <= record["sampled_max_Gy"]
        )
    assert sim.summary()[0]["sampled_max_Gy"] == pytest.approx(26.6180853, abs=0.005)


def test_bad_inputs_and_corrupt_weights(monkeypatch):
    for row in ([1, 0, 0, 3, 10], [0, 0, 1, 0.1, 20], [0, 0, 1, np.nan, 20]):
        with pytest.raises(ValueError):
            local69.spheres([row, [20, 0, 0, 4, 20]])
    with pytest.raises(ValueError):
        local69.spheres([[0, 0, 0, 3, 20]])
    monkeypatch.setattr(local69, "SHA256", "0" * 64)
    with pytest.raises(ValueError, match="checksum"):
        local69.spheres([[-10, 0, 0, 3, 20], [10, 0, 0, 3, 20]])
