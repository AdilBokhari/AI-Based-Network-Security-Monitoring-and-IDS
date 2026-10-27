# Feature selection report

The tables below are generated from training-only diagnostics. All feature order and types are in `reports/week2/<dataset>/features.json`. Full original-column mappings are in each profile. Numeric means/min/max describe cleaned nonnegative finite measurements; exact native units remain pending where the local derivative has no authoritative dictionary. No cross-dataset column equivalence is asserted.


## cicids2017

| Normalized column | Action | Type | Training constant | Training zero fraction |
|---|---|---|---|---:|
| flow_duration | retain | numeric | False | 0.120% |
| total_fwd_packets | retain | numeric | False | 0.000% |
| total_backward_packets | retain | numeric | False | 15.890% |
| total_length_of_fwd_packets | retain | numeric | False | 15.346% |
| total_length_of_bwd_packets | retain | numeric | False | 24.924% |
| fwd_packet_length_max | retain | numeric | False | 15.346% |
| fwd_packet_length_min | retain | numeric | False | 45.994% |
| fwd_packet_length_mean | retain | numeric | False | 15.346% |
| fwd_packet_length_std | retain | numeric | False | 65.360% |
| bwd_packet_length_max | retain | numeric | False | 24.924% |
| bwd_packet_length_min | retain | numeric | False | 50.701% |
| bwd_packet_length_mean | retain | numeric | False | 24.924% |
| bwd_packet_length_std | retain | numeric | False | 71.605% |
| flow_bytes_s | retain | numeric | False | 12.076% |
| flow_packets_s | retain | numeric | False | 0.000% |
| flow_iat_mean | retain | numeric | False | 0.120% |
| flow_iat_std | retain | numeric | False | 35.177% |
| flow_iat_max | retain | numeric | False | 0.120% |
| flow_iat_min | retain | numeric | False | 2.691% |
| fwd_iat_total | retain | numeric | False | 25.233% |
| fwd_iat_mean | retain | numeric | False | 25.233% |
| fwd_iat_std | retain | numeric | False | 62.745% |
| fwd_iat_max | retain | numeric | False | 25.233% |
| fwd_iat_min | retain | numeric | False | 26.357% |
| bwd_iat_total | retain | numeric | False | 44.073% |
| bwd_iat_mean | retain | numeric | False | 44.073% |
| bwd_iat_std | retain | numeric | False | 71.346% |
| bwd_iat_max | retain | numeric | False | 44.073% |
| bwd_iat_min | retain | numeric | False | 44.434% |
| fwd_psh_flags | retain | numeric | False | 95.349% |
| bwd_psh_flags | retain | numeric | True | 100.000% |
| fwd_urg_flags | retain | numeric | False | 99.996% |
| bwd_urg_flags | retain | numeric | True | 100.000% |
| fwd_header_length | retain | numeric | False | 0.061% |
| bwd_header_length | retain | numeric | False | 15.895% |
| fwd_packets_s | retain | numeric | False | 0.123% |
| bwd_packets_s | retain | numeric | False | 15.931% |
| min_packet_length | retain | numeric | False | 46.937% |
| max_packet_length | retain | numeric | False | 12.141% |
| packet_length_mean | retain | numeric | False | 12.141% |
| packet_length_std | retain | numeric | False | 25.071% |
| packet_length_variance | retain | numeric | False | 25.071% |
| fin_flag_count | retain | numeric | False | 96.550% |
| syn_flag_count | retain | numeric | False | 95.349% |
| rst_flag_count | retain | numeric | False | 99.975% |
| psh_flag_count | retain | numeric | False | 69.832% |
| ack_flag_count | retain | numeric | False | 68.734% |
| urg_flag_count | retain | numeric | False | 90.490% |
| cwe_flag_count | retain | numeric | False | 99.996% |
| ece_flag_count | retain | numeric | False | 99.975% |
| down_up_ratio | retain | numeric | False | 36.888% |
| average_packet_size | retain | numeric | False | 12.141% |
| avg_fwd_segment_size | retain | numeric | False | 15.346% |
| avg_bwd_segment_size | retain | numeric | False | 24.924% |
| fwd_avg_bytes_bulk | retain | numeric | True | 100.000% |
| fwd_avg_packets_bulk | retain | numeric | True | 100.000% |
| fwd_avg_bulk_rate | retain | numeric | True | 100.000% |
| bwd_avg_bytes_bulk | retain | numeric | True | 100.000% |
| bwd_avg_packets_bulk | retain | numeric | True | 100.000% |
| bwd_avg_bulk_rate | retain | numeric | True | 100.000% |
| subflow_fwd_packets | retain | numeric | False | 0.000% |
| subflow_fwd_bytes | retain | numeric | False | 15.346% |
| subflow_bwd_packets | retain | numeric | False | 15.890% |
| subflow_bwd_bytes | retain | numeric | False | 24.924% |
| init_win_bytes_forward | retain | numeric | False | 3.436% |
| init_win_bytes_backward | retain | numeric | False | 9.660% |
| act_data_pkt_fwd | retain | numeric | False | 33.530% |
| min_seg_size_forward | retain | numeric | False | 0.063% |
| active_mean | retain | numeric | False | 80.265% |
| active_std | retain | numeric | False | 92.751% |
| active_max | retain | numeric | False | 80.265% |
| active_min | retain | numeric | False | 80.265% |
| idle_mean | retain | numeric | False | 79.964% |
| idle_std | retain | numeric | False | 91.914% |
| idle_max | retain | numeric | False | 79.964% |
| idle_min | retain | numeric | False | 79.964% |
| destination_port | exclude | target/metadata | n/a | n/a |
| fwd_header_length_1 | exclude | target/metadata | n/a | n/a |
| label | target_only | target/metadata | n/a | n/a |

