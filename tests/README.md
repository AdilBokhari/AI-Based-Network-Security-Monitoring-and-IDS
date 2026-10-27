# Validation scope

Run `.venv/Scripts/python.exe -m pytest -q` from the project root. Week 2 tests use small synthetic fixtures and cover numeric cleaning, row/source preservation, label allowlists, unknown targets, duplicate grouping, deterministic splits, official-test overlap quarantine, training-only transformations, artifact reload and end-to-end manifests. Full datasets are not required by the tests.

For full local-output verification, run `scripts/validate_preprocessing.py --dataset <dataset>` separately. This recomputes source/output hashes and split membership and checks group overlap. No intrusion-detection estimator is trained by these checks.

Week 3 adds synthetic training tests for Random Forest and XGBoost, binary/multiclass probability shapes, both weighting modes, fixed-seed reproducibility, validation-only selection, known confusion/FPR/AUC/AP values, undefined/missing-class metrics, split/hash/label guards, feature order, mapping validation, serialization/corruption handling and inference timing. Run the same full pytest command; real datasets are not required. `scripts/validate_week3.py` separately audits the 24 local final models, recomputes every full-test metric and validates the executed notebook outputs. It requires the local model/data artifacts; it does not tune models.
