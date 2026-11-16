# Eight-week project timeline

The quoted objectives below transcribe the proposal's page 3 schedule. Tasks, deliverables, dependencies, checks and risks are proposed implementation refinements, not additional proposal claims.

## Week 1 - Requirements, literature review, datasets, environment

> Finalize system requirements, review related work, obtain relevant datasets, and set up the development environment.

Tasks/deliverables: requirements and architecture baseline; initial literature notes; immutable dataset references and inventory; isolated Python environment; pinned dependencies; repository and setup documentation.
Dependencies: proposal, existing datasets, network/package access and Git identity.
Validation: read full proposal; inventory all three datasets; import and numerical compatibility checks; inspect Git staging and verify pushed commit.
Risks: local variant provenance, redistribution terms, package compatibility and authentication.

## Week 2 - Data preprocessing

> Clean and preprocess the dataset, select relevant network-flow features, encode labels, and prepare training/testing data.

Tasks: full quality audit; normalize column/label names with recorded mappings; decide missing/nonfinite handling; leakage and duplicate review; choose split strategy; fit transformations only on training data.
Deliverables: preprocessing pipeline, data dictionary, versioned split manifests and quality report.
Dependencies: Week 1 inventory/environment and primary dataset access.
Validation: reproducible split hashes, no cross-split contamination, finite features, documented label counts and untouched raw hashes.
Risks: time/host leakage, rare-class loss, inconsistent encodings and units.

**Execution status (2026-10-22): Week 2 preprocessing completed.** All three datasets were independently profiled and prepared, with original raw hashes preserved. Training/validation/test outputs, source traceability, label maps, fitted supervised and benign-only transformers, three executable notebooks, and 19 passing synthetic tests are present. Exact and rounded predictor groups do not cross active splits. See [execution checks](WEEK2_VALIDATION.md), [measured data quality](DATA_QUALITY_REPORT.md), and [preprocessing instructions](DATA_PREPROCESSING.md).

Residual limitations are documented rather than treated as resolved: derivative download provenance, some feature units, source-label conflicts, rare-class uncertainty, and absent timestamp/host metadata. UNSW overlap quarantine preserves 51,110 original training rows outside fitting. No resampling or detection-model training occurred. Week 3 should load the saved splits and supervised transformer, compare Random Forest/XGBoost using validation data, and keep final test data untouched. At the end of Week 2, Weeks 3-8 were unimplemented; current Week 3 completion is recorded below.

## Week 3 - Supervised machine learning

> Train and evaluate supervised ML models such as Random Forest and XGBoost for benign and known attack classification.

Tasks: establish baselines; compare models; tune on validation data; record runtime and class metrics.
Deliverables: model artifacts, experiment configuration and evaluation report.
Dependencies: Week 2 frozen feature contract and splits.
Validation: accuracy, precision, recall, F1, FPR, ROC-AUC and inference time; per-class confusion matrix; untouched final test set.
Risks: imbalance, overfitting and misleading aggregate accuracy.

**Execution status (2026-10-25): Week 3 completed.** All three datasets support separately verified binary/multiclass experiments. The fixed validation-only search ran 48 full-training-population fits, retaining 24 Random Forest/XGBoost family/weighting models. No resampling or cross-dataset evaluation was performed. Full held-out tests, all required/additional/per-class metrics, class-weight comparisons, inference timings, artifacts and result-derived interpretations were verified. The primary notebook has 13 executed code cells and 96 saved plot outputs, with no error outputs. All 45 automated tests pass. Reloaded models reproduce their full-test metrics. See [training](MODEL_TRAINING.md), [evaluation](MODEL_EVALUATION.md) and [executed evidence](WEEK3_VALIDATION.md).