Excluded-column rationale: `destination_port`: Reserve as metadata: service/attack-schedule shortcut risk; no IP/time fields for independent host validation; `fwd_header_length_1`: Repeated header measurement; exclude duplicate-header candidate from predictors.

High-cardinality fields (>1,000 estimated distinct values): flow_duration, total_fwd_packets, total_backward_packets, total_length_of_fwd_packets, total_length_of_bwd_packets, fwd_packet_length_max, fwd_packet_length_mean, fwd_packet_length_std, bwd_packet_length_max, bwd_packet_length_mean, bwd_packet_length_std, flow_bytes_s, flow_packets_s, flow_iat_mean, flow_iat_std, flow_iat_max, flow_iat_min, fwd_iat_total, fwd_iat_mean, fwd_iat_std, fwd_iat_max, fwd_iat_min, bwd_iat_total, bwd_iat_mean, bwd_iat_std, bwd_iat_max, bwd_iat_min, fwd_header_length, bwd_header_length, fwd_packets_s, bwd_packets_s, max_packet_length, packet_length_mean, packet_length_std, packet_length_variance, average_packet_size, avg_fwd_segment_size, avg_bwd_segment_size, subflow_fwd_packets, subflow_fwd_bytes, subflow_bwd_packets, subflow_bwd_bytes, init_win_bytes_forward, init_win_bytes_backward, act_data_pkt_fwd, active_mean, active_std, active_max, active_min, idle_mean, idle_std, idle_max, idle_min. Continuous features naturally have many values; this is not by itself an exclusion rule.

Effectively zero-constant at >=99.9% of training rows: bwd_psh_flags, fwd_urg_flags, bwd_urg_flags, rst_flag_count, cwe_flag_count, ece_flag_count, fwd_avg_bytes_bulk, fwd_avg_packets_bulk, fwd_avg_bulk_rate, bwd_avg_bytes_bulk, bwd_avg_packets_bulk, bwd_avg_bulk_rate. This diagnostic does not delete rare nonzero information.


## cse_cic_ids2018

