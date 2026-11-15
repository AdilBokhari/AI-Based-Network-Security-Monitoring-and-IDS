# Week 5 supervised SHAP explanations

The [executed notebook](../notebooks/06_hybrid_ids_and_shap_explainability.ipynb) explains the actual frozen RF/XGBoost models integrated into each dataset's pipeline. It contains global summary/beeswarm and bar plots, local benign/malicious/false-positive/false-negative waterfalls, signed contribution tables and result-derived interpretations. The models are not replaced by a surrogate. [Measured findings](WEEK5_VALIDATION.md) and `results/hybrid_ids/<dataset>/shap_summary.json` preserve the actual ranking and numerical checks.

## Model outputs and explainers

Binary RF and native-booster XGBoost explanations use `shap.TreeExplainer` in **probability** output space with interventional perturbation and a training background. Class 1 is malicious; positive contributions increase its model probability relative to the background baseline, and negative contributions decrease it. The executed runs all supported this mode; no fallback was needed.

The implementation has a documented compatibility fallback to tree-path-dependent raw output if probability mode is unsupported. RF raw output still represents class probability; raw binary XGBoost output is a log-odds margin. A fallback reason and actual output space are recorded rather than silently describing margin contributions as probability changes. Memory errors are not swallowed. SHAP's [TreeExplainer documentation](https://shap.readthedocs.io/en/stable/generated/shap.TreeExplainer.html) describes the dependence assumptions and probability/interventional requirement.

The separate multiclass explanations use tree-path-dependent SHAP for all saved class outputs. RF contributions are in class-probability units. XGBoost contributions are in **raw multiclass margin** units; softmax couples those margins into probabilities. The local waterfall explains the model's predicted category. Global multiclass importance averages absolute SHAP over sampled rows and class outputs; this is distinct from binary malicious-class importance. Raw margins from different classes/models must not be compared as probability changes.

`explainability.py` unwraps the saved native XGBoost booster, normalizes legacy list and modern array output shapes into `(rows, features, outputs)`, checks feature names/order and maps each output channel to its class ID. Base values normalize to `(rows, outputs)`. Unsupported shapes, nonfinite values or incompatible channels raise errors.

SHAP's internal additivity check is disabled only because this implementation explicitly verifies the correct output space itself: `base + sum(feature contributions)` must reproduce `predict_proba` or native booster `predict_type='margin'` for every explained row/class, within absolute/relative tolerance `2e-5`. The audit independently reloads saved arrays/models and rechecks these identities against sampled current source inputs. Multiclass XGBoost's largest absolute error was about 0.000194 on a large margin; the declared relative tolerance also applies. Binary maximum absolute errors are below 1.1e-7. These are numerical checks of actual outputs, not a claim of causal explanation.

## Fixed sampling and local cases

Sampling follows the committed seed-42 protocol separately for each dataset:

| Purpose | Population | Rows per model | Selection |
| --- | --- | --- | --- |
| Binary interventional background | Training | 32 | Uniform without replacement, no labels |
| Binary global explanations | Validation | 128 | Uniform without replacement, no labels |
| Binary local explanations | Validation | 4 additional rows | First source-order TN, TP, FP, FN for that model |
| Multiclass global explanations | Validation | 16 | Uniform without replacement, no labels |
| Multiclass local explanation | Validation | 1 additional row | First sampled row, explain predicted class |

Each dataset shares the same preselected global samples across its two model families. All four binary local cases were available for both models in all three datasets. The multiclass explainer uses saved training tree-path counts rather than the explicit 32-row background; arrays retain the proposed background for provenance but record `background_rows_used=0` for tree-path mode. Combined arrays include global rows plus local rows, which may repeat a global row. There are 12 model/target explanation records, 24 binary local cases and six multiclass local cases.

No test labels, test performance, or pleasing plot appearance select SHAP settings/samples. Local truth categories use validation labels only under a predeclared rule. The explanatory records are separate from training; the background intentionally represents training. These are sampled validation explanations, not full-population global explanations. Runtime and exact indices are stored per model. Full IDS performance metrics still use all intended test records.

## Reading the evidence

Global importance is mean absolute contribution: magnitude of model influence, without a direction. The binary beeswarm places one dot per sampled record/feature, horizontal position is signed contribution, and color represents that input feature's value. Correlated measurements can share attribution; a high feature value need not always increase the model output. See the official [beeswarm explanation](https://shap.readthedocs.io/en/stable/example_notebooks/api_examples/plots/beeswarm.html).

A waterfall starts from the background expected output and adds each signed contribution to reach the actual row output. Red raises the explained output; blue lowers it. Local tables show class, baseline, prediction, validation case type and exact top signed values. For binary plots the explained class is always malicious, including when the final prediction is benign. For multiclass plots a positive contribution raises the named predicted-class output, which may be benign. The notebook's local prose identifies the strongest increasing and decreasing feature for each case. Low-contribution features are summed for display; all values remain in local NPZ arrays.

The output plots and aggregate tables use saved transformed feature names, including one-hot names for UNSW categorical predictors. Binary and multiclass findings are compared within each dataset/schema; no joint feature ranking is invented across incompatible schemas. For example, the executed binary RF ranking begins with `ackdat` for UNSW, `init_win_bytes_backward` for CICIDS2017, and `fwd_seg_size_min` for CSE-CIC-IDS2018. The complete result-derived top-feature table and individual error-case effects are in the notebook and validation report.

## Storage, runtime and limitations

`models/hybrid_ids/<dataset>/explanations/*.npz` stores actual float arrays, base values, outputs, sampled indices, background and transformed samples. Load with `allow_pickle=False`. These binaries remain local. Tracked summaries contain model/array hashes, exact feature order, class/channel mappings, perturbation mode, output units, sampling provenance, additivity tolerances/error, measured explanation runtime, global rankings and local signed contributions. Raw local feature vectors and original record IDs are not uploaded.

`run_explanations` is part of the frozen experiment. Once saved results match the complete identity, report execution reuses those arrays rather than recomputing SHAP. `explain_model(model, X, background, feature_names, family, task)` can generate separate new analyses. Keep their configuration and interpretation distinct from the published experiment. Plot rendering is reporting work and is excluded from both model prediction timing and recorded TreeExplainer calculation time.

SHAP is substantially more expensive than prediction; small predeclared background/explanation samples limit CPU/RAM cost. The system does not claim per-flow live explanation latency from these offline samples. Interventional background choices and correlated predictors affect results; small samples can miss rare attack behavior. Attributions describe a model's associations, not whether traffic truly caused an attack or whether a feature intervention is valid.

The explanations cover the two supervised components and preserved category heads. They do not assign SHAP contributions to AE reconstruction error, the complete fusion decision, or calibrated threat severity. Autoencoder/model-agnostic explanations were optional and remain deferred. The transparent fusion equations show how component signals combine; they do not make individual supervised SHAP values additive explanations of the fused score. Known-category benchmark explanations cannot establish unseen-attack discovery or live-network reliability.