- [x] Reuse verified Week 2 splits, feature contracts and training-fitted preprocessing.
- [x] Train RF/XGBoost on all supported binary/multiclass tasks and compare unweighted/balanced configurations.
- [x] Select capacity and weighting with validation macro-F1; preserve natural evaluation distributions.
- [x] Evaluate full held-out tests and retain all metrics, reports, tables, plots and findings inside the executed notebook.
- [x] Save/reload models with schemas, mappings and reproducible metadata; complete synthetic and full-artifact audits.
- [x] Update documentation from measured results.

At Week 3 completion, autoencoder training was the next stage. Its completed normal-only baseline is recorded below. Current Week 3 known-class models include proposed holdout categories and cannot serve unchanged as unseen-attack baselines; a separately frozen supervised exclusion/refit protocol remains pending.


## Week 4 - Anomaly detection

> Develop and evaluate the autoencoder-based anomaly detection model for identifying unusual or previously unseen network traffic.

Tasks: select PyTorch runtime; train on designated normal data; calibrate reconstruction threshold on validation data; evaluate withheld attack.
Deliverables: autoencoder, scaler, threshold policy, unknown-attack experiment.
Dependencies: Weeks 2-3 splits with reserved attack category and benign partition.
Validation: withheld category absent from supervised training; threshold fixed before final testing; detection recall and FPR documented.
Risks: contamination of normal training data; anomalous does not necessarily mean malicious.

**Execution status (2026-11-09): requested Week 4 normal-only anomaly baseline completed and audited.** All three datasets were independently verified; six full eligible-normal candidate fits produced three selected CPU autoencoders. Validation-only thresholds were frozen before full natural test evaluation. The report retains 14 executed cells, 31 plots and zero errors; all 69 tests pass. Every validation/test prediction and metric was reproduced from reloaded models. See [design/reproduction](AUTOENCODER_ANOMALY_DETECTION.md) and [measured results/acceptance](WEEK4_VALIDATION.md).

- [x] Verify all datasets, labels, stable schemas and benign-only scaler fitting.
- [x] Train independent dense models with normal validation early stopping and checkpoint selection.
- [x] Compare normal-only percentile/statistical thresholds and separately labeled secondary calibration.
- [x] Evaluate every natural test row, including binary metrics, false alarms, category breakdowns and timing.
- [x] Retain complete executed notebook output, reloadable bundles, tests and independent artifact audits.
- [ ] Complete a comparative withheld-attack supervised experiment: current Week 3 models include Bot/Exploits; group-aware exclusion and preprocessing refit are still required. The normal-only AE results do not establish this comparison.

At Week 4 completion, hybrid detection and Explainable AI were the next stage; their verified Week 5 completion is recorded below. Preserve the original eight-week schedule. Application/database/live capture and cross-dataset evaluation remain deferred. CPU runtime replaced the memory-failing CUDA development attempt; final dataset experiments are complete, without sampling substitutes.

## Week 5 - Hybrid detection and Explainable AI

> Combine supervised and anomaly-detection models into a hybrid decision pipeline and integrate SHAP-based Explainable AI.

Tasks: compare fusion policies, severity rules and explanation methods; test conflicting model outputs.
Deliverables: hybrid inference contract, alert schema, SHAP explanations.
Dependencies: compatible Week 3-4 transformations and models.
Validation: compare hybrid versus standalone metrics; stable explanation inputs; measured explanation latency.
Risks: uncalibrated confidence; classifier explanations misrepresented as anomaly explanations.

**Execution status (2026-11-15): requested Week 5 offline hybrid IDS and supervised SHAP completed and audited.** All three datasets reuse verified Week 3 RF/XGBoost binary/multiclass models and Week 4 normal-only AE bundles. No component was retrained. Forty-six validation-only candidates per dataset produce 14 group comparisons on every intended test row. Standalone RF remains selected for UNSW; confidence-aware fusion is selected for both CIC datasets. The report retains 13 executed code cells, 73 plots and zero errors; all 97 tests pass. Full source-row prediction/metric/selection and sampled SHAP additivity audits pass. See [hybrid contract/reproduction](HYBRID_IDS.md), [SHAP methods](SHAP_EXPLAINABILITY.md) and [measured results/acceptance](WEEK5_VALIDATION.md).

