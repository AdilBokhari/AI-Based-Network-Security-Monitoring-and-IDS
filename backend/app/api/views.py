from ..db.models import ModelVersion, TrafficRecord


def detection_view(session, row, service, detail=False):
    fields = ['id', 'traffic_id', 'dataset', 'strategy', 'final_decision', 'event_type', 'score', 'boundary',
              'score_semantics', 'rf_probability', 'xgb_probability', 'rf_prediction', 'xgb_prediction',
              'ae_error', 'ae_threshold', 'ae_prediction', 'anomaly_ratio', 'rf_category', 'xgb_category',
              'inference_seconds', 'batch_inference_seconds', 'created_at', 'model_version_id']
    result = {field: getattr(row, field) for field in fields}
    traffic = session.get(TrafficRecord, row.traffic_id)
    versions = session.info.setdefault('model_versions', {})
    if row.model_version_id not in versions:
        versions[row.model_version_id] = session.get(ModelVersion, row.model_version_id)
    version = versions[row.model_version_id]
    result.update(batch_id=traffic.batch_id, metadata=traffic.source_metadata, ground_truth=traffic.ground_truth,
                  explanation_available=service.entries[row.dataset]['explanation_support'] and service.entries[row.dataset].get('version') == row.model_version_id,
                  selected_configuration=version.selected_strategy)
    if detail:
        result.update(features=traffic.features, category_outputs=row.category_outputs,
                      timing_note='inference_seconds is batch prediction time divided by successful rows; excludes model loading, SHAP, database and API overhead.')
    return result


def traffic_view(row, detection, detail=False):
    result = {'id': row.id, 'batch_id': row.batch_id, 'dataset': row.dataset, 'created_at': row.created_at,
              'metadata': row.source_metadata, 'ground_truth': row.ground_truth, 'detection_id': detection.id,
              'final_decision': detection.final_decision, 'rf_category': detection.rf_category, 'strategy': detection.strategy}
    if detail:
        result['features'] = row.features
    return result


def alert_view(alert, detection):
    return {**{key: getattr(alert, key) for key in ['id', 'detection_id', 'severity', 'alert_type', 'description', 'acknowledged', 'acknowledged_at', 'acknowledged_by', 'created_at']},
            'dataset': detection.dataset, 'final_decision': detection.final_decision,
            'severity_note': 'Heuristic signal agreement, not a verified threat level'}


def page_result(items, total, page, page_size):
    return {'items': items, 'total': total, 'page': page, 'page_size': page_size,
            'total_pages': max(1, (total+page_size-1)//page_size)}
