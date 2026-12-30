# Local dose for multiple targets

Use this CPU model to study dose at and immediately around synthetic target volumes. It takes all targets for one case together. You get dose samples in Gy, target statistics and the effect of small translations in a fixed field. It does not generate a whole-head dose map, a beam plan, a clinical DICOM file or an estimate of brain V12.

## Quick start for an agent

Run from the root of a fresh checkout. Python 3.13, NumPy and SciPy are sufficient. After installation, inference is offline. The included numeric tree ensemble does not need pickle, a model server, an account or a GPU.

```sh
python -m pip install -r local69/requirements.txt
python -m local69 --demo --out demo5
python -m local69 --spheres local69/seven.json --out seven
python -m local69 --spheres local69/seven.json --offset 0.3 0 0 --out shifted
```

Each call prints a JSON object. The optional output directory must be new. It receives the same object as `metrics.json`, plus `points.npz` with numerical arrays. Use a private local directory outside the checkout for any sensitive input or output. The example contains invented spheres only.

A short task you can give an agent:

> Use Kiragroh/dose-atlas, module local69. Run the synthetic seven-target example offline. Give me the model version, profile factor, D98, D2, sampled maximum and V100 for each target, then repeat at +0.3 mm along x. Keep the dose fixed and report paired differences. Label the results as simulations. Do not send the geometry to any service.

## Two input formats

* With `--spheres file.json`, supply a JSON array with one row per target, each `[x_mm, y_mm, z_mm, radius_mm, rx_Gy]`. Sampling uses 0.25 mm cells. Coordinates are Cartesian in one common frame.
* With `--input targets.npz`, supply real-valued NumPy arrays. Use `rx` of shape (K,), plus `q0`, `w0`, …, `q{K-1}`, `w{K-1}`. Each q is an N × 3 array of physical xyz points in mm. Each w is a length-N vector of positive volume weights in mm³. Include all targets, without additional structures. Use a consistent sampling rule, preferably 0.25 mm quadrature with partial volumes. Keep the original coordinates and translations in the same frame. Use trusted local files.

The study included 2–11 targets, single-fraction prescriptions of 15–24 Gy and individual volumes of approximately 0.013–10.879 cm³. The interface enforces these bounds. Inputs within the bounds may still represent unfamiliar geometries. Prescription and geometry must be specified explicitly for custom cases.

## Reading the result

```python
import numpy as np
from local69 import load

sim = load("targets.npz")
baseline = sim.summary()
shifted = sim.summary((0.3, 0, 0))
dose_gy = sim.values(0)  # one value per input point in q0
with np.load("seven/points.npz", allow_pickle=False) as data:
    print(data["d0"].shape, data["q0"].shape)
```

The output arrays `q{i}` are the actual evaluation coordinates, including the offset. `d{i}` contains dose in Gy in matching order. `w{i}` contains unchanged volume weights. Indices start at zero. Reuse the original input when evaluating another offset. Displacements move the sampling locations by at most 1 mm in Euclidean length. The field and calibration stay fixed.

D98, D50 and D2 use the first sorted dose where cumulative target weight reaches 2%, 50% and 98%. V100 is the percentage of target weight at or above the prescribed dose. The sampled maximum depends on the points supplied. It is neither the maximum of an entire plan nor a clinical constraint.

## Model card · local69-profile1

The model was fit on **69 multi-target treatment courses with 313 target volumes**. Several plan files can contribute to one course. The 100 regression trees estimate relative dose from 14 geometry and relative prescription features. Pointwise squared error was used for fitting. A global scalar matches mean plan V100 in the training data. Predicted 0.5 mm local fields are smoothed with a 0.4 mm Gaussian and sampled by trilinear interpolation. The model has no direct input for beam geometry, planning preferences or prescription isodose.

For 5–11 targets prescribed a common 18 or 20 Gy, an exploratory profile adjusts the excess above 103% of prescription. The factor is computed once on the unshifted targets. For every other input the factor is one.

```text
r = median over targets of (sampled peak / prescription)
k = clip((1.3883398506376479 - 1.03) / max(r - 1.03, 0.05), 0.6, 1.8)
output = dose + (k - 1) * max(dose - 1.03 * prescription, 0)
```

The constant is the median plan ratio in the 12 eligible training courses. This transform preserves membership at the prescription threshold. It cannot infer target-specific peak location or reconstruct an individual planner's preferences.

**Evidence and limits.** In five course-level folds both the estimator and the reference ratio excluded the test course. Across the 12 eligible courses, absolute error in sampled target maximum averaged 1.07 Gy when averaged within each course first. This diagnostic used 2,800 sampled points per target. The rule was chosen after reviewing the data, so the estimate is exploratory and needs independent evaluation. No claim is made for clinical use, physical dose transport, achievable optimization, whole-brain coverage or treatment delivery.

The checked-in JSON consists of tree split indices, thresholds, child indices, leaf values and global parameters. It excludes training examples, identifiers, per-case results and DICOM data. The loader checks its SHA-256 against the version in the module. Each response records that digest and the profile factor. For the existing interactive full-field workflow see the [main documentation](../README.md).
