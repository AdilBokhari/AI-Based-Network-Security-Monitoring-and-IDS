# System requirements

Baseline: local three-page `Project_Proposal_AI-Based Network Security Monitoring and IDS.pdf`, read in full and visually inspected. Status: planning and environment only, 2026-10-16. No IDS capability below is implemented.

## Proposal requirements

Manual inspection cannot scale to network traffic volumes. Signature-based detection may miss unfamiliar attacks, and unexplained alerts hinder investigation. The proposed web-based platform combines known-attack classification, anomaly detection, and understandable explanations.

```mermaid
flowchart LR
 A[Network traffic] --> B[Traffic capture]
 B --> C[Flow / feature extraction]
 C --> D[Preprocessing]
 D --> E[Supervised classifier]
 D --> F[Autoencoder]
 E --> G[Hybrid threat decision]
 F --> G
 G --> H[Risk / alert generation]
 H --> I[SHAP explanations]
 I --> J[Web dashboard]
 H --> K[Historical persistence]
```

1. Represent traffic as flows, with duration, packet counts/sizes, byte and packet rates, TCP flags, and relevant endpoint information.
2. Train Random Forest and/or XGBoost to classify benign traffic and known attack categories. CICIDS2017 is primary; additional datasets may evaluate generalization.
3. Train an autoencoder to learn normal behavior and score deviations. Evaluate at least one attack type excluded from supervised training. An anomaly indicates unusual behavior, not proof of an unknown attack.
4. Combine outputs in a decision layer. Alerts include predicted category, confidence/anomaly score, severity, and relevant network information.
5. Provide SHAP-based feature contributions explaining model decisions.
6. Build a FastAPI API and React dashboard. Dashboard views include traffic totals, devices, active connections, threats; source/destination IP, protocol, traffic volume and connection state; severity, confidence, timestamps and affected devices; detailed anomaly scores; explanations; attack trends, category distributions, suspicious IPs, traffic and model statistics.
7. Store traffic summaries, alerts and historical events in a database such as PostgreSQL. Support historical search/filtering.
8. After offline evaluation, connect controlled-network capture and compatible flow extraction to near-real-time inference using Wireshark/tshark, Scapy and/or CICFlowMeter.
9. Evaluate accuracy, precision, recall, F1, false-positive rate, ROC-AUC and inference time.

## Proposed implementation refinements (not explicit proposal requirements)

- Reproducibility: pinned dependencies, fixed experiment seeds, dataset hashes, versioned feature/label mappings and saved train-only transformations.
- Leakage prevention: split before fitting scalers, imputers or feature selection; assess duplicates across splits; separate threshold tuning from final testing. Do not use labels, row identifiers, timestamps or endpoints as predictors without a leakage review.
- Metrics: report per-class and macro F1 alongside weighted metrics; FPR = FP/(FP+TN). Define positive class and multiclass ROC-AUC aggregation; use scores rather than hard labels for AUC. Report absent-class limitations and confusion matrices. Measure median/p95 inference latency on named hardware and batch sizes; separate extraction and explanation costs.
- Security/privacy: local-only development defaults, secret-free source control, controlled capture authorization, access controls, minimal retained traffic information and documented retention. No automatic blocking or offensive traffic generation is in scope.
- Reliability: reject schema mismatches and nonfinite inputs, version models and transformations together, audit alert timestamps and model versions. Plan backpressure and bounded storage before live capture.
- Performance/accessibility: establish measurable latency, throughput, memory and dashboard accessibility targets after baseline measurements; no unsupported numeric SLA is promised.

## Open decisions and risks

Feature parity between offline CSVs and live extractor is a critical dependency. UNSW and CIC schemas must not be concatenated blindly. Determine common feature semantics, units and direction before external validation. Label encoding, benign-only autoencoder split, withheld attack, hybrid rule, severity mapping and calibrated thresholds remain open. SHAP for the classifier does not automatically explain the anomaly score. Cross-network drift, class imbalance and synthetic benchmark realism limit generalization. Decide CPU/GPU needs in Week 4, database schema/authentication/retention in Week 6, and capture interface/permissions in Week 7. No packet captures are currently present.
