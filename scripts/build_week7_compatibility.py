"""Derive the complete compatibility inventory from preserved Week 2/5 contracts."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from traffic_capture.adapters import compatibility

reports=[]
for dataset in ['cicids2017','cse_cic_ids2018','unsw_nb15']:
    path=ROOT/f'results/hybrid_ids/{dataset}/verification.json'
    verification=json.loads(path.read_text())
    week2=json.loads((ROOT/f'reports/week2/{dataset}/features.json').read_text())
    assert verification['numeric_features']==week2['numeric'] and verification['categorical_features']==week2['categorical']
    report=compatibility(dataset,{'numeric':week2['numeric'],'categorical':week2['categorical']})
    profile=json.loads((ROOT/f'reports/week2/{dataset}/profile.json').read_text())['columns']
    for row in report['features']:
        stats=profile.get(row['name'],{})
        row['whole_derivative_profile_min']=stats.get('min')
        row['whole_derivative_profile_max']=stats.get('max')
    report['verification_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    report['week2_features_sha256']=hashlib.sha256((ROOT/f'reports/week2/{dataset}/features.json').read_bytes()).hexdigest()
    reports.append(report)
folder=ROOT/'results/monitoring';folder.mkdir(exist_ok=True)
(folder/'compatibility.json').write_text(json.dumps({'contracts':reports,'prediction_gate':'closed for all capture-derived inputs'},indent=2)+'\n',encoding='utf-8',newline='\n')
lines=['# Live feature compatibility with the frozen models','',
       '**No capture-derived model configuration is enabled.** This is an unresolved compatibility requirement, not a successful capture-to-prediction demonstration. Header flows are persisted as `blocked_feature_parity`; they do not become benign detections. Existing prepared-flow prediction and supervised SHAP remain available through the unchanged Week 5 model service.','',
       '## Evidence and preprocessing','',
       'This inventory checks all three preserved Week 2 `features.json` records against actual Week 5 `verification.json` contracts. Exact source hashes and per-feature records are in [compatibility.json](../results/monitoring/compatibility.json). Required cleaned inputs are 76 numeric for CICIDS2017, 76 numeric + string `protocol` for CSE-CIC-IDS2018, and 31 numeric + `proto`, `service`, `state` for UNSW-NB15. They are separate contracts, not a unified live schema.','',
       'The saved `FlowTransformer` uses its original numeric order, training-derived means, saved nominal one-hot categories and (where selected) training-fitted scaling. The AE has its separate benign-training preprocessing bundle. Tree/AE expanded dimensions are 76/76, 79/79 and 185/56 respectively. No capture module fits preprocessing or retrains models. Ordinary prepared-flow inference reuses these artifacts through `HybridPipeline.predict`; the capture adapter returns no model feature vector while blocked.','',
       'The API intentionally requires complete finite numeric inputs (absolute value <= 1e15) and saved categorical strings, with no nulls, booleans or numerical strings in JSON. The protected `/api/models/{dataset}/schema` endpoint supplies exact numeric/categorical order and trained vocabularies. A categorical `tcp` observation is not automatically a valid CSE protocol code. Week 2 imputation does not justify inventing absent capture features.','',
       '## Why prediction is blocked','',
       'Native flow lengths are IPv4/IPv6 total IP bytes; payload-byte counts are derived from declared transport lengths without inspecting contents. Durations/IAT use microseconds, first observed packet determines direction, single observations have unavailable IAT/sample deviation/rate where undefined, and the extractor does not reassemble streams. Matching a model column name does not prove matching units, direction, sample/population deviation, duplicate treatment or session boundaries. Exact derivative provenance and some units remain unresolved in [the original Week 2 audit](DATA_PREPROCESSING.md).','',
       'CIC bulk, subflow, active/idle, segment and byte definitions depend on the exact extractor/version/settings and must be compared against paired original PCAP/CSV fixtures before enabling inference. All required predictors remain in the trained models; dropping a column or assigning zero is not legitimate inference. The [official CIC dataset description](https://www.unb.ca/cic/datasets/ids-2017.html) attributes features to CICFlowMeter; it does not establish parity for this local derivative.','',
       'UNSW-NB15 combines Argus/Bro and additional algorithms according to [UNSW](https://research.unsw.edu.au/projects/unsw-nb15-dataset). Application fields such as response-body length, FTP login/commands and HTTP methods, plus history/state/service/loss/jitter definitions, are not reproduced by this header-only implementation. Port-based guessing is not a verified service classifier. These cannot be supplied under the current payload-free contract.','',
       '## Per-feature analysis','',
       'Order below is the saved numeric-then-categorical transformer order. Candidate means a measurable related statistic, **never a verified adapter output**. All rows remain unverified. Ranges are the whole-derivative Week 2 raw profile scan (not training-only limits or legitimate live ranges); missing ranges are explicitly unavailable.','']
for report in reports:
    lines += ['### '+report['dataset'],'',f"Required: {report['required_count']}; candidate-related fields: {sum(row['candidate'] is not None for row in report['features'])}; enabled model inputs: **0**.",'',
              '| Order | Required feature | Type | Observed derivative min / max | Related native statistic / limitation |','| --- | --- | --- | --- | --- |']
    for index,row in enumerate(report['features'],1):
        bounds='unavailable' if row['whole_derivative_profile_min'] is None else f"{row['whole_derivative_profile_min']} / {row['whole_derivative_profile_max']}"
        lines.append(f"| {index} | `{row['name']}` | {row['type']} | {bounds} | {row['candidate'] or 'No validated header-only reconstruction'}; parity unverified |")
    lines.append('')
lines += ['## Acceptance gate and Week 8 work','',
          'Adapters are dataset-specific and fail closed even if submitted native JSON contains every familiar training feature name. No operator/UI override can turn a compatibility failure into a prediction. Before enabling a model, pin a trusted extractor, resolve dataset/version/unit provenance, compare every required feature on independently paired PCAP/CSV cases including edge cases, verify ordering/categories/scaling and expected missingness, then add independent parity tests and a reviewed gate. No new training or substitute model was introduced. The requested live capture → actual IDS prediction → alert/SHAP chain remains incomplete for these models.','']
(ROOT/'docs/LIVE_FEATURE_COMPATIBILITY.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')
print('Verified and documented',sum(row['required_count'] for row in reports),'dataset-specific input fields; all live inference gates remain closed')
