# Validation scope

Run `.venv/Scripts/python.exe -m pytest -q` from the project root. Week 2 tests use small synthetic fixtures and cover numeric cleaning, row/source preservation, label allowlists, unknown targets, duplicate grouping, deterministic splits, official-test overlap quarantine, training-only transformations, artifact reload and end-to-end manifests. Full datasets are not required by the tests.

For full local-output verification, run `scripts/validate_preprocessing.py --dataset <dataset>` separately. This recomputes source/output hashes and split membership and checks group overlap. No intrusion-detection estimator is trained by these checks.
