# Planned source modules

`data_preprocessing/` (Week 2): cleaning, splits and train-only transformations.
`feature_extraction/` (Weeks 2 and 7): feature contract and later live extraction.
`models/` (Weeks 3-5): supervised models, autoencoder and hybrid decisions.
`evaluation/` (Weeks 3-8): metrics and experiment reporting.

Week 2 implements `data_preprocessing/` with reusable profiling, cleaning, label validation, grouped splitting, feature diagnostics and training-only transformations. Other modules remain future work. Git does not track empty directories. Fitted preprocessing artifacts go under ignored `artifacts/preprocessing/`, not here.