| Normalized column | Action | Type | Training constant | Training zero fraction |
|---|---|---|---|---:|
| flow_duration | retain | numeric | False | 0.466% |
| tot_fwd_pkts | retain | numeric | False | 0.000% |
| tot_bwd_pkts | retain | numeric | False | 29.872% |
| totlen_fwd_pkts | retain | numeric | False | 35.702% |
| totlen_bwd_pkts | retain | numeric | False | 40.698% |
| fwd_pkt_len_max | retain | numeric | False | 35.702% |
| fwd_pkt_len_min | retain | numeric | False | 79.471% |
| fwd_pkt_len_mean | retain | numeric | False | 35.702% |
| fwd_pkt_len_std | retain | numeric | False | 56.040% |
| bwd_pkt_len_max | retain | numeric | False | 40.698% |
| bwd_pkt_len_min | retain | numeric | False | 80.157% |
| bwd_pkt_len_mean | retain | numeric | False | 40.698% |
| bwd_pkt_len_std | retain | numeric | False | 60.369% |
| flow_byts_s | retain | numeric | False | 35.904% |
| flow_pkts_s | retain | numeric | False | 14.527% |
| flow_iat_mean | retain | numeric | False | 0.466% |
| flow_iat_std | retain | numeric | False | 48.796% |
| flow_iat_max | retain | numeric | False | 0.466% |
| flow_iat_min | retain | numeric | False | 4.650% |
| fwd_iat_tot | retain | numeric | False | 23.680% |
| fwd_iat_mean | retain | numeric | False | 23.680% |
| fwd_iat_std | retain | numeric | False | 53.595% |
| fwd_iat_max | retain | numeric | False | 23.680% |
| fwd_iat_min | retain | numeric | False | 24.312% |
| bwd_iat_tot | retain | numeric | False | 56.184% |
| bwd_iat_mean | retain | numeric | False | 56.184% |
| bwd_iat_std | retain | numeric | False | 64.040% |
| bwd_iat_max | retain | numeric | False | 56.184% |
| bwd_iat_min | retain | numeric | False | 59.517% |
| fwd_psh_flags | retain | numeric | False | 96.963% |
| bwd_psh_flags | retain | numeric | True | 100.000% |
| fwd_urg_flags | retain | numeric | False | 99.973% |
| bwd_urg_flags | retain | numeric | True | 100.000% |
| fwd_header_len | retain | numeric | False | 1.122% |
| bwd_header_len | retain | numeric | False | 29.923% |
| fwd_pkts_s | retain | numeric | False | 0.467% |
| bwd_pkts_s | retain | numeric | False | 29.877% |
| pkt_len_min | retain | numeric | False | 79.642% |
| pkt_len_max | retain | numeric | False | 35.661% |
| pkt_len_mean | retain | numeric | False | 35.661% |
| pkt_len_std | retain | numeric | False | 36.513% |
| pkt_len_var | retain | numeric | False | 36.513% |
| fin_flag_cnt | retain | numeric | False | 99.587% |
| syn_flag_cnt | retain | numeric | False | 96.963% |
| rst_flag_cnt | retain | numeric | False | 81.784% |
| psh_flag_cnt | retain | numeric | False | 60.348% |
| ack_flag_cnt | retain | numeric | False | 61.326% |
| urg_flag_cnt | retain | numeric | False | 95.997% |
| cwe_flag_count | retain | numeric | False | 99.973% |
| ece_flag_cnt | retain | numeric | False | 81.784% |
| down_up_ratio | retain | numeric | False | 55.802% |
| pkt_size_avg | retain | numeric | False | 35.661% |
| fwd_seg_size_avg | retain | numeric | False | 35.702% |
| bwd_seg_size_avg | retain | numeric | False | 40.698% |
| fwd_byts_b_avg | retain | numeric | True | 100.000% |
| fwd_pkts_b_avg | retain | numeric | True | 100.000% |
| fwd_blk_rate_avg | retain | numeric | True | 100.000% |
| bwd_byts_b_avg | retain | numeric | True | 100.000% |
| bwd_pkts_b_avg | retain | numeric | True | 100.000% |
| bwd_blk_rate_avg | retain | numeric | True | 100.000% |
| subflow_fwd_pkts | retain | numeric | False | 0.000% |
| subflow_fwd_byts | retain | numeric | False | 35.702% |
| subflow_bwd_pkts | retain | numeric | False | 29.872% |
| subflow_bwd_byts | retain | numeric | False | 40.698% |
| init_fwd_win_byts | retain | numeric | False | 0.412% |
| init_bwd_win_byts | retain | numeric | False | 6.452% |
| fwd_act_data_pkts | retain | numeric | False | 52.781% |
| fwd_seg_size_min | retain | numeric | False | 1.122% |
| active_mean | retain | numeric | False | 92.248% |
| active_std | retain | numeric | False | 94.477% |
| active_max | retain | numeric | False | 92.248% |
| active_min | retain | numeric | False | 92.248% |
| idle_mean | retain | numeric | False | 86.000% |
| idle_std | retain | numeric | False | 93.566% |
| idle_max | retain | numeric | False | 86.000% |
| idle_min | retain | numeric | False | 86.000% |
| protocol | one_hot | categorical | False | n/a |
| dst_port | exclude | target/metadata | n/a | n/a |
| label | target_only | target/metadata | n/a | n/a |

Excluded-column rationale: `dst_port`: Reserve as metadata: potential service/attack-schedule shortcut; assess only in a later training-only ablation.

