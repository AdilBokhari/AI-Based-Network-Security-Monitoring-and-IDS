from pydantic import ValidationError
from sqlalchemy.dialects.postgresql import insert
from ..core.errors import AppError
from ..db.models import Alert, Detection, ModelVersion, SubmissionBatch, TrafficRecord
from ..schemas import FlowRecord


def register_version(session, entry):
    values = {key: entry[key] for key in ['dataset', 'protocol', 'selected_strategy', 'components', 'feature_schema']}
    session.execute(insert(ModelVersion).values(id=entry['version'], threshold=entry['ae_threshold'], active=True, **values)
                    .on_conflict_do_nothing(index_elements=['id']))


def alert_rule(prediction):
    if prediction['final_decision'] == 0:
        return None
    flags = sum(prediction[k] for k in ['rf_prediction', 'xgb_prediction', 'ae_prediction'])
    return {'severity': 'high' if flags >= 2 else 'medium', 'alert_type': prediction['event_type'],
            'description': f"Selected rule flagged this flow; {flags} of 3 component signals are positive. Severity is a heuristic, not a verified threat level."}


def ingest(session, service, user, dataset, records, source, limit):
    if len(records) > limit:
        raise AppError(413, 'batch_too_large', f'At most {limit} records can be submitted in one request.')
    entry = service.entries[dataset]
    if not entry['available']:
        raise AppError(503, 'model_unavailable', 'The requested dataset pipeline is unavailable.')
    valid, errors = [], []
    for index, raw in enumerate(records, 1):
        try:
            row = FlowRecord.model_validate(raw)
            service.validate_features(dataset, row.features)
            valid.append((index, row))
        except ValidationError as error:
            errors.append({'row': index, 'code': 'invalid_record', 'message': 'Record shape or metadata is invalid.',
                           'details': [{'field': '.'.join(str(x) for x in e['loc']), 'message': e['msg']} for e in error.errors()]})
        except AppError as error:
            errors.append({'row': index, 'code': error.code, 'message': error.message, 'details': error.details})
    predictions = service.predict(dataset, [row for _, row in valid]) if valid else []
    register_version(session, entry)
    batch = SubmissionBatch(user_id=user.id, dataset=dataset, source=source, received=len(records), accepted=len(valid), rejected=len(errors), errors=errors)
    session.add(batch)
    session.flush()
    stored = []
    for (number, row), prediction in zip(valid, predictions, strict=True):
        traffic = TrafficRecord(batch_id=batch.id, user_id=user.id, dataset=dataset, row_number=number,
                                features=row.features, source_metadata=row.metadata.model_dump(mode='json', exclude_none=True), ground_truth=row.ground_truth)
        session.add(traffic)
        session.flush()
        detection = Detection(traffic_id=traffic.id, model_version_id=entry['version'], dataset=dataset, **prediction)
        session.add(detection)
        session.flush()
        alert = alert_rule(prediction)
        if alert:
            session.add(Alert(detection_id=detection.id, **alert))
        stored.append(detection)
    # Related successful rows, results, alerts and batch accounting commit atomically.
    session.commit()
    return batch, stored