- [x] Verify dataset-specific component identities, feature orders, independent preprocessing and frozen thresholds.
- [x] Implement standalone, OR/AND, confidence-aware, hard/soft supervised voting and ensemble/AE comparisons.
- [x] Freeze validation-based selections and evaluate full natural test populations with continuous-score ranking metrics and complete timing boundaries.
- [x] Preserve known-category predictions separately from anomaly suspicion; analyze component conflicts and category/error complementarity.
- [x] Explain actual RF/XGBoost binary and multiclass outputs with correct class/feature axes, explicit units, sampled global plots and validation TN/TP/FP/FN cases.
- [x] Retain an executed notebook, reloadable reference-based configurations, automated tests, independent artifact audits and result-derived documentation.
- [ ] Optional AE reconstruction-error explanations remain deferred; individual tree SHAP does not explain the complete fusion decision.

At Week 5 completion, backend/API integration was next; verified Week 6 application completion is recorded below. Risk/severity calibration and the separately frozen withheld-attack supervised comparison remain pending. Live capture/extraction, production deployment and cross-dataset evaluation remain deferred.

## Week 6 - Web application

> Develop the FastAPI backend, PostgreSQL database, and React web dashboard for traffic, alerts, threat details, and analytics.

Tasks: define API/database schemas; implement views, filters, history and access controls.
Deliverables: API, migrations, dashboard and local service setup.
Dependencies: Week 5 inference and alert contract.
Validation: API integration tests, persistence round-trip, dashboard explanation and history workflows.
Risks: privacy, retention, API/schema drift; authentication design unresolved.

**Execution status (2026-11-15): requested Week 6 application completed and verified in Docker.** FastAPI calls the actual frozen Week 5 pipelines, PostgreSQL 17 stores traffic/results/alerts/model metadata/explanations, and the React/Vite dashboard uses authenticated APIs. The Alembic `w6_0001` migration, Argon2id/JWT sessions, single-record prediction, partial JSON/CSV batches, history/filtering/pagination, alert acknowledgment, SQL analytics, model/schema status and actual on-demand supervised SHAP are implemented. Both application images build and all three Compose services become healthy. Restart and force-recreation preserve database history, sessions, explanations and acknowledgments. See [API](BACKEND_API.md), [database](DATABASE_SCHEMA.md), [frontend](FRONTEND.md), [local/Docker setup](DEPLOYMENT.md) and [actual acceptance/screenshots](WEEK6_VALIDATION.md).

- [x] Verify and reuse all three dataset-specific Week 5 pipelines and selected rules without retraining or changing fusion logic.
- [x] Implement validated protected APIs, secure password hashing, expiring/revocable sessions and safe error/readiness responses.
- [x] Persist related traffic, detections, alerts and version metadata transactionally with migrations, constraints, indexes and bounded queries.
- [x] Implement the connected React dashboard, flow ingestion/history, model details, alerts, actual explanation display and descriptive analytics.
- [x] Build/run the complete Docker Compose application with read-only model mounts and persistent PostgreSQL storage.
- [x] Verify 45 backend/DB/model tests, 12 isolated frontend tests, three genuine browser workflows and all 97 prior offline tests; retain reviewed screenshots and evidence.
- [x] Verify restart/recreation persistence and document credentials, migrations, setup, data interpretation and limitations.

**Next stage: Week 7 authorized lab capture and flow extraction.** Establish extractor choice/permissions, feature name/order/type/unit parity, directionality, timestamps/metadata and bounded ingestion before connecting network interfaces. The API is ready for prepared flow submissions; this does not establish extractor compatibility or real-time guarantees. Live capture/automatic extraction, production deployment, advanced access control and new model training remain outside Week 6. Reference-label metrics and severity remain explicitly limited.

