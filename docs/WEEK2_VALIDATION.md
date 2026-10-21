# Week 2 execution and acceptance record

Processing and tests ran on 2026-10-21; final review and publication work resumed on 2026-10-22 after an automatic approval-review usage limit interrupted further commands. The already-running job finished successfully. No processing was restarted from scratch on resumption.

Branch: `Week-2-Data-Preprocessing`, based on merged Week 1 work at `origin/main` (`ec3fef7`). Git rejects the spaces in the requested branch title. No remote history was rewritten and no Week 2 work is pushed directly to main. Commit messages use ordinary sentences without prefixes.

## Executed checks

- Read the proposal and Week 1 baseline; inspected Git, sources, Python dependencies and host resources before preprocessing.
- Profiled all 24 source files and 12,713,564 rows independently in bounded batches. Strict CSV parsing completed without malformed-row errors. All target values matched the explicit mappings.
- Verified every source SHA-256 against the original Week 1 inventory, then rechecked source hashes during output validation. No original files were moved, edited or deleted.
- Saved per-column quality summaries, original-to-normalized schemas, numeric/categorical statistics, approximate numeric cardinalities, duplicate fingerprints, label counts, class percentages and split distributions.
- Preserved every original record across active splits and the explicit UNSW overlap quarantine. No class balancing, majority deletion or synthetic resampling occurred.
- Verified record IDs are unique and all original rows are accounted for. Exact and rounded predictor-group overlap across active splits is zero for all three datasets. This is a fingerprint-defined check, not proof of exhaustive near-neighbor or host/time isolation.
- Rebuilt split assignments and compared every saved record: zero membership mismatches. Every observed class occurs in train, validation and test for each dataset, although rare-class support remains small.
- Independently checked each output's original label against its binary target, multiclass name and numeric ID: zero mismatches and zero null targets.
- Fitted supervised preprocessing on training only and separate autoencoder preprocessing on eligible benign training only. Checked unscaled and scaled transformation outputs over every active split row for both artifacts. Reloaded each saved joblib artifact and checked dimensions and finite outputs.
- `python -m pytest -q`: **19 passed, 0 failed, 0 errors, 0 skipped**. Tests cover cleaning, source preservation, aliases/unknown labels, grouped splitting, original-test quarantine, training-only fit guards, reload, feature order and a synthetic end-to-end run. Results: `reports/week2/test_validation.json`.
- `uv pip check`: all 63 installed packages compatible. Added disk-backed analysis and notebook tools; existing Week 1 package versions were not upgraded. Syntax compilation passed.
- Executed all three notebooks: 16 code cells in total, three rendered plots, no execution failures. Executed copies remain ignored under `tmp/executed_notebooks`; tracked notebooks have no outputs. Plots were visually inspected on 2026-10-22. Their class imbalance and source-label encoding artifacts reflect the actual data.

## Produced outputs

| Dataset | Train | Validation | Test | Quarantine | Supervised output features |
|---|---:|---:|---:|---:|---:|
| CICIDS2017 | 1,981,489 | 429,878 | 419,376 | 0 | 76 |
| CSE-CIC-IDS2018 | 6,623,747 | 1,577,379 | 1,424,022 | 0 | 79 |
| UNSW-NB15 | 99,248 | 24,983 | 82,332 | 51,110 | 185 |

Parquet split files are under `data/processed/<dataset>/`; cleaned chunks are under `data/interim/<dataset>/`. Each split contains both targets and original-label/source metadata, avoiding duplicate copies for binary versus multiclass tasks. `artifacts/preprocessing/<dataset>/supervised.joblib` supplies Week 3 preprocessing. The benign-only artifact is `autoencoder.joblib`; its eligible training populations are 1,595,305, 4,174,617 and 41,744 rows respectively. Benign subsets are implemented filtered views, not redundant physical copies. No autoencoder was trained.

All raw/intermediate/processed files, joblib artifacts, caches, local kernels and executed notebook outputs are ignored. Only source, configuration, unexecuted notebooks, aggregate reports/mappings/manifests and documentation are intended for Git. Dataset redistribution and LFS policy remain unchanged from Week 1. A clone does not contain the data or fitted artifacts.

## Completion checklist

- [x] Locate and profile all three datasets.
- [x] Implement and document reproducible cleaning, row accounting and feature decisions.
- [x] Preserve raw files, original labels and source-record traceability.
- [x] Produce explicit binary/multiclass mappings; unknown labels fail rather than default to benign.
- [x] Audit duplicates/leakage and generate reproducible grouped splits.
- [x] Measure class imbalance without resampling.
- [x] Implement normal-only selection and fit independent benign-only transformations.
- [x] Save and reload training-only transformation artifacts.
- [x] Create and execute functional notebooks; run automated tests.
- [x] Validate output counts, hashes, mappings and group boundaries.
- [x] Update preprocessing, quality, feature, setup, dataset and timeline documentation.

Publication is reviewed after these checks; commit hashes and verified remote state are recorded in the final delivery report.

## Remaining limitations and Week 3 decisions

No label name remains unmapped. Matching predictor groups can contain conflicting valid source labels; these remain visible, are never relabeled, and do not enter benign-only fitting. Their true ground truth cannot be resolved from the available derivative files. Exact download provenance and some units remain unverified. Missing timestamps and host fields prevent a defensible chronological/host-generalization claim. Group splitting is within-benchmark evaluation, and the rounded fingerprint heuristic is not exhaustive near-duplicate detection.

Mean imputation and standardization are documented baselines; heavy missing sentinel fractions and skew warrant training-only evaluation later. Constant features are retained in the fixed contract and reported. Rare classes, including only 11 CICIDS2017 Heartbleed observations, cannot yield stable evaluation estimates. UNSW's quarantine changes the effective training population, limiting comparisons to published original-split scores.

Week 3 should choose a resource-appropriate supervised training strategy, compare baseline models on the validation split, report per-class support and metrics, and reserve final test data. The proposed unseen-category protocol must exclude the full held-out category from supervised training/tuning and refit preprocessing; the current splits are not claimed to demonstrate unseen-attack detection. Models, SHAP integration, web services, database and live capture remain later work.
