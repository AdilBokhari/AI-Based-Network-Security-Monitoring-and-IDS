# Source modules

`data_preprocessing/` (Week 2): cleaning, splits and train-only transformations.
`feature_extraction/` (Weeks 2 and 7): feature contract and later live extraction.
`models/` (Week 3): supervised models and common verification/metadata utilities.
`anomaly_detection/` (Week 4): normal-only autoencoder training, calibration and inference.
`hybrid_ids/` (Week 5): frozen component references, separate transformations, transparent fusion, evaluation, SHAP and report generation.
`evaluation/` (Weeks 3-8): metrics and experiment reporting.

Week 2 implements `data_preprocessing/` with reusable profiling, cleaning, label validation, grouped splitting, feature diagnostics and training-only transformations. Git does not track empty directories. Fitted preprocessing artifacts go under ignored `artifacts/preprocessing/`, not here.

Week 3 implements `models/`: Week 2 contract verification, full-row transformed memory maps, RF/native XGBoost training, training-only weights, validation selection, explicit metrics, repeated model-only timing, serialized artifact/schema guards, resumable experiments and notebook reports. See [MODEL_TRAINING.md](../docs/MODEL_TRAINING.md). Full supervised artifacts are local under ignored `models/supervised/`; safe aggregate metadata is tracked under `results/model_evaluation/`.

Week 4 implements `anomaly_detection/`: verified benign-only preparation/scaling, dense PyTorch autoencoders, early-stopping/checkpoints, consistent per-record MSE, normal-only primary and separately labeled secondary threshold calibration, full binary/category evaluation, saved bundles, cleaned-frame inference and notebook reporting. It reuses Week 2 transformations and Week 3 verification/metadata utilities without changing those modules. See [AUTOENCODER_ANOMALY_DETECTION.md](../docs/AUTOENCODER_ANOMALY_DETECTION.md). Model/prediction binaries stay under ignored `models/anomaly_detection/`; aggregate records belong in `results/anomaly_detection/`.

Week 5 implements `hybrid_ids/`: `loader.py` verifies frozen model/preprocessing references; `pipeline.py` provides cleaned-frame component/category outputs and binary inference; `fusion.py` defines 14 groups and validation-only selection; `evaluate.py` reuses explicit binary metrics; `experiment.py` performs resumable full-population comparisons and timing; `explainability.py` explains actual tree outputs with independent additivity checks; `report.py` displays saved evidence. Local reference-based configurations, predictions and SHAP arrays are under ignored `models/hybrid_ids/`. Safe aggregates are under `results/hybrid_ids/`. See [HYBRID_IDS.md](../docs/HYBRID_IDS.md). No Week 2-4 source module was changed for integration.

Week 6 places application code in `backend/` and `frontend/`, keeping these frozen offline ML modules unchanged. The backend model service verifies references and calls `HybridPipeline.predict` and `explain_model`; HTTP routes do not duplicate fusion/model algorithms. PostgreSQL persistence, authentication, application schemas and controlled inference lifecycle are separate from model-training code. See [BACKEND_API.md](../docs/BACKEND_API.md).

Week 7 adds `traffic_capture/`: portable classic-PCAP parsing, explicit Linux/optional Windows capture, shared header parsing, bounded bidirectional moments/expiry, dataset-specific closed compatibility gates, an authenticated API-only worker/client and bounded batching/retries. It imports no ML training or database modules. Native headers are stored separately from prepared model inputs; no capture-derived model vector is emitted while parity remains unverified. See [LIVE_TRAFFIC_CAPTURE.md](../docs/LIVE_TRAFFIC_CAPTURE.md) and [FLOW_EXTRACTION.md](../docs/FLOW_EXTRACTION.md).
