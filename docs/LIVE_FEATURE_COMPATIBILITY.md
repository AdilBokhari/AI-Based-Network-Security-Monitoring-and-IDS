# Live feature compatibility with the frozen models

**No capture-derived model configuration is enabled.** This is an unresolved compatibility requirement, not a successful capture-to-prediction demonstration. Header flows are persisted as `blocked_feature_parity`; they do not become benign detections. Existing prepared-flow prediction and supervised SHAP remain available through the unchanged Week 5 model service.

## Evidence and preprocessing

This inventory checks all three preserved Week 2 `features.json` records against actual Week 5 `verification.json` contracts. Exact source hashes and per-feature records are in [compatibility.json](../results/monitoring/compatibility.json). Required cleaned inputs are 76 numeric for CICIDS2017, 76 numeric + string `protocol` for CSE-CIC-IDS2018, and 31 numeric + `proto`, `service`, `state` for UNSW-NB15. They are separate contracts, not a unified live schema.

The saved `FlowTransformer` uses its original numeric order, training-derived means, saved nominal one-hot categories and (where selected) training-fitted scaling. The AE has its separate benign-training preprocessing bundle. Tree/AE expanded dimensions are 76/76, 79/79 and 185/56 respectively. No capture module fits preprocessing or retrains models. Ordinary prepared-flow inference reuses these artifacts through `HybridPipeline.predict`; the capture adapter returns no model feature vector while blocked.

The API intentionally requires complete finite numeric inputs (absolute value <= 1e15) and saved categorical strings, with no nulls, booleans or numerical strings in JSON. The protected `/api/models/{dataset}/schema` endpoint supplies exact numeric/categorical order and trained vocabularies. A categorical `tcp` observation is not automatically a valid CSE protocol code. Week 2 imputation does not justify inventing absent capture features.

## Why prediction is blocked

Native flow lengths are IPv4/IPv6 total IP bytes; payload-byte counts are derived from declared transport lengths without inspecting contents. Durations/IAT use microseconds, first observed packet determines direction, single observations have unavailable IAT/sample deviation/rate where undefined, and the extractor does not reassemble streams. Matching a model column name does not prove matching units, direction, sample/population deviation, duplicate treatment or session boundaries. Exact derivative provenance and some units remain unresolved in [the original Week 2 audit](DATA_PREPROCESSING.md).

