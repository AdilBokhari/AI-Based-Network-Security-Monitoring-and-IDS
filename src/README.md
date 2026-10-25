# Planned source modules

`data_preprocessing/` (Week 2): cleaning, splits and train-only transformations.
`feature_extraction/` (Weeks 2 and 7): feature contract and later live extraction.
`models/` (Weeks 3-5): supervised models, autoencoder and hybrid decisions.
`evaluation/` (Weeks 3-8): metrics and experiment reporting.

Week 2 implements `data_preprocessing/` with reusable profiling, cleaning, label validation, grouped splitting, feature diagnostics and training-only transformations. Git does not track empty directories. Fitted preprocessing artifacts go under ignored `artifacts/preprocessing/`, not here.

Week 3 implements `models/`: Week 2 contract verification, full-row transformed memory maps, RF/native XGBoost training, training-only weights, validation selection, explicit metrics, repeated model-only timing, serialized artifact/schema guards, resumable experiments and notebook reports. Later autoencoder/hybrid components remain future work. See [MODEL_TRAINING.md](../docs/MODEL_TRAINING.md). Full supervised artifacts are local under ignored `models/supervised/`; safe aggregate metadata is tracked under `results/model_evaluation/`.
