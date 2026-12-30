# Dose Atlas agent entry point

For quick research simulations of 2–11 cranial targets use [local69](local69/README.md) from the repository root. Start with `python -m pip install -r local69/requirements.txt` in a dedicated Python 3.13 environment. Then run `python -m local69 --spheres local69/seven.json --out example7` or pass one complete set of weighted target points with `--input`. Use a new directory for each run. stdout and metrics.json contain summary statistics. points.npz contains the coordinates, volume weights and predicted dose in Gy.

Always state the model version, profile factor, input prescription, geometry and any sampling offset. For artificial examples label the geometry as simulated. For custom cases do not infer missing prescription or target identity. Keep clinical files, geometries and dose predictions out of the repository and off external services.

This is a research approximation. Only target-local samples are supported. Do not extrapolate to a whole-head dose map, V12, deliverability or clinical decisions. The interactive GUI uses its own full-field model. Keep the two workflows separate. After editing local69 run `python -m pytest -q tests/test_local69.py` with the development dependencies installed.
