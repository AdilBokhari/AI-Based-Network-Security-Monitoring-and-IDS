# Week 2 data quality report

Measured on the existing local variants, 2026-10-21. All numeric/label scans cover complete files. Counts are observations from the pipeline, not canonical dataset claims. Source provenance remains as qualified in [DATASETS.md](DATASETS.md). See [DATA_PREPROCESSING.md](DATA_PREPROCESSING.md) for policies and limitations.

Host baseline: Windows 11, Python 3.12.15, about 15.4 GiB physical RAM and 4.3 GiB available at inspection; about 566.6 GiB disk free. Processing uses 25,000-row batches and a 1 GB DuckDB query limit with two threads. Individual output sizes are recorded in manifests; no claim is made about a strict whole-process peak-memory bound. No resampling, detection-model training or test-performance feature selection occurred.


## cicids2017

8 source files; 2,830,743 rows; 884,645,759 bytes. Candidate predictors: 76. No rows deleted. Original labels retained; unresolved labels: none encountered. Binary totals: {'benign': 2273097, 'malicious': 557646}.

Duplicate audit: 308,381 repeated parsed full records; 597,055 repeated cleaned predictor vectors; 630,168 repeated rounded predictor vectors. These overlapping counts are not additive. Fingerprints are probabilistic and version-pinned.

There are 272 exact-predictor groups and 308 rounded groups with conflicting valid labels. 66,558 rounded groups span files. Conflicts are preserved and reported; groups remain intact across splits and mixed groups are excluded from benign-only fitting.

| Numeric/categorical issue | Feature cells |
|---|---:|
| missing | 1,358 |
| conversion_failures | 0 |
| positive_infinity | 4,376 |
| negative_infinity | 0 |
| negative | 2,446,321 |

Per-feature nonzero quality counts:

| Feature | Missing | Conversion failures | +Inf | -Inf | Negative |
|---|---:|---:|---:|---:|---:|
| flow_duration | 0 | 0 | 0 | 0 | 115 |
| flow_bytes_s | 1,358 | 0 | 1,509 | 0 | 85 |
| flow_packets_s | 0 | 0 | 2,867 | 0 | 115 |
| flow_iat_mean | 0 | 0 | 0 | 0 | 115 |
| flow_iat_max | 0 | 0 | 0 | 0 | 115 |
| flow_iat_min | 0 | 0 | 0 | 0 | 2,891 |
| fwd_iat_min | 0 | 0 | 0 | 0 | 17 |
| fwd_header_length | 0 | 0 | 0 | 0 | 35 |
| bwd_header_length | 0 | 0 | 0 | 0 | 22 |
| fwd_header_length_1 | 0 | 0 | 0 | 0 | 35 |
| init_win_bytes_forward | 0 | 0 | 0 | 0 | 1,001,189 |
| init_win_bytes_backward | 0 | 0 | 0 | 0 | 1,441,552 |
| min_seg_size_forward | 0 | 0 | 0 | 0 | 35 |

Class distributions (canonical labels; cleaning does not remove rows):

| Class | Total | Percent | Train | Validation | Test | Quarantine |
|---|---:|---:|---:|---:|---:|---:|
| BENIGN | 2,273,097 | 80.30037% | 1,596,180 | 343,653 | 333,264 | 0 |
| Bot | 1,966 | 0.06945% | 1,353 | 294 | 319 | 0 |
| DDoS | 128,027 | 4.52273% | 89,621 | 19,203 | 19,203 | 0 |
| DoS GoldenEye | 10,293 | 0.36361% | 7,207 | 1,543 | 1,543 | 0 |
| DoS Hulk | 231,073 | 8.16298% | 155,870 | 38,766 | 36,437 | 0 |
| DoS Slowhttptest | 5,499 | 0.19426% | 3,790 | 907 | 802 | 0 |
| DoS slowloris | 5,796 | 0.20475% | 4,050 | 889 | 857 | 0 |
| FTP-Patator | 7,938 | 0.28042% | 5,906 | 1,003 | 1,029 | 0 |
| Heartbleed | 11 | 0.00039% | 7 | 2 | 2 | 0 |
| Infiltration | 36 | 0.00127% | 25 | 5 | 6 | 0 |
| PortScan | 158,930 | 5.61443% | 111,767 | 22,365 | 24,798 | 0 |
| SSH-Patator | 5,897 | 0.20832% | 4,189 | 922 | 786 | 0 |
| Web Attack - Brute Force | 1,507 | 0.05324% | 1,054 | 225 | 228 | 0 |
| Web Attack - SQL Injection | 21 | 0.00074% | 14 | 3 | 4 | 0 |
| Web Attack - XSS | 652 | 0.02303% | 456 | 98 | 98 | 0 |

