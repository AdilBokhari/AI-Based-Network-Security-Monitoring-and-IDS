# Dataset evidence and handling

## Week 2 full-data follow-up

The Week 1 inventory below remains the immutable source baseline. Week 2 performs complete numeric/label scans, duplicate-group and leakage audits, and independent per-dataset preprocessing. See [DATA_QUALITY_REPORT.md](DATA_QUALITY_REPORT.md), [feature decisions](FEATURE_SELECTION.md), and [pipeline instructions](DATA_PREPROCESSING.md) for measured results. Source files, intermediate data, processed splits and fitted artifacts remain local and ignored. Only aggregate reports, mappings, manifests and reproducible code are versioned. The sample-only limitations below describe the original Week 1 inspection, not the later full scans.

Inspected 2026-10-16. All 24 original files remain unchanged in their original top-level directories. No dataset bytes are committed or uploaded. The committed `data/datasets.json` references local storage; `docs/dataset_inventory.json` records every file's path, byte size, SHA-256, row count, schema, observed labels and exclusion reason. No local license, README, feature dictionary, packet capture or download receipt was present.

## Method and evidence limits

The inspection script hashes files using 8 MiB buffers, scans CSV label columns in 100,000-row chunks, and reads Parquet metadata plus batched label columns. Counts below cover all labels/rows, not samples. CSV types are inferred from the first 1,000 rows per file and may change later; Parquet types come from stored schemas. Missing/duplicate/nonfinite checks cover only the first min(1,000, file rows) records. Duplicate counts are within each sample, not across files. Global quality and train/test overlap checks remain Week 2 work. Raw rows are not included in the repository. Source pages describe canonical datasets; local derivative provenance is unverified.

## Storage and redistribution decision

Use documented local external storage, not Git LFS, for Week 1. All raw files, including small ones, are excluded consistently. Hashes and manifests are committed. There is no remote dataset backup or promise that cloning retrieves raw data. Keep an independent permitted backup; obtain the original download URLs/receipts to establish reproducible variant acquisition.

