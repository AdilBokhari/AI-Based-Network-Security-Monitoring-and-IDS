# Initial literature review

Week 1 scope: official dataset documentation and paper abstracts reviewed on 2026-10-16. This is an initial orientation, not a completed systematic review or a claim to have reproduced published results.

| Reference | Evidence reviewed and relevance | Project implication / limitation |
|---|---|---|
| [Sharafaldin et al., CICIDS2017 official reference](https://www.unb.ca/cic/datasets/ids-2017.html) (authors: Iman Sharafaldin, Arash Habibi Lashkari, Ali A. Ghorbani; ICISSP 2018) | Labeled flow benchmark with benign activity and attacks | Primary dataset per proposal; benchmark setting may not match deployment |
| [Moustafa and Slay, UNSW-NB15, 2015](https://research.unsw.edu.au/projects/unsw-nb15-dataset) | Official source documents attack families, split sizes and research-use terms | External validation requires reconciling local reduced Parquet schema |
| [Chen and Guestrin, XGBoost, 2016](https://arxiv.org/abs/1603.02754) | Paper abstract presents a scalable tree boosting system | Candidate supervised baseline; no IDS accuracy is inferred from this paper |
| [Mirsky et al., Kitsune, NDSS 2018](https://arxiv.org/abs/1802.09089) | Abstract describes online intrusion detection using an ensemble of autoencoders | Supports investigating normal-behavior learning; its feature extractor/ensemble differs from this proposal |
| [Lundberg and Lee, SHAP, 2017](https://arxiv.org/abs/1705.07874) | Abstract describes additive feature attribution for individual predictions | Explain classifier outputs; attribution is not proof of causality or malicious intent |

Proposed follow-up: read full methods and evaluations; review corrected CICIDS2017 research; compare split leakage, false-positive reporting, imbalance treatment and external validation. Record relevant feature extraction settings and threats to validity before choosing Week 2 preprocessing or Week 4 architecture. No published performance numbers are adopted as project targets.