Majority/minority class ratio: 206645.18; majority BENIGN; minority Heartbleed. Classes below 100 records: {'Heartbleed': 11, 'Infiltration': 36, 'Web Attack - SQL Injection': 21}. Small-group split warnings: none. Per-class metrics for rare categories will have high uncertainty; accuracy can conceal poor minority recall.

| Split | Records | Percent of all original rows |
|---|---:|---:|
| test | 419,376 | 14.815% |
| train | 1,981,489 | 69.999% |
| validation | 429,878 | 15.186% |

Split method: `rounded_predictor_group_stratified`, seed 42. Normal-only eligible records: {'train': 1595305, 'validation': 343464, 'test': 333088}. Fitted supervised output dimensions: 76; benign-only dimensions: 76.

Validation: raw/output hashes matched; 2,830,743 unique source records accounted for; exact and rounded cross-split groups = 0; regenerated membership mismatches = 0; target mapping mismatches = 0. Missing classes by split: {'train': [], 'validation': [], 'test': []}. Full unscaled/scaled transformation checks ran over all active split rows for both transformers.

Unseen nominal-value counts for `supervised` (encoded as all-zero blocks): none.

Unseen nominal-value counts for `autoencoder` (encoded as all-zero blocks): none.

The excluded repeated header column differs from the retained cleaned header column in 0 records. Negative window/sentinel cells dominate the missingness treatment; means should be reassessed using training-only experiments in Week 3.

| Output | Rows | Bytes |
|---|---:|---:|
| `data/processed/cicids2017/test.parquet` | 419,376 | 53,183,765 |
| `data/processed/cicids2017/train.parquet` | 1,981,489 | 236,489,077 |
| `data/processed/cicids2017/validation.parquet` | 429,878 | 53,630,228 |

Detailed source and output hashes, category vocabularies, original-to-canonical mappings and fit populations: [manifest](../reports/week2/cicids2017/manifest.json), [profile](../reports/week2/cicids2017/profile.json), [class distributions](../reports/week2/cicids2017/class_distributions.json), [validation](../reports/week2/cicids2017/validation.json).


## cse_cic_ids2018

14 source files; 9,625,148 rows; 3,367,237,678 bytes. Candidate predictors: 77. No rows deleted. Original labels retained; unresolved labels: none encountered. Binary totals: {'benign': 6876913, 'malicious': 2748235}.

Duplicate audit: 4,425,287 repeated parsed full records; 4,828,879 repeated cleaned predictor vectors; 5,010,803 repeated rounded predictor vectors. These overlapping counts are not additive. Fingerprints are probabilistic and version-pinned.

There are 19,194 exact-predictor groups and 47,784 rounded groups with conflicting valid labels. 1,495,626 rounded groups span files. Conflicts are preserved and reported; groups remain intact across splits and mixed groups are excluded from benign-only fitting.

| Numeric/categorical issue | Feature cells |
|---|---:|
| missing | 0 |
| conversion_failures | 0 |
| positive_infinity | 0 |
| negative_infinity | 0 |
| negative | 6,801,767 |

Per-feature nonzero quality counts:

| Feature | Missing | Conversion failures | +Inf | -Inf | Negative |
|---|---:|---:|---:|---:|---:|
| flow_duration | 0 | 0 | 0 | 0 | 10 |
| flow_byts_s | 0 | 0 | 0 | 0 | 15,053 |
| flow_pkts_s | 0 | 0 | 0 | 0 | 40,673 |
| flow_iat_mean | 0 | 0 | 0 | 0 | 10 |
| flow_iat_max | 0 | 0 | 0 | 0 | 5 |
| flow_iat_min | 0 | 0 | 0 | 0 | 10 |
| fwd_iat_tot | 0 | 0 | 0 | 0 | 10 |
| fwd_iat_mean | 0 | 0 | 0 | 0 | 10 |
| fwd_iat_max | 0 | 0 | 0 | 0 | 5 |
| fwd_iat_min | 0 | 0 | 0 | 0 | 10 |
| init_fwd_win_byts | 0 | 0 | 0 | 0 | 2,022,922 |
| init_bwd_win_byts | 0 | 0 | 0 | 0 | 4,723,049 |

Class distributions (canonical labels; cleaning does not remove rows):