Git LFS 3.7.1 is installed, but tracking/upload hooks are deliberately not configured. Account storage/bandwidth allowance and billing were not verified. GitHub warns at 50 MiB and blocks ordinary Git files above 100 MiB; LFS has separate plan-dependent limits and quotas. See [GitHub file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github), [LFS limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage), and [billing](https://docs.github.com/en/billing/concepts/product-billing/git-lfs). Small raw files are also excluded because source provenance/redistribution review is incomplete. No data was substituted with a sample.

## Source identity, purpose and planned use

### CICIDS2017

Canadian Institute for Cybersecurity Intrusion Detection System dataset 2017. [Official reference](https://www.unb.ca/cic/datasets/ids-2017.html): Sharafaldin, Lashkari and Ghorbani, *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization*, ICISSP 2018. The official page describes labeled flows and researcher access with citation. Explicit permission to republish this downloaded variant is unverified; retain local-only access.

The proposal selects this as primary training/evaluation data. Locally: eight daily/session CSVs, 79 columns including ` Label`; no PCAPs. Supports benign/attack binary classification and observed-category multiclass classification. Benign flows are candidates for autoencoder training after a leakage-safe split. Names have leading spaces; `Fwd Header Length.1` is a parser-disambiguated duplicate-header candidate needing review. Web-attack labels already contain the UTF-8 replacement character in the source bytes (verified), not merely a display issue. Preserve original labels and record any normalization mapping. Rare Heartbleed, SQL injection and Infiltration classes constrain split design. Sample checks found duplicates, missing cells and infinities.

### CSE-CIC-IDS2018

Communications Security Establishment / Canadian Institute for Cybersecurity IDS2018. [Official reference and feature descriptions](https://www.unb.ca/cic/datasets/ids-2018.html), [required AWS reference](https://registry.opendata.aws/cse-cic-ids2018/). The official terms permit redistribution with dataset citation and AWS link. This permission does not establish the provenance of the local transformed files.

Locally: fourteen attack-named CSVs, each with benign and attack records, 79 columns including `Label`. This differs from the official day's capture organization. No local transformation history or timestamps/endpoint IP columns establish how these subsets were produced. Potential reuse of benign rows across files must be checked. Candidate external validation dataset, conditional on feature equivalence and duplicate leakage review; not automatically additional training data. Binary/multiclass targets and benign-only anomaly experiments are possible. No local Heartbleed label was observed, even though official scenarios discuss it. Preserve observed `Infilteration` spelling until a mapping is reviewed. Sample duplicates and severe class imbalance are verified.

### UNSW-NB15

University of New South Wales UNSW-NB15 network intrusion dataset. [Official reference and terms](https://research.unsw.edu.au/projects/unsw-nb15-dataset): Moustafa and Slay, *UNSW-NB15: a comprehensive data set for network intrusion detection systems*, MilCIS 2015. Academic research use is permitted; commercial use requires agreement and citations are required. Redistribution rights for the local Parquet derivative remain unverified.

Locally: training/testing Parquet files with 36 stored columns, including `attack_cat` and `label`. Counts match the official partition sizes, but the format and reduced schema do not prove equivalence to original CSVs. Across all local rows, `Normal` maps to 0 and every observed attack category maps to 1. These support binary and multiclass evaluation; benign rows could support anomaly detection, conditional on a valid split. Candidate external validation only after semantics and units align. Do not merge CIC and UNSW features by position. Sample duplicates exist; global overlap remains unassessed. No missing cells appeared in the inspected samples; that is not a whole-dataset claim.

## Features and units

The per-file schema inventory provides every observed feature name and data type. The official CIC2018 feature table defines directional packet counts, lengths, inter-arrival statistics, TCP flags, active/idle statistics and rates. Forward/backward follow flow direction. Packet/header sizes are byte-oriented; packet counts and flag counts are counts. Exact time units and version-specific mappings in these downloaded variants remain unverified. `/s` names indicate rates per second, but semantic parity must be checked against the actual extractor. Do not assume abbreviated CIC2018 columns are numerically equivalent to CIC2017 columns.

UNSW's official page points to `UNSW-NB15_features.csv`, which is not in the local download. Local names/types alone do not verify per-feature meanings or units. Obtain and reconcile that dictionary before selecting features; the full 49-feature source description must not be attributed to these 36-column files. `proto`, `service`, and `state` require categorical handling based on stored types and value inspection. Targets must be excluded from inputs.

## Proposed preprocessing and experiment boundaries

Keep raw hashes immutable; normalize names/labels through explicit mappings; scan all values for missing/nonfinite data and invalid ranges; audit duplicates within and across files/splits; assess constant/redundant columns; encode categorical inputs; fit imputation/scaling on training only. Preserve an untouched test set and a separate threshold-validation set. The proposal requires an attack omitted from supervised training; choose it only after class support and leakage review. Autoencoder training should use the selected benign training partition, not all benign data. Do not interpret high anomaly scores as verified novel attacks. Benchmark performance does not establish live-network generalization.

## Verified local inventory

All rows below are **excluded from Git**: local external storage policy above; the large-file column adds the size constraint. Complete hashes and per-file label distributions are in [dataset_inventory.json](dataset_inventory.json).


### cicids2017

8 files; 884,645,759 bytes (0.824 GiB); 2,830,743 records.

| File | Bytes | Rows | Above 100 MiB |
|---|---:|---:|---|
| `Network Intrusion dataset(CIC-IDS- 2017)/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv` | 77,123,859 | 225,745 | no |
| `Network Intrusion dataset(CIC-IDS- 2017)/Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv` | 76,906,168 | 286,467 | no |
| `Network Intrusion dataset(CIC-IDS- 2017)/Friday-WorkingHours-Morning.pcap_ISCX.csv` | 58,316,725 | 191,033 | no |
| `Network Intrusion dataset(CIC-IDS- 2017)/Monday-WorkingHours.pcap_ISCX.csv` | 176,927,918 | 529,918 | yes |
| `Network Intrusion dataset(CIC-IDS- 2017)/Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv` | 83,102,436 | 288,602 | no |
| `Network Intrusion dataset(CIC-IDS- 2017)/Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` | 52,023,263 | 170,366 | no |
| `Network Intrusion dataset(CIC-IDS- 2017)/Tuesday-WorkingHours.pcap_ISCX.csv` | 135,078,995 | 445,909 | yes |
| `Network Intrusion dataset(CIC-IDS- 2017)/Wednesday-workingHours.pcap_ISCX.csv` | 225,166,395 | 692,703 | yes |

Full-scan observed label counts:

| Label (original spelling) | Records |
|---|---:|
| BENIGN | 2,273,097 |
| Bot | 1,966 |
| DDoS | 128,027 |
| DoS GoldenEye | 10,293 |
| DoS Hulk | 231,073 |
| DoS Slowhttptest | 5,499 |
| DoS slowloris | 5,796 |
| FTP-Patator | 7,938 |
| Heartbleed | 11 |
| Infiltration | 36 |
| PortScan | 158,930 |
| SSH-Patator | 5,897 |
| Web Attack � Brute Force | 1,507 |
| Web Attack � Sql Injection | 21 |
| Web Attack � XSS | 652 |

Sample quality (first up to 1,000 rows per file):

| File | Missing cells | Duplicate rows | Infinite cells |
|---|---:|---:|---:|
| `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv` | 0 | 0 | 2 |
| `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv` | 0 | 11 | 2 |
| `Friday-WorkingHours-Morning.pcap_ISCX.csv` | 0 | 11 | 2 |
| `Monday-WorkingHours.pcap_ISCX.csv` | 0 | 51 | 20 |
| `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv` | 0 | 2 | 0 |
| `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` | 0 | 14 | 8 |
| `Tuesday-WorkingHours.pcap_ISCX.csv` | 4 | 4 | 8 |
| `Wednesday-workingHours.pcap_ISCX.csv` | 0 | 4 | 0 |

### cse_cic_ids2018

14 files; 3,367,237,678 bytes (3.136 GiB); 9,625,148 records.

| File | Bytes | Rows | Above 100 MiB |
|---|---:|---:|---|
| `CSE-CIC-IDS2018/Bot.csv` | 365,072,331 | 1,017,903 | yes |
| `CSE-CIC-IDS2018/Brute Force -Web.csv` | 770,429 | 2,073 | no |
| `CSE-CIC-IDS2018/Brute Force -XSS.csv` | 273,431 | 734 | no |
| `CSE-CIC-IDS2018/DDOS attack-HOIC.csv` | 804,021,836 | 2,332,000 | yes |
| `CSE-CIC-IDS2018/DDOS attack-LOIC-UDP.csv` | 2,093,031 | 5,784 | no |
| `CSE-CIC-IDS2018/DDoS attacks-LOIC-HTTP.csv` | 803,522,632 | 2,222,355 | yes |
| `CSE-CIC-IDS2018/DoS attacks-GoldenEye.csv` | 52,375,241 | 139,922 | no |
| `CSE-CIC-IDS2018/DoS attacks-Hulk.csv` | 526,095,460 | 1,559,854 | yes |
| `CSE-CIC-IDS2018/DoS attacks-SlowHTTPTest.csv` | 155,416,507 | 469,631 | yes |
| `CSE-CIC-IDS2018/DoS attacks-Slowloris.csv` | 14,111,086 | 36,754 | no |
| `CSE-CIC-IDS2018/FTP-BruteForce.csv` | 218,035,465 | 662,710 | yes |
| `CSE-CIC-IDS2018/Infilteration.csv` | 194,111,176 | 549,223 | yes |
| `CSE-CIC-IDS2018/SQL Injection.csv` | 104,482 | 286 | no |
| `CSE-CIC-IDS2018/SSH-Bruteforce.csv` | 231,234,571 | 625,919 | yes |

Full-scan observed label counts:

| Label (original spelling) | Records |
|---|---:|
| Benign | 6,876,913 |
| Bot | 286,191 |
| Brute Force -Web | 611 |
| Brute Force -XSS | 230 |
| DDOS attack-HOIC | 686,012 |
| DDOS attack-LOIC-UDP | 1,730 |
| DDoS attacks-LOIC-HTTP | 576,191 |
| DoS attacks-GoldenEye | 41,508 |
| DoS attacks-Hulk | 461,912 |
| DoS attacks-SlowHTTPTest | 139,890 |
| DoS attacks-Slowloris | 10,990 |
| FTP-BruteForce | 193,360 |
| Infilteration | 161,934 |
| SQL Injection | 87 |
| SSH-Bruteforce | 187,589 |

Sample quality (first up to 1,000 rows per file):

| File | Missing cells | Duplicate rows | Infinite cells |
|---|---:|---:|---:|
| `Bot.csv` | 0 | 31 | 0 |
| `Brute Force -Web.csv` | 0 | 21 | 0 |
| `Brute Force -XSS.csv` | 0 | 3 | 0 |
| `DDOS attack-HOIC.csv` | 0 | 18 | 0 |
| `DDOS attack-LOIC-UDP.csv` | 0 | 3 | 0 |
| `DDoS attacks-LOIC-HTTP.csv` | 0 | 0 | 0 |
| `DoS attacks-GoldenEye.csv` | 0 | 6 | 0 |
| `DoS attacks-Hulk.csv` | 0 | 41 | 0 |
| `DoS attacks-SlowHTTPTest.csv` | 0 | 16 | 0 |
| `DoS attacks-Slowloris.csv` | 0 | 17 | 0 |
| `FTP-BruteForce.csv` | 0 | 17 | 0 |
| `Infilteration.csv` | 0 | 15 | 0 |
| `SQL Injection.csv` | 0 | 3 | 0 |
| `SSH-Bruteforce.csv` | 0 | 13 | 0 |

### unsw_nb15

2 files; 14,156,963 bytes (0.013 GiB); 257,673 records.

| File | Bytes | Rows | Above 100 MiB |
|---|---:|---:|---|
| `UNSW-NB15/UNSW_NB15_testing-set.parquet` | 4,538,929 | 82,332 | no |
| `UNSW-NB15/UNSW_NB15_training-set.parquet` | 9,618,034 | 175,341 | no |

Full-scan observed label counts:

| Label (original spelling) | Records |
|---|---:|
| Analysis | 2,677 |
| Backdoor | 2,329 |
| DoS | 16,353 |
| Exploits | 44,525 |
| Fuzzers | 24,246 |
| Generic | 58,871 |
| Normal | 93,000 |
| Reconnaissance | 13,987 |
| Shellcode | 1,511 |
| Worms | 174 |

Sample quality (first up to 1,000 rows per file):

| File | Missing cells | Duplicate rows | Infinite cells |
|---|---:|---:|---:|
| `UNSW_NB15_testing-set.parquet` | 0 | 187 | not assessed |
| `UNSW_NB15_training-set.parquet` | 0 | 9 | not assessed |