## Week 7 - Live or near-real-time monitoring

> Integrate live/near-real-time network traffic capture and flow extraction using tools such as Wireshark, Scapy, or CICFlowMeter.

Tasks: choose capture tool and interface; verify permissions; map extractor features; integrate bounded streaming inference.
Deliverables: authorized lab capture/replay pipeline and operational runbook.
Dependencies: evaluated offline models, Week 6 services and feature parity.
Validation: compare offline/live features; measure end-to-end delay, dropped flows and resource consumption.
Risks: driver/JVM dependencies, endpoint privacy, drift and extractor mismatch.

**Execution status (2026-11-16): capture/replay, bounded flow extraction and application integration implemented; full live IDS prediction acceptance remains incomplete.** Explicit authenticated worker/interface controls, classic-PCAP upload/pacing/stop, shared TCP/UDP parsing, bounded statistics/expiry/queues/retries, idempotent partial persistence, `w7_0001` metadata tables and the React monitoring page are implemented. Isolated Linux loopback and browser PCAP workflows were executed. Native Windows physical capture is unverified without the capture stack/permissions.

- [x] Implement/test explicit capture/replay, header extraction, flow expiry/cleanup and bounded API submission.
- [x] Extend the existing API, PostgreSQL migrations/history, Docker stack and responsive React dashboard.
- [x] Inspect all 187 input fields across three frozen contracts; implement fail-closed dataset adapters and document unsupported semantics.
- [x] Execute isolated loopback and PCAP-to-flow-to-dashboard workflows, performance measurements and regression tests; retain [actual evidence/screenshots](WEEK7_VALIDATION.md).
- [ ] Verify every required training/extractor feature semantic and enable legitimate capture-derived model input. All three gates remain closed.
- [ ] Demonstrate captured-flow hybrid predictions, associated alerts and supervised SHAP; no such classification is fabricated.
- [ ] Verify native Windows physical capture after authorized driver/permission provisioning; the container loopback test does not establish it.

Week 8 must resolve exact extractor/version/unit provenance, obtain paired PCAP/CSV parity cases, verify all feature edge cases and complete capture-to-prediction integration. Missing inputs cannot be silently zero-filled or removed from frozen models. See [capture runbook](LIVE_TRAFFIC_CAPTURE.md), [flow calculations](FLOW_EXTRACTION.md), [compatibility](LIVE_FEATURE_COMPATIBILITY.md) and [architecture](WEEK7_ARCHITECTURE.md).

## Week 8 - Testing and finalization

> Perform end-to-end testing, evaluate system performance, fix integration issues, finalize documentation, and prepare the project demonstration.

Tasks: execute scenario tests and performance evaluation; resolve defects; document limitations and demo recovery steps.
Deliverables: final report, reproducible demo, results and user documentation.
Dependencies: Weeks 1-7 integration.
Validation: capture-to-dashboard traceability; all specified metrics and known failures reported; rehearsal from a clean setup.
Risks: hardware limits, unresolved feature drift and demonstration network availability.

## Week 1 checklist and Week 2 entry gate

- [x] Read complete proposal and preserve its sequencing.
- [x] Document requirements, architecture and open decisions.
- [x] Locate all three downloaded datasets without moving or changing them.
- [x] Review official dataset descriptions and initial related-work references (see LITERATURE_REVIEW.md).
- [x] Create isolated Python environment and pinned dependency specification.
- [x] Establish data policy, local path manifest and reproducible inspection scripts.
- [ ] Resolve exact download provenance and verify feature units for the downloaded variants during Week 2's data audit.

See VALIDATION.md for executed checks and publication status. Before preprocessing starts, confirm primary raw files are accessible and hashes match, environment checks pass, and a split/leakage policy and label-normalization mapping are agreed. Provenance must be resolved before redistributing raw data. External validation remains conditional on schema compatibility.