| Class | Total | Percent | Train | Validation | Test | Quarantine |
|---|---:|---:|---:|---:|---:|---:|
| Benign | 6,876,913 | 71.44735% | 4,797,973 | 1,028,823 | 1,050,117 | 0 |
| Bot | 286,191 | 2.97337% | 191,133 | 45,303 | 49,755 | 0 |
| Brute Force -Web | 611 | 0.00635% | 419 | 102 | 90 | 0 |
| Brute Force -XSS | 230 | 0.00239% | 160 | 35 | 35 | 0 |
| DDOS attack-HOIC | 686,012 | 7.12729% | 478,452 | 106,292 | 101,268 | 0 |
| DDOS attack-LOIC-UDP | 1,730 | 0.01797% | 1,211 | 259 | 260 | 0 |
| DDoS attacks-LOIC-HTTP | 576,191 | 5.98631% | 403,343 | 86,416 | 86,432 | 0 |
| DoS attacks-GoldenEye | 41,508 | 0.43125% | 29,055 | 6,226 | 6,227 | 0 |
| DoS attacks-Hulk | 461,912 | 4.79901% | 322,957 | 69,975 | 68,980 | 0 |
| DoS attacks-SlowHTTPTest | 139,890 | 1.45338% | 66,581 | 67,434 | 5,875 | 0 |
| DoS attacks-Slowloris | 10,990 | 0.11418% | 7,872 | 1,600 | 1,518 | 0 |
| FTP-BruteForce | 193,360 | 2.00890% | 93,864 | 93,395 | 6,101 | 0 |
| Infiltration | 161,934 | 1.68241% | 115,059 | 23,564 | 23,311 | 0 |
| SQL Injection | 87 | 0.00090% | 59 | 16 | 12 | 0 |
| SSH-Bruteforce | 187,589 | 1.94895% | 115,609 | 47,939 | 24,041 | 0 |

Majority/minority class ratio: 79044.98; majority Benign; minority SQL Injection. Classes below 100 records: {'SQL Injection': 87}. Small-group split warnings: [{'class': 'FTP-BruteForce', 'groups': 2}]. Per-class metrics for rare categories will have high uncertainty; accuracy can conceal poor minority recall.

| Split | Records | Percent of all original rows |
|---|---:|---:|
| test | 1,424,022 | 14.795% |
| train | 6,623,747 | 68.817% |
| validation | 1,577,379 | 16.388% |

Split method: `rounded_predictor_group_stratified`, seed 42. Normal-only eligible records: {'train': 4174617, 'validation': 895995, 'test': 921777}. Fitted supervised output dimensions: 79; benign-only dimensions: 79.

Validation: raw/output hashes matched; 9,625,148 unique source records accounted for; exact and rounded cross-split groups = 0; regenerated membership mismatches = 0; target mapping mismatches = 0. Missing classes by split: {'train': [], 'validation': [], 'test': []}. Full unscaled/scaled transformation checks ran over all active split rows for both transformers.

Unseen nominal-value counts for `supervised` (encoded as all-zero blocks): none.

Unseen nominal-value counts for `autoencoder` (encoded as all-zero blocks): none.

| Output | Rows | Bytes |
|---|---:|---:|
| `data/processed/cse_cic_ids2018/test.parquet` | 1,424,022 | 154,539,498 |
| `data/processed/cse_cic_ids2018/train.parquet` | 6,623,747 | 693,610,522 |
| `data/processed/cse_cic_ids2018/validation.parquet` | 1,577,379 | 155,770,080 |

Detailed source and output hashes, category vocabularies, original-to-canonical mappings and fit populations: [manifest](../reports/week2/cse_cic_ids2018/manifest.json), [profile](../reports/week2/cse_cic_ids2018/profile.json), [class distributions](../reports/week2/cse_cic_ids2018/class_distributions.json), [validation](../reports/week2/cse_cic_ids2018/validation.json).


## unsw_nb15

2 source files; 257,673 rows; 14,156,963 bytes. Candidate predictors: 34. No rows deleted. Original labels retained; unresolved labels: none encountered. Binary totals: {'malicious': 164673, 'benign': 93000}.

Duplicate audit: 112,451 repeated parsed full records; 118,831 repeated cleaned predictor vectors; 118,887 repeated rounded predictor vectors. These overlapping counts are not additive. Fingerprints are probabilistic and version-pinned.

There are 1,971 exact-predictor groups and 1,937 rounded groups with conflicting valid labels. 1,495 rounded groups span files. Conflicts are preserved and reported; groups remain intact across splits and mixed groups are excluded from benign-only fitting.

| Numeric/categorical issue | Feature cells |
|---|---:|
| missing | 0 |
| conversion_failures | 0 |
| positive_infinity | 0 |
| negative_infinity | 0 |
| negative | 0 |

Per-feature nonzero quality counts:

