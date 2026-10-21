# Dataset access

Raw bytes remain in the original three top-level folders. `datasets.json` maps stable dataset IDs to paths relative to the repository root; absolute paths are also supported by the inspection script. No duplicate downloads, copies or moves were made. These folders are external to Git even though they reside inside this workspace.

See [dataset documentation](../docs/DATASETS.md) and the per-file [inventory](../docs/dataset_inventory.json). On another machine, obtain permitted copies from the documented sources, preserve their original filenames, and edit the local path manifest if needed. Official downloads may differ from these variants: compare SHA-256 values, schemas and counts before claiming reproduction. A clone does not contain the datasets.

`raw/` is reserved for future local raw storage; `processed/` is for derived data. Never modify raw files in preprocessing. Keep generated data and trained models out of Git.

Week 2 uses ignored `interim/<dataset>/` for cleaned chunks and `processed/<dataset>/` for train/validation/test Parquet outputs. UNSW also has an overlap quarantine. Both targets share each split file; benign-only data is a documented filtered view. See [preprocessing instructions](../docs/DATA_PREPROCESSING.md) before regeneration. Aggregate artifact manifests are versioned under `reports/week2/`.
