# Processed data

Week 2 outputs are organized as `<dataset>/train.parquet`, `validation.parquet`, `test.parquet` and `manifest.json`. UNSW additionally preserves excluded training/test overlaps in `quarantine_overlap.parquet`. Records include source traceability, original labels and both targets. Source hashes, transformations, seed and split policy are recorded in manifests. Files here are ignored; aggregate manifests are also tracked under `reports/week2/`. Reusable code lives in `src/data_preprocessing/`.