CIC bulk, subflow, active/idle, segment and byte definitions depend on the exact extractor/version/settings and must be compared against paired original PCAP/CSV fixtures before enabling inference. All required predictors remain in the trained models; dropping a column or assigning zero is not legitimate inference. The [official CIC dataset description](https://www.unb.ca/cic/datasets/ids-2017.html) attributes features to CICFlowMeter; it does not establish parity for this local derivative.

UNSW-NB15 combines Argus/Bro and additional algorithms according to [UNSW](https://research.unsw.edu.au/projects/unsw-nb15-dataset). Application fields such as response-body length, FTP login/commands and HTTP methods, plus history/state/service/loss/jitter definitions, are not reproduced by this header-only implementation. Port-based guessing is not a verified service classifier. These cannot be supplied under the current payload-free contract.

## Per-feature analysis

Order below is the saved numeric-then-categorical transformer order. Candidate means a measurable related statistic, **never a verified adapter output**. All rows remain unverified. Ranges are the whole-derivative Week 2 raw profile scan (not training-only limits or legitimate live ranges); missing ranges are explicitly unavailable.

### cicids2017

Required: 76; candidate-related fields: 28; enabled model inputs: **0**.

| Order | Required feature | Type | Observed derivative min / max | Related native statistic / limitation |
| --- | --- | --- | --- | --- |
| 1 | `flow_duration` | finite_number | 0.0 / 119999998.0 | duration_us; parity unverified |
| 2 | `total_fwd_packets` | finite_number | 1.0 / 219759.0 | forward.packets; parity unverified |
| 3 | `total_backward_packets` | finite_number | 0.0 / 291922.0 | backward.packets; parity unverified |
| 4 | `total_length_of_fwd_packets` | finite_number | 0.0 / 12900000.0 | forward.payload_bytes; parity unverified |
| 5 | `total_length_of_bwd_packets` | finite_number | 0.0 / 655453030.0 | backward.payload_bytes; parity unverified |
| 6 | `fwd_packet_length_max` | finite_number | 0.0 / 24820.0 | No validated header-only reconstruction; parity unverified |
| 7 | `fwd_packet_length_min` | finite_number | 0.0 / 2325.0 | No validated header-only reconstruction; parity unverified |
| 8 | `fwd_packet_length_mean` | finite_number | 0.0 / 5940.857143 | No validated header-only reconstruction; parity unverified |
| 9 | `fwd_packet_length_std` | finite_number | 0.0 / 7125.5968458437 | No validated header-only reconstruction; parity unverified |
| 10 | `bwd_packet_length_max` | finite_number | 0.0 / 19530.0 | No validated header-only reconstruction; parity unverified |
| 11 | `bwd_packet_length_min` | finite_number | 0.0 / 2896.0 | No validated header-only reconstruction; parity unverified |
| 12 | `bwd_packet_length_mean` | finite_number | 0.0 / 5800.5 | No validated header-only reconstruction; parity unverified |
| 13 | `bwd_packet_length_std` | finite_number | 0.0 / 8194.660487 | No validated header-only reconstruction; parity unverified |
| 14 | `flow_bytes_s` | finite_number | 0.0 / 2071000000.0 | No validated header-only reconstruction; parity unverified |
| 15 | `flow_packets_s` | finite_number | 0.016701329 / 4000000.0 | No validated header-only reconstruction; parity unverified |
| 16 | `flow_iat_mean` | finite_number | 0.0 / 120000000.0 | iat_us.mean; parity unverified |
| 17 | `flow_iat_std` | finite_number | 0.0 / 84800261.5664079 | iat_us.std_sample; parity unverified |
| 18 | `flow_iat_max` | finite_number | 0.0 / 120000000.0 | iat_us.max; parity unverified |
| 19 | `flow_iat_min` | finite_number | 0.0 / 120000000.0 | iat_us.min; parity unverified |
| 20 | `fwd_iat_total` | finite_number | 0.0 / 120000000.0 | forward.iat_us.sum; parity unverified |
| 21 | `fwd_iat_mean` | finite_number | 0.0 / 120000000.0 | forward.iat_us.mean; parity unverified |
| 22 | `fwd_iat_std` | finite_number | 0.0 / 84602929.2769822 | forward.iat_us.std_sample; parity unverified |
| 23 | `fwd_iat_max` | finite_number | 0.0 / 120000000.0 | forward.iat_us.max; parity unverified |
| 24 | `fwd_iat_min` | finite_number | 0.0 / 120000000.0 | forward.iat_us.min; parity unverified |
| 25 | `bwd_iat_total` | finite_number | 0.0 / 120000000.0 | backward.iat_us.sum; parity unverified |
| 26 | `bwd_iat_mean` | finite_number | 0.0 / 120000000.0 | backward.iat_us.mean; parity unverified |
| 27 | `bwd_iat_std` | finite_number | 0.0 / 84418013.7826341 | backward.iat_us.std_sample; parity unverified |
| 28 | `bwd_iat_max` | finite_number | 0.0 / 120000000.0 | backward.iat_us.max; parity unverified |
| 29 | `bwd_iat_min` | finite_number | 0.0 / 120000000.0 | backward.iat_us.min; parity unverified |
| 30 | `fwd_psh_flags` | finite_number | 0.0 / 1.0 | No validated header-only reconstruction; parity unverified |
| 31 | `bwd_psh_flags` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 32 | `fwd_urg_flags` | finite_number | 0.0 / 1.0 | No validated header-only reconstruction; parity unverified |
| 33 | `bwd_urg_flags` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 34 | `fwd_header_length` | finite_number | 0.0 / 4644908.0 | No validated header-only reconstruction; parity unverified |
| 35 | `bwd_header_length` | finite_number | 0.0 / 5838440.0 | No validated header-only reconstruction; parity unverified |
| 36 | `fwd_packets_s` | finite_number | 0.0 / 3000000.0 | No validated header-only reconstruction; parity unverified |
| 37 | `bwd_packets_s` | finite_number | 0.0 / 2000000.0 | No validated header-only reconstruction; parity unverified |
| 38 | `min_packet_length` | finite_number | 0.0 / 1448.0 | No validated header-only reconstruction; parity unverified |
| 39 | `max_packet_length` | finite_number | 0.0 / 24820.0 | No validated header-only reconstruction; parity unverified |
| 40 | `packet_length_mean` | finite_number | 0.0 / 3337.142857 | No validated header-only reconstruction; parity unverified |
| 41 | `packet_length_std` | finite_number | 0.0 / 4731.522394 | No validated header-only reconstruction; parity unverified |
| 42 | `packet_length_variance` | finite_number | 0.0 / 22400000.0 | No validated header-only reconstruction; parity unverified |
| 43 | `fin_flag_count` | finite_number | 0.0 / 1.0 | tcp_flags.fin; parity unverified |
| 44 | `syn_flag_count` | finite_number | 0.0 / 1.0 | tcp_flags.syn; parity unverified |
| 45 | `rst_flag_count` | finite_number | 0.0 / 1.0 | tcp_flags.rst; parity unverified |
| 46 | `psh_flag_count` | finite_number | 0.0 / 1.0 | tcp_flags.psh; parity unverified |
| 47 | `ack_flag_count` | finite_number | 0.0 / 1.0 | tcp_flags.ack; parity unverified |
| 48 | `urg_flag_count` | finite_number | 0.0 / 1.0 | tcp_flags.urg; parity unverified |
| 49 | `cwe_flag_count` | finite_number | 0.0 / 1.0 | No validated header-only reconstruction; parity unverified |
| 50 | `ece_flag_count` | finite_number | 0.0 / 1.0 | tcp_flags.ece; parity unverified |
| 51 | `down_up_ratio` | finite_number | 0.0 / 156.0 | No validated header-only reconstruction; parity unverified |
| 52 | `average_packet_size` | finite_number | 0.0 / 3893.333333 | No validated header-only reconstruction; parity unverified |
| 53 | `avg_fwd_segment_size` | finite_number | 0.0 / 5940.857143 | No validated header-only reconstruction; parity unverified |
| 54 | `avg_bwd_segment_size` | finite_number | 0.0 / 5800.5 | No validated header-only reconstruction; parity unverified |
| 55 | `fwd_avg_bytes_bulk` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 56 | `fwd_avg_packets_bulk` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 57 | `fwd_avg_bulk_rate` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 58 | `bwd_avg_bytes_bulk` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 59 | `bwd_avg_packets_bulk` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 60 | `bwd_avg_bulk_rate` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 61 | `subflow_fwd_packets` | finite_number | 1.0 / 219759.0 | No validated header-only reconstruction; parity unverified |
| 62 | `subflow_fwd_bytes` | finite_number | 0.0 / 12870338.0 | No validated header-only reconstruction; parity unverified |
| 63 | `subflow_bwd_packets` | finite_number | 0.0 / 291922.0 | No validated header-only reconstruction; parity unverified |
| 64 | `subflow_bwd_bytes` | finite_number | 0.0 / 655453030.0 | No validated header-only reconstruction; parity unverified |
| 65 | `init_win_bytes_forward` | finite_number | 0.0 / 65535.0 | forward.initial_tcp_window; parity unverified |
| 66 | `init_win_bytes_backward` | finite_number | 0.0 / 65535.0 | backward.initial_tcp_window; parity unverified |
| 67 | `act_data_pkt_fwd` | finite_number | 0.0 / 213557.0 | No validated header-only reconstruction; parity unverified |
| 68 | `min_seg_size_forward` | finite_number | 0.0 / 138.0 | No validated header-only reconstruction; parity unverified |
| 69 | `active_mean` | finite_number | 0.0 / 110000000.0 | No validated header-only reconstruction; parity unverified |
| 70 | `active_std` | finite_number | 0.0 / 74200000.0 | No validated header-only reconstruction; parity unverified |
| 71 | `active_max` | finite_number | 0.0 / 110000000.0 | No validated header-only reconstruction; parity unverified |
| 72 | `active_min` | finite_number | 0.0 / 110000000.0 | No validated header-only reconstruction; parity unverified |
| 73 | `idle_mean` | finite_number | 0.0 / 120000000.0 | No validated header-only reconstruction; parity unverified |
| 74 | `idle_std` | finite_number | 0.0 / 76900000.0 | No validated header-only reconstruction; parity unverified |
| 75 | `idle_max` | finite_number | 0.0 / 120000000.0 | No validated header-only reconstruction; parity unverified |
| 76 | `idle_min` | finite_number | 0.0 / 120000000.0 | No validated header-only reconstruction; parity unverified |

### cse_cic_ids2018

Required: 77; candidate-related fields: 29; enabled model inputs: **0**.

| Order | Required feature | Type | Observed derivative min / max | Related native statistic / limitation |
| --- | --- | --- | --- | --- |
| 1 | `flow_duration` | finite_number | 0.0 / 120000000.0 | duration_us; parity unverified |
| 2 | `tot_fwd_pkts` | finite_number | 1.0 / 309629.0 | forward.packets; parity unverified |
| 3 | `tot_bwd_pkts` | finite_number | 0.0 / 123118.0 | backward.packets; parity unverified |
| 4 | `totlen_fwd_pkts` | finite_number | 0.0 / 41765677.0 | forward.payload_bytes; parity unverified |
| 5 | `totlen_bwd_pkts` | finite_number | 0.0 / 156360426.0 | backward.payload_bytes; parity unverified |
| 6 | `fwd_pkt_len_max` | finite_number | 0.0 / 64440.0 | No validated header-only reconstruction; parity unverified |
| 7 | `fwd_pkt_len_min` | finite_number | 0.0 / 1460.0 | No validated header-only reconstruction; parity unverified |
| 8 | `fwd_pkt_len_mean` | finite_number | 0.0 / 16529.3138401559 | No validated header-only reconstruction; parity unverified |
| 9 | `fwd_pkt_len_std` | finite_number | 0.0 / 18401.5827717299 | No validated header-only reconstruction; parity unverified |
| 10 | `bwd_pkt_len_max` | finite_number | 0.0 / 31469.0 | No validated header-only reconstruction; parity unverified |
| 11 | `bwd_pkt_len_min` | finite_number | 0.0 / 1460.0 | No validated header-only reconstruction; parity unverified |
| 12 | `bwd_pkt_len_mean` | finite_number | 0.0 / 3110.840206 | No validated header-only reconstruction; parity unverified |
| 13 | `bwd_pkt_len_std` | finite_number | 0.0 / 2316.3292799888 | No validated header-only reconstruction; parity unverified |
| 14 | `flow_byts_s` | finite_number | 0.0 / 1806642857.0 | No validated header-only reconstruction; parity unverified |
| 15 | `flow_pkts_s` | finite_number | 0.0 / 4000000.0 | No validated header-only reconstruction; parity unverified |
| 16 | `flow_iat_mean` | finite_number | 0.0 / 120000000.0 | iat_us.mean; parity unverified |
| 17 | `flow_iat_std` | finite_number | 0.0 / 424473900119.579 | iat_us.std_sample; parity unverified |
| 18 | `flow_iat_max` | finite_number | 0.0 / 979781000000.0 | iat_us.max; parity unverified |
| 19 | `flow_iat_min` | finite_number | 0.0 / 120000000.0 | iat_us.min; parity unverified |
| 20 | `fwd_iat_tot` | finite_number | 0.0 / 120000000.0 | forward.iat_us.sum; parity unverified |
| 21 | `fwd_iat_mean` | finite_number | 0.0 / 120000000.0 | forward.iat_us.mean; parity unverified |
| 22 | `fwd_iat_std` | finite_number | 0.0 / 424473900119.579 | forward.iat_us.std_sample; parity unverified |
| 23 | `fwd_iat_max` | finite_number | 0.0 / 979781000000.0 | forward.iat_us.max; parity unverified |
| 24 | `fwd_iat_min` | finite_number | 0.0 / 120000000.0 | forward.iat_us.min; parity unverified |
| 25 | `bwd_iat_tot` | finite_number | 0.0 / 120000000.0 | backward.iat_us.sum; parity unverified |
| 26 | `bwd_iat_mean` | finite_number | 0.0 / 120000000.0 | backward.iat_us.mean; parity unverified |
| 27 | `bwd_iat_std` | finite_number | 0.0 / 84800000.0 | backward.iat_us.std_sample; parity unverified |
| 28 | `bwd_iat_max` | finite_number | 0.0 / 120000000.0 | backward.iat_us.max; parity unverified |
| 29 | `bwd_iat_min` | finite_number | 0.0 / 120000000.0 | backward.iat_us.min; parity unverified |
| 30 | `fwd_psh_flags` | finite_number | 0.0 / 1.0 | No validated header-only reconstruction; parity unverified |
| 31 | `bwd_psh_flags` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 32 | `fwd_urg_flags` | finite_number | 0.0 / 1.0 | No validated header-only reconstruction; parity unverified |
| 33 | `bwd_urg_flags` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 34 | `fwd_header_len` | finite_number | 0.0 / 2477032.0 | No validated header-only reconstruction; parity unverified |
| 35 | `bwd_header_len` | finite_number | 0.0 / 2462372.0 | No validated header-only reconstruction; parity unverified |
| 36 | `fwd_pkts_s` | finite_number | 0.0 / 4000000.0 | No validated header-only reconstruction; parity unverified |
| 37 | `bwd_pkts_s` | finite_number | 0.0 / 2000000.0 | No validated header-only reconstruction; parity unverified |
| 38 | `pkt_len_min` | finite_number | 0.0 / 1460.0 | No validated header-only reconstruction; parity unverified |
| 39 | `pkt_len_max` | finite_number | 0.0 / 64440.0 | No validated header-only reconstruction; parity unverified |
| 40 | `pkt_len_mean` | finite_number | 0.0 / 3326.9937254902 | No validated header-only reconstruction; parity unverified |
| 41 | `pkt_len_std` | finite_number | 0.0 / 10579.8091239129 | No validated header-only reconstruction; parity unverified |
| 42 | `pkt_len_var` | finite_number | 0.0 / 111932361.098431 | No validated header-only reconstruction; parity unverified |
| 43 | `fin_flag_cnt` | finite_number | 0.0 / 1.0 | tcp_flags.fin; parity unverified |
| 44 | `syn_flag_cnt` | finite_number | 0.0 / 1.0 | tcp_flags.syn; parity unverified |
| 45 | `rst_flag_cnt` | finite_number | 0.0 / 1.0 | tcp_flags.rst; parity unverified |
| 46 | `psh_flag_cnt` | finite_number | 0.0 / 1.0 | tcp_flags.psh; parity unverified |
| 47 | `ack_flag_cnt` | finite_number | 0.0 / 1.0 | tcp_flags.ack; parity unverified |
| 48 | `urg_flag_cnt` | finite_number | 0.0 / 1.0 | tcp_flags.urg; parity unverified |
| 49 | `cwe_flag_count` | finite_number | 0.0 / 1.0 | No validated header-only reconstruction; parity unverified |
| 50 | `ece_flag_cnt` | finite_number | 0.0 / 1.0 | tcp_flags.ece; parity unverified |
| 51 | `down_up_ratio` | finite_number | 0.0 / 237.0 | No validated header-only reconstruction; parity unverified |
| 52 | `pkt_size_avg` | finite_number | 0.0 / 3328.2989407611 | No validated header-only reconstruction; parity unverified |
| 53 | `fwd_seg_size_avg` | finite_number | 0.0 / 16529.3138401559 | No validated header-only reconstruction; parity unverified |
| 54 | `bwd_seg_size_avg` | finite_number | 0.0 / 3110.840206 | No validated header-only reconstruction; parity unverified |
| 55 | `fwd_byts_b_avg` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 56 | `fwd_pkts_b_avg` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 57 | `fwd_blk_rate_avg` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 58 | `bwd_byts_b_avg` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 59 | `bwd_pkts_b_avg` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 60 | `bwd_blk_rate_avg` | finite_number | 0.0 / 0.0 | No validated header-only reconstruction; parity unverified |
| 61 | `subflow_fwd_pkts` | finite_number | 1.0 / 309629.0 | No validated header-only reconstruction; parity unverified |
| 62 | `subflow_fwd_byts` | finite_number | 0.0 / 41765677.0 | No validated header-only reconstruction; parity unverified |
| 63 | `subflow_bwd_pkts` | finite_number | 0.0 / 123118.0 | No validated header-only reconstruction; parity unverified |
| 64 | `subflow_bwd_byts` | finite_number | 0.0 / 156360426.0 | No validated header-only reconstruction; parity unverified |
| 65 | `init_fwd_win_byts` | finite_number | 0.0 / 65535.0 | forward.initial_tcp_window; parity unverified |
| 66 | `init_bwd_win_byts` | finite_number | 0.0 / 65535.0 | backward.initial_tcp_window; parity unverified |
| 67 | `fwd_act_data_pkts` | finite_number | 0.0 / 309628.0 | No validated header-only reconstruction; parity unverified |
| 68 | `fwd_seg_size_min` | finite_number | 0.0 / 48.0 | No validated header-only reconstruction; parity unverified |
| 69 | `active_mean` | finite_number | 0.0 / 114000000.0 | No validated header-only reconstruction; parity unverified |
| 70 | `active_std` | finite_number | 0.0 / 74953355.57532671 | No validated header-only reconstruction; parity unverified |
| 71 | `active_max` | finite_number | 0.0 / 114000000.0 | No validated header-only reconstruction; parity unverified |
| 72 | `active_min` | finite_number | 0.0 / 114000000.0 | No validated header-only reconstruction; parity unverified |
| 73 | `idle_mean` | finite_number | 0.0 / 395571421052.63104 | No validated header-only reconstruction; parity unverified |
| 74 | `idle_std` | finite_number | 0.0 / 243268209256.922 | No validated header-only reconstruction; parity unverified |
| 75 | `idle_max` | finite_number | 0.0 / 979781000000.0 | No validated header-only reconstruction; parity unverified |
| 76 | `idle_min` | finite_number | 0.0 / 51960000000.0 | No validated header-only reconstruction; parity unverified |
| 77 | `protocol` | category | unavailable | protocol (saved string vocabulary, not automatic numeric substitution); parity unverified |

### unsw_nb15

Required: 34; candidate-related fields: 9; enabled model inputs: **0**.

| Order | Required feature | Type | Observed derivative min / max | Related native statistic / limitation |
| --- | --- | --- | --- | --- |
| 1 | `dur` | finite_number | 0.0 / 59.9999885559082 | duration_us / 1e6; parity unverified |
| 2 | `spkts` | finite_number | 1.0 / 10646.0 | forward.packets; parity unverified |
| 3 | `dpkts` | finite_number | 0.0 / 11018.0 | backward.packets; parity unverified |
| 4 | `sbytes` | finite_number | 24.0 / 14355774.0 | forward.ip_bytes; parity unverified |
| 5 | `dbytes` | finite_number | 0.0 / 14657531.0 | backward.ip_bytes; parity unverified |
| 6 | `rate` | finite_number | 0.0 / 1000000.0 | packets_per_second; parity unverified |
| 7 | `sload` | finite_number | 0.0 / 5988000256.0 | No validated header-only reconstruction; parity unverified |
| 8 | `dload` | finite_number | 0.0 / 22422730.0 | No validated header-only reconstruction; parity unverified |
| 9 | `sloss` | finite_number | 0.0 / 5319.0 | No validated header-only reconstruction; parity unverified |
| 10 | `dloss` | finite_number | 0.0 / 5507.0 | No validated header-only reconstruction; parity unverified |
| 11 | `sinpkt` | finite_number | 0.0 / 84371.4921875 | No validated header-only reconstruction; parity unverified |
| 12 | `dinpkt` | finite_number | 0.0 / 57739.23828125 | No validated header-only reconstruction; parity unverified |
| 13 | `sjit` | finite_number | 0.0 / 1483830.875 | No validated header-only reconstruction; parity unverified |
| 14 | `djit` | finite_number | 0.0 / 463199.25 | No validated header-only reconstruction; parity unverified |
| 15 | `swin` | finite_number | 0.0 / 255.0 | forward.initial_tcp_window; parity unverified |
| 16 | `stcpb` | finite_number | 0.0 / 4294958913.0 | No validated header-only reconstruction; parity unverified |
| 17 | `dtcpb` | finite_number | 0.0 / 4294881924.0 | No validated header-only reconstruction; parity unverified |
| 18 | `dwin` | finite_number | 0.0 / 255.0 | backward.initial_tcp_window; parity unverified |
| 19 | `tcprtt` | finite_number | 0.0 / 3.821465015411377 | No validated header-only reconstruction; parity unverified |
| 20 | `synack` | finite_number | 0.0 / 3.22678804397583 | No validated header-only reconstruction; parity unverified |
| 21 | `ackdat` | finite_number | 0.0 / 2.9287779331207275 | No validated header-only reconstruction; parity unverified |
| 22 | `smean` | finite_number | 24.0 / 1504.0 | No validated header-only reconstruction; parity unverified |
| 23 | `dmean` | finite_number | 0.0 / 1500.0 | No validated header-only reconstruction; parity unverified |
| 24 | `trans_depth` | finite_number | 0.0 / 172.0 | No validated header-only reconstruction; parity unverified |
| 25 | `response_body_len` | finite_number | 0.0 / 6558056.0 | No validated header-only reconstruction; parity unverified |
| 26 | `ct_src_dport_ltm` | finite_number | 1.0 / 59.0 | No validated header-only reconstruction; parity unverified |
| 27 | `ct_dst_sport_ltm` | finite_number | 1.0 / 46.0 | No validated header-only reconstruction; parity unverified |
| 28 | `is_ftp_login` | finite_number | 0.0 / 4.0 | No validated header-only reconstruction; parity unverified |
| 29 | `ct_ftp_cmd` | finite_number | 0.0 / 4.0 | No validated header-only reconstruction; parity unverified |
| 30 | `ct_flw_http_mthd` | finite_number | 0.0 / 30.0 | No validated header-only reconstruction; parity unverified |
| 31 | `is_sm_ips_ports` | finite_number | 0.0 / 1.0 | No validated header-only reconstruction; parity unverified |
| 32 | `proto` | category | unavailable | protocol; parity unverified |
| 33 | `service` | category | unavailable | No validated header-only reconstruction; parity unverified |
| 34 | `state` | category | unavailable | No validated header-only reconstruction; parity unverified |

## Acceptance gate and Week 8 work

Adapters are dataset-specific and fail closed even if submitted native JSON contains every familiar training feature name. No operator/UI override can turn a compatibility failure into a prediction. Before enabling a model, pin a trusted extractor, resolve dataset/version/unit provenance, compare every required feature on independently paired PCAP/CSV cases including edge cases, verify ordering/categories/scaling and expected missingness, then add independent parity tests and a reviewed gate. No new training or substitute model was introduced. The requested live capture → actual IDS prediction → alert/SHAP chain remains incomplete for these models.