High-cardinality fields (>1,000 estimated distinct values): flow_duration, tot_fwd_pkts, tot_bwd_pkts, totlen_fwd_pkts, totlen_bwd_pkts, fwd_pkt_len_max, fwd_pkt_len_mean, fwd_pkt_len_std, bwd_pkt_len_max, bwd_pkt_len_mean, bwd_pkt_len_std, flow_byts_s, flow_pkts_s, flow_iat_mean, flow_iat_std, flow_iat_max, flow_iat_min, fwd_iat_tot, fwd_iat_mean, fwd_iat_std, fwd_iat_max, fwd_iat_min, bwd_iat_tot, bwd_iat_mean, bwd_iat_std, bwd_iat_max, bwd_iat_min, fwd_header_len, bwd_header_len, fwd_pkts_s, bwd_pkts_s, pkt_len_max, pkt_len_mean, pkt_len_std, pkt_len_var, pkt_size_avg, fwd_seg_size_avg, bwd_seg_size_avg, subflow_fwd_pkts, subflow_fwd_byts, subflow_bwd_pkts, subflow_bwd_byts, init_fwd_win_byts, init_bwd_win_byts, fwd_act_data_pkts, active_mean, active_std, active_max, active_min, idle_mean, idle_std, idle_max, idle_min. Continuous features naturally have many values; this is not by itself an exclusion rule.

Effectively zero-constant at >=99.9% of training rows: bwd_psh_flags, fwd_urg_flags, bwd_urg_flags, cwe_flag_count, fwd_byts_b_avg, fwd_pkts_b_avg, fwd_blk_rate_avg, bwd_byts_b_avg, bwd_pkts_b_avg, bwd_blk_rate_avg. This diagnostic does not delete rare nonzero information.


## unsw_nb15

| Normalized column | Action | Type | Training constant | Training zero fraction |
|---|---|---|---|---:|
| dur | retain | numeric | False | 1.018% |
| spkts | retain | numeric | False | 0.000% |
| dpkts | retain | numeric | False | 26.742% |
| sbytes | retain | numeric | False | 0.000% |
| dbytes | retain | numeric | False | 26.742% |
| rate | retain | numeric | False | 1.208% |
| sload | retain | numeric | False | 1.213% |
| dload | retain | numeric | False | 26.747% |
| sloss | retain | numeric | False | 35.970% |
| dloss | retain | numeric | False | 36.550% |
| sinpkt | retain | numeric | False | 0.228% |
| dinpkt | retain | numeric | False | 26.750% |
| sjit | retain | numeric | False | 30.466% |
| djit | retain | numeric | False | 34.317% |
| swin | retain | numeric | False | 35.921% |
| stcpb | retain | numeric | False | 36.247% |
| dtcpb | retain | numeric | False | 36.252% |
| dwin | retain | numeric | False | 36.253% |
| tcprtt | retain | numeric | False | 36.297% |
| synack | retain | numeric | False | 36.297% |
| ackdat | retain | numeric | False | 36.298% |
| smean | retain | numeric | False | 0.000% |
| dmean | retain | numeric | False | 26.742% |
| trans_depth | retain | numeric | False | 85.672% |
| response_body_len | retain | numeric | False | 90.933% |
| ct_src_dport_ltm | retain | numeric | False | 0.000% |
| ct_dst_sport_ltm | retain | numeric | False | 0.000% |
| is_ftp_login | retain | numeric | False | 97.917% |
| ct_ftp_cmd | retain | numeric | False | 97.917% |
| ct_flw_http_mthd | retain | numeric | False | 85.672% |
| is_sm_ips_ports | retain | numeric | False | 98.891% |
| proto | one_hot | categorical | False | n/a |
| service | one_hot | categorical | False | n/a |
| state | one_hot | categorical | False | n/a |
| label | exclude | target/metadata | n/a | n/a |
| attack_cat | target_only | target/metadata | n/a | n/a |

Excluded-column rationale: `label`: Original binary target, never a predictor.

High-cardinality fields (>1,000 estimated distinct values): dur, sbytes, dbytes, rate, sload, dload, sinpkt, dinpkt, sjit, djit, stcpb, dtcpb, tcprtt, synack, ackdat, smean, dmean, response_body_len. Continuous features naturally have many values; this is not by itself an exclusion rule.

Effectively zero-constant at >=99.9% of training rows: none. This diagnostic does not delete rare nonzero information.
