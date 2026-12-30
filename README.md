![Dose Atlas — geometry to dose, built for research](docs/assets/dose-atlas-banner.png)

# Dose Atlas

**An interactive, geometry-based dose surrogate for exploratory cranial SRS analysis.**

[Try the hosted demo](https://dose-atlas.kiragroh.cloud/) · [Method](docs/METHOD.md) · [Model setup](docs/MODELS.md) · [Validation](docs/VALIDATION.md) · [Cite](CITATION.cff)

Turn selected target contours and an explicit prescription into an estimated three-dimensional dose field. Explore contours, dose views, per-target DVHs and dosimetric metrics; optionally compare a reference RTDOSE. The same computed field supplies the display, metrics and research export.

> **Research software, not a treatment planning system.** No beam optimization, physical transport calculation, learned OAR sparing, achievable-optimum claim, or clinical approval. Do not use estimated dose for treatment decisions.

![Conceptual workflow from contours and prescription through a learned surrogate to exploration](docs/assets/method-principle.png)

*AI-generated conceptual illustrations, not patient anatomy, application screenshots or measured results. The DVH sketch is illustrative; application DVHs are empirical voxel-based curves. CT/anatomical intensities are not model inputs.*

## Quick dose estimates for scripts and agents

The [local69 CPU simulator](local69/README.md) accepts synthetic spheres or weighted target points. It was trained on **69 multi-target courses with 313 targets**. It returns local dose samples, D98, D50, D2, sampled maxima and V100. Its exploratory high-dose profile is documented in the [model card](local69/README.md#model-card--local69-profile1).

    python -m pip install -r local69/requirements.txt
    python -m local69 --spheres local69/seven.json --out example7

The result is printed as JSON and saved with pointwise doses in the new directory. No model download or cloud account is required. The interactive full-field application described below uses its original weights. Use local69 only for target-local research.

## What is included?

- Local Python/FastAPI application with a browser GUI; German/English and light/dark modes.
- RTSTRUCT inspection, explicit target selection and per-target Rx; optional reference RTDOSE comparison.
- Axial dose/isodose views, interactive target geometry, DVHs, D98/D95/Dmean/D2/V100, domain-limited conformity/gradient/V12 metrics and exploratory ring analysis.
- Research RTDOSE/RTSTRUCT export after trained-model inference; synthetic privacy/geometry tests.
- Near-target HGB, spatial regularization, calibration source code and the separate experimental distal-model module.
- Original trained near-target model, hash-bound calibration and separate distal-model weights; a synthetic six-target GUI demo.

**Not included:** patient DICOMs, original case caches, credentials, clinical records or the private RN register. Structure-registered longitudinal sums and the RN head-grid integration are documented boundaries, not features of this standalone release. See [scope](docs/METHOD.md#longitudinal-rn-integration).

## Plan versus estimate

Development provenance: **DCA, single-isocenter, C-arm / TrueBeam, Brainlab Elements 4.5**. All ten RTPLAN exports report Brainlab DosePlanning **4.5.1.318**, one isocenter and dynamic rotating beams. DCA and TrueBeam are investigator-supplied provenance, not independently established by those tags.

![Eleven-target plan, held-out estimate and difference on the same four-target axial slice](docs/examples/example-a-slice.png)

![Local CI, GI, V12 and target D98 for all eleven targets](docs/examples/example-a-metrics.png)

**Real reference dose and patient-held-out prediction; synthetic CT-like background, not patient CT.** White contours are actual targets. The background carries no anatomical registration claim. Examples are selected by target multiplicity, not accuracy. All four metrics use full 3D volumes and common support; local V12 is not whole-brain V12. [Second example, definitions, CSVs and reproducibility](docs/EXAMPLES.md).

## Start locally

Python **3.13** recommended. On Windows:

```powershell
git clone https://github.com/Kiragroh/dose-atlas.git
cd dose-atlas
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-runtime.txt
.\.venv\Scripts\python -m uvicorn app:app --host 127.0.0.1 --port 18766 --no-access-log
```

On Linux/macOS use `python3.13 -m venv .venv` and `.venv/bin/python` instead. Open **http://127.0.0.1:18766** and choose **Synthetische Demo laden / Load synthetic demo**. Local use does not require a cloud account or GPU. Keep the service bound to loopback.

**The clone includes the original research weights** and matching calibration. Verify [artifact hashes and provenance](artifacts/MODEL_MANIFEST.json) before loading trusted joblib files. The GUI can infer from locally uploaded authorized contours. If weights are deliberately removed, only the synthetic demo falls back to an explicitly labelled analytic heuristic; real-case inference fails closed. [Model guide](docs/MODELS.md). Hosted uploads require an approved account.

## Research workflow

1. Load RTSTRUCT and optionally reference PLAN-RTDOSE in physical Gy.
2. Select the actual individual targets. Do not select a union and its constituent targets together.
3. Enter the prescription, check any dose-derived suggestion, and choose the model variant. Only one fraction is supported; the original development range was 18–20 Gy.
4. Inspect dose support, per-target curves and metrics. Missing support is unknown, not zero. V12 is not automatically whole-brain V12.
5. Export a clearly labelled research result. Original DICOM files are not modified.

Browser-side identifier removal is not certified anonymization. Geometry is still sensitive. Use local processing for clinical data unless your institution has explicitly authorized the destination and data transfer. Never attach patient cases to public issues.

## How it works

Eight geometry features describe target distance, size, proximity and multiplicity. A histogram gradient boosting regressor estimates prescription-normalized dose. CT, beams, MLCs and the reference dose are not inference features. Spatial regularization, empirical calibration and distal-dose extension are separate variants with separate evidence.

The original internal development series comprised **10 cases / 82 targets** with patient-wise leave-one-out evaluation. Raw target voxel MAE was **0.842 Gy**; 1-mm regularization changed it to **1.297 Gy**, while case-macro target D98 error changed from **1.877 to 0.422 Gy**. These describe raw versus regularized variants, not the additionally calibrated example variant. These are development-cohort findings, not external validation. See [validation and limitations](docs/VALIDATION.md).

## Test

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Some integration tests require Node.js; tests requiring private model weights or private fixtures explicitly skip when absent. A passing software suite is not clinical validation.

## Citation and reuse

MIT-licensed source. Use **Cite this repository**, pin the software version and commit, and record the model hash/variant used in your work. The initial release is **v0.1.0**, a research source prerelease; **no DOI has been assigned**. [CITATION.cff](CITATION.cff) uses the project contributor name, not an invented paper author list. A manuscript-ready Methods paragraph and exact variant distinctions are in [METHOD.md](docs/METHOD.md).

The banner and method illustration were generated with GPT Image using no patient inputs. [Prompts and provenance](docs/assets/PROVENANCE.md). This is a community research project, not an institutional or vendor endorsement.
