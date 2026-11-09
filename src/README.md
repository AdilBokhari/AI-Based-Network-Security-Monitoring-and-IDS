# Planned source modules

`data_preprocessing/` (Week 2): cleaning, splits and train-only transformations.
`feature_extraction/` (Weeks 2 and 7): feature contract and later live extraction.
`models/` (Week 3): supervised models and common verification/metadata utilities.
`anomaly_detection/` (Week 4): normal-only autoencoder training, calibration and inference.
`evaluation/` (Weeks 3-8): metrics and experiment reporting.

Week 2 implements `data_preprocessing/` with reusable profiling, cleaning, label validation, grouped splitting, feature diagnostics and training-only transformations. Git does not track empty directories. Fitted preprocessing artifacts go under ignored `artifacts/preprocessing/`, not here.

Week 3 implements `models/`: Week 2 contract verification, full-row transformed memory maps, RF/native XGBoost training, training-only weights, validation selection, explicit metrics, repeated model-only timing, serialized artifact/schema guards, resumable experiments and notebook reports. See [MODEL_TRAINING.md](../docs/MODEL_TRAINING.md). Full supervised artifacts are local under ignored `models/supervised/`; safe aggregate metadata is tracked under `results/model_evaluation/`.

Week 4 implements `anomaly_detection/`: verified benign-only preparation/scaling, dense PyTorch autoencoders, early-stopping/checkpoints, consistent per-record MSE, normal-only primary and separately labeled secondary threshold calibration, full binary/category evaluation, saved bundles, cleaned-frame inference and notebook reporting. It reuses Week 2 transformations and Week 3 verification/metadata utilities without changing those modules. See [AUTOENCODER_ANOMALY_DETECTION.md](../docs/AUTOENCODER_ANOMALY_DETECTION.md). Model/prediction binaries stay under ignored `models/anomaly_detection/`; aggregate records belong in `results/anomaly_detection/`. Hybrid integration remains Week 5 work.