| Feature | Missing | Conversion failures | +Inf | -Inf | Negative |
|---|---:|---:|---:|---:|---:|
| No detected issues under the implemented checks | 0 | 0 | 0 | 0 | 0 |

Class distributions (canonical labels; cleaning does not remove rows):

| Class | Total | Percent | Train | Validation | Test | Quarantine |
|---|---:|---:|---:|---:|---:|---:|
| Analysis | 2,677 | 1.03891% | 1,028 | 241 | 677 | 731 |
| Backdoor | 2,329 | 0.90386% | 787 | 208 | 583 | 751 |
| DoS | 16,353 | 6.34642% | 6,370 | 1,669 | 4,089 | 4,225 |
| Exploits | 44,525 | 17.27965% | 22,163 | 5,558 | 11,132 | 5,672 |
| Fuzzers | 24,246 | 9.40960% | 12,052 | 3,005 | 6,062 | 3,127 |
| Generic | 58,871 | 22.84717% | 9,126 | 2,450 | 18,871 | 28,424 |
| Normal | 93,000 | 36.09226% | 41,839 | 10,381 | 37,000 | 3,780 |
| Reconnaissance | 13,987 | 5.42820% | 4,993 | 1,253 | 3,496 | 4,245 |
| Shellcode | 1,511 | 0.58640% | 790 | 194 | 378 | 149 |
| Worms | 174 | 0.06753% | 100 | 24 | 44 | 6 |

Majority/minority class ratio: 534.48; majority Normal; minority Worms. Classes below 100 records: none. Small-group split warnings: none. Per-class metrics for rare categories will have high uncertainty; accuracy can conceal poor minority recall.

| Split | Records | Percent of all original rows |
|---|---:|---:|
| quarantine_overlap | 51,110 | 19.835% |
| test | 82,332 | 31.952% |
| train | 99,248 | 38.517% |
| validation | 24,983 | 9.696% |

Split method: `original_test_with_overlap_quarantine`, seed 42. Normal-only eligible records: {'train': 41744, 'validation': 10372, 'test': 34748}. Fitted supervised output dimensions: 185; benign-only dimensions: 56.

Validation: raw/output hashes matched; 257,673 unique source records accounted for; exact and rounded cross-split groups = 0; regenerated membership mismatches = 0; target mapping mismatches = 0. Missing classes by split: {'train': [], 'validation': [], 'test': []}. Full unscaled/scaled transformation checks ran over all active split rows for both transformers.

Unseen nominal-value counts for `supervised` (encoded as all-zero blocks): {'validation:proto': 1, 'test:state': 5}.

Unseen nominal-value counts for `autoencoder` (encoded as all-zero blocks): {'train:proto': 11050, 'train:service': 123, 'validation:proto': 2950, 'validation:service': 37, 'test:proto': 8126, 'test:service': 61, 'test:state': 5}.

The supplied test partition is preserved. Training-file matches to test groups are quarantined rather than moved into test or deleted. Reduced-schema duplicates can account for substantial overlap; these figures do not prove that the original full-feature UNSW release has the same overlap.

| Output | Rows | Bytes |
|---|---:|---:|
| `data/processed/unsw_nb15/quarantine_overlap.parquet` | 51,110 | 528,092 |
| `data/processed/unsw_nb15/test.parquet` | 82,332 | 4,580,965 |
| `data/processed/unsw_nb15/train.parquet` | 99,248 | 6,916,864 |
| `data/processed/unsw_nb15/validation.parquet` | 24,983 | 1,757,315 |

Detailed source and output hashes, category vocabularies, original-to-canonical mappings and fit populations: [manifest](../reports/week2/unsw_nb15/manifest.json), [profile](../reports/week2/unsw_nb15/profile.json), [class distributions](../reports/week2/unsw_nb15/class_distributions.json), [validation](../reports/week2/unsw_nb15/validation.json).


## Limits and decisions still open

Original derivative URLs/transformation histories and complete feature-unit dictionaries are unavailable. No physical upper-bound validation of all positive measurements, exhaustive near-neighbor search, chronological/host isolation or cross-dataset harmonization is claimed. Malformed row structure is fail-fast, and none was encountered in the complete scans. Aggregate findings should not be interpreted as exhaustive privacy clearance for raw data. Local raw/interim/processed data and fitted artifacts remain excluded from Git. Source redistribution terms are linked in DATASETS.md.

No class weighting or balancing was applied. Week 3 should use the saved training split and supervised transformer, select models on validation only, and reserve the test split for final reporting. No unseen-attack result is claimed: the separate holdout protocol in DATA_PREPROCESSING.md must be applied before that experiment.
