import csv
from datetime import datetime, timezone
import io
import logging
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from sqlalchemy import String, case, cast, func, or_, select, text
from sqlalchemy.dialects.postgresql import insert

from ..core.dependencies import current_user, get_db
from ..core.errors import AppError
from ..core.security import DUMMY_HASH, issue_token, verify_password
from ..db.models import Alert, AuthSession, Detection, Explanation, ModelVersion, SubmissionBatch, TrafficRecord, User
from ..schemas import AcknowledgeRequest, BatchRequest, Dataset, LoginRequest, PredictionRequest
from ..services.ingestion import ingest
from .views import alert_view, detection_view, page_result, traffic_view
from .documentation import BatchOutput, DetectionOutput, ERROR_RESPONSES

log = logging.getLogger('ids.api')
auth = APIRouter(prefix='/api/auth', tags=['Authentication'], responses=ERROR_RESPONSES)
api = APIRouter(prefix='/api', dependencies=[Depends(current_user)], tags=['Security workspace'], responses=ERROR_RESPONSES)


@auth.post('/login')
def login(body: LoginRequest, request: Request, session=Depends(get_db)):
    limiter = request.app.state.login_limiter
    limiter.check(body.username)
    user = session.scalar(select(User).where(User.username == body.username))
    valid = verify_password(body.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not valid or not user.active:
        limiter.failed(body.username)
        raise AppError(401, 'invalid_credentials', 'The username or password is incorrect.')
    limiter.succeeded(body.username)
    token, digest, expiry = issue_token(user.id, request.app.state.settings)
    session.add(AuthSession(user_id=user.id, token_digest=digest, expires_at=expiry))
    user.last_login_at = datetime.now(timezone.utc)
    session.commit()
    return {'access_token': token, 'token_type': 'bearer', 'expires_at': expiry,
            'user': {'id': user.id, 'username': user.username}}


@auth.get('/me')
def me(user=Depends(current_user)):
    return {'id': user.id, 'username': user.username, 'active': user.active}


@auth.post('/logout')
def logout(request: Request, user=Depends(current_user), session=Depends(get_db)):
    request.state.auth_session.revoked = True
    session.commit()
    return {'message': 'Session revoked. Sign in again to continue.'}


@api.get('/models')
def models(request: Request):
    return {'items': request.app.state.models.info(), 'cache_capacity': 1,
            'limits': {'max_batch_records': request.app.state.settings.max_batch_records,
                       'max_request_bytes': request.app.state.settings.max_request_bytes},
            'score_note': 'Model/fusion scores are uncalibrated. AE signals do not assign attack categories.'}


@api.get('/models/status')
def model_status(request: Request):
    service = request.app.state.models
    return {'ready': service.ready, 'cache_capacity': 1, 'items': [{k: row.get(k) for k in
            ['dataset', 'status', 'available', 'version', 'selected_strategy', 'explanation_support']} for row in service.info()]}


@api.get('/models/{dataset}/schema')
def feature_schema(dataset: Dataset, request: Request):
    entry = request.app.state.models.entries[dataset]
    if not entry['available']:
        raise AppError(503, 'model_unavailable', 'The requested model schema is unavailable.')
    return {'dataset': dataset, **entry['feature_schema']}


@api.post('/predictions', status_code=201, summary='Validate, predict and persist one cleaned flow', responses={201: {'model': DetectionOutput, 'description': 'Persisted detection with independent component/category signals.'}})
def predict(body: PredictionRequest, request: Request, user=Depends(current_user), session=Depends(get_db)):
    service = request.app.state.models
    if not service.entries[body.dataset]['available']:
        raise AppError(503, 'model_unavailable', 'The requested dataset pipeline is unavailable.')
    service.validate_features(body.dataset, body.features)
    batch, stored = ingest(session, service, user, body.dataset, [body.model_dump(exclude={'dataset'})], 'single', 1)
    return detection_view(session, stored[0], service, True)


@api.post('/predictions/batch', summary='Process a bounded JSON batch with per-row validation errors', responses={200: {'model': BatchOutput}})
def predict_batch(body: BatchRequest, request: Request, user=Depends(current_user), session=Depends(get_db)):
    batch, stored = ingest(session, request.app.state.models, user, body.dataset, body.records, 'json', request.app.state.settings.max_batch_records)
    return {'batch_id': batch.id, 'received': batch.received, 'accepted': batch.accepted, 'rejected': batch.rejected,
            'errors': batch.errors, 'detections': [detection_view(session, row, request.app.state.models) for row in stored]}


@api.post('/predictions/upload', summary='Upload UTF-8 CSV with exact dataset feature headers', responses={200: {'model': BatchOutput}})
def predict_csv(request: Request, dataset: Dataset = Query(...), file: UploadFile = File(...),
                user=Depends(current_user), session=Depends(get_db)):
    limit = request.app.state.settings.max_request_bytes
    content = file.file.read(limit+1)
    if len(content) > limit:
        raise AppError(413, 'upload_too_large', 'The CSV upload exceeds the configured byte limit.')
    entry = request.app.state.models.entries[dataset]
    if not entry['available']:
        raise AppError(503, 'model_unavailable', 'The requested dataset pipeline is unavailable.')
    schema = entry['feature_schema']
    features = set(schema['numeric']+schema['categorical'])
    optional = {'source_ip', 'destination_ip', 'metadata_protocol', 'sensor', 'ground_truth'}
    try:
        reader = csv.DictReader(io.StringIO(content.decode('utf-8-sig')), strict=True)
        headers = reader.fieldnames
        if not headers or len(headers) != len(set(headers)) or not features.issubset(headers) or set(headers)-features-optional:
            raise AppError(422, 'invalid_csv_headers', 'CSV needs every feature header exactly once, with only documented optional metadata columns.')
        rows = []
        for row in reader:
            if len(rows) >= request.app.state.settings.max_batch_records:
                raise AppError(413, 'batch_too_large', 'The CSV contains too many records.')
            if None in row or any(value is None for value in row.values()):
                rows.append({'invalid_csv_row': True})
                continue
            values = {name: row[name] for name in features}
            for name in schema['numeric']:
                try:
                    values[name] = float(values[name])
                except ValueError:
                    pass  # The row-level schema validator reports the field without echoing its value.
            meta = {name: row[name] for name in ['source_ip', 'destination_ip', 'sensor'] if row.get(name)}
            if row.get('metadata_protocol'):
                meta['protocol'] = row['metadata_protocol']
            record = {'features': values, 'metadata': meta}
            if row.get('ground_truth'):
                record['ground_truth'] = int(row['ground_truth']) if row['ground_truth'] in ('0', '1') else row['ground_truth']
            rows.append(record)
    except (UnicodeDecodeError, csv.Error):
        raise AppError(422, 'invalid_csv', 'Upload a valid UTF-8 CSV file with consistent quoting.') from None
    if not rows:
        raise AppError(422, 'empty_csv', 'The CSV has no data rows.')
    batch, stored = ingest(session, request.app.state.models, user, dataset, rows, 'csv', request.app.state.settings.max_batch_records)
    return {'batch_id': batch.id, 'received': batch.received, 'accepted': batch.accepted, 'rejected': batch.rejected,
            'errors': batch.errors, 'detections': [detection_view(session, row, request.app.state.models) for row in stored]}


@api.get('/batches/{batch_id}')
def batch_info(batch_id: uuid.UUID, session=Depends(get_db)):
    row = session.get(SubmissionBatch, batch_id)
    if row is None:
        raise AppError(404, 'batch_not_found', 'Batch not found.')
    return {key: getattr(row, key) for key in ['id', 'dataset', 'source', 'received', 'accepted', 'rejected', 'errors', 'created_at']}


def filters(dataset: Dataset | None = None, decision: int | None = Query(default=None, ge=0, le=1),
            category: str | None = Query(default=None, max_length=128), strategy: str | None = Query(default=None, max_length=48),
            start: datetime | None = None, end: datetime | None = None, q: str | None = Query(default=None, max_length=128)):
    if any(value is not None and value.tzinfo is None for value in [start, end]):
        raise AppError(422, 'invalid_date_range', 'Date filters must include a timezone.')
    if start and end and start > end:
        raise AppError(422, 'invalid_date_range', 'Start must not be later than end.')
    clauses = []
    for value, column in [(dataset, Detection.dataset), (decision, Detection.final_decision), (category, Detection.rf_category), (strategy, Detection.strategy)]:
        if value is not None:
            clauses.append(column == value)
    if start:
        clauses.append(Detection.created_at >= start)
    if end:
        clauses.append(Detection.created_at <= end)
    if q:
        clauses.append(or_(cast(TrafficRecord.id, String).contains(q, autoescape=True),
                           cast(Detection.id, String).contains(q, autoescape=True),
                           TrafficRecord.source_metadata['source_ip'].as_string().contains(q, autoescape=True),
                           TrafficRecord.source_metadata['destination_ip'].as_string().contains(q, autoescape=True),
                           Detection.rf_category.ilike('%'+q.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')+'%', escape='\\')))
    return clauses


def rows_query(clauses):
    return select(Detection, TrafficRecord).join(TrafficRecord, Detection.traffic_id == TrafficRecord.id).where(*clauses)


@api.get('/traffic')
@api.get('/detections')
def records(request: Request, clauses=Depends(filters), session=Depends(get_db), page: int = Query(default=1, ge=1, le=1_000_000),
            page_size: int = Query(default=20, ge=1, le=100), sort: Literal['newest', 'oldest'] = 'newest'):
    query = rows_query(clauses)
    total = session.scalar(select(func.count()).select_from(query.subquery()))
    order = Detection.created_at.desc() if sort == 'newest' else Detection.created_at.asc()
    rows = session.execute(query.order_by(order, Detection.id).offset((page-1)*page_size).limit(page_size)).all()
    items = [traffic_view(traffic, detection) if request.url.path.endswith('/traffic') else detection_view(session, detection, request.app.state.models)
             for detection, traffic in rows]
    return page_result(items, total, page, page_size)


@api.get('/traffic/{record_id}')
def traffic_record(record_id: uuid.UUID, session=Depends(get_db)):
    row = session.execute(select(TrafficRecord, Detection).join(Detection, Detection.traffic_id == TrafficRecord.id).where(TrafficRecord.id == record_id)).first()
    if row is None:
        raise AppError(404, 'traffic_not_found', 'Traffic record not found.')
    return traffic_view(*row, detail=True)


@api.get('/detections/{detection_id}')
def detection_detail(detection_id: uuid.UUID, request: Request, session=Depends(get_db)):
    row = session.get(Detection, detection_id)
    if row is None:
        raise AppError(404, 'detection_not_found', 'Detection not found.')
    return detection_view(session, row, request.app.state.models, True)


@api.get('/detections/{detection_id}/explanation')
def explanation(detection_id: uuid.UUID, request: Request, family: Literal['random_forest', 'xgboost'] = 'random_forest', session=Depends(get_db)):
    detection = session.get(Detection, detection_id)
    if detection is None:
        raise AppError(404, 'detection_not_found', 'Detection not found.')
    existing = session.scalar(select(Explanation).where(Explanation.detection_id == detection_id, Explanation.family == family))
    if existing:
        return {**existing.payload, 'cached': True}
    service = request.app.state.models
    if service.entries[detection.dataset].get('version') != detection.model_version_id:
        raise AppError(409, 'explanation_unavailable', 'This record uses a historical model version that is not currently loaded.')
    traffic = session.get(TrafficRecord, detection.traffic_id)
    payload = service.explain(detection.dataset, traffic.features, family)
    session.execute(insert(Explanation).values(detection_id=detection_id, family=family, payload=payload)
                    .on_conflict_do_nothing(constraint='unique_detection_explanation'))
    session.commit()
    return {**payload, 'cached': False}


@api.get('/alerts')
def alerts(clauses=Depends(filters), session=Depends(get_db), acknowledged: bool | None = None,
           severity: Literal['medium', 'high'] | None = None,
           page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100)):
    query = select(Alert, Detection).join(Detection).join(TrafficRecord).where(*clauses)
    if acknowledged is not None:
        query = query.where(Alert.acknowledged == acknowledged)
    if severity:
        query = query.where(Alert.severity == severity)
    total = session.scalar(select(func.count()).select_from(query.subquery()))
    rows = session.execute(query.order_by(Alert.created_at.desc(), Alert.id).offset((page-1)*page_size).limit(page_size)).all()
    return page_result([alert_view(*row) for row in rows], total, page, page_size)


def find_alert(session, alert_id):
    row = session.execute(select(Alert, Detection).join(Detection).where(Alert.id == alert_id)).first()
    if row is None:
        raise AppError(404, 'alert_not_found', 'Alert not found.')
    return row


@api.get('/alerts/{alert_id}')
def alert_detail(alert_id: uuid.UUID, session=Depends(get_db)):
    return alert_view(*find_alert(session, alert_id))


@api.patch('/alerts/{alert_id}')
def acknowledge(alert_id: uuid.UUID, body: AcknowledgeRequest, user=Depends(current_user), session=Depends(get_db)):
    alert, detection = find_alert(session, alert_id)
    if alert.acknowledged != body.acknowledged:
        alert.acknowledged = body.acknowledged
        alert.acknowledged_at = datetime.now(timezone.utc) if body.acknowledged else None
        alert.acknowledged_by = user.id if body.acknowledged else None
        session.commit()
    return alert_view(alert, detection)


@api.get('/dashboard/summary')
def summary(clauses=Depends(filters), session=Depends(get_db)):
    query = select(func.count(Detection.id), func.coalesce(func.sum(Detection.final_decision), 0),
                   func.count(TrafficRecord.ground_truth),
                   func.sum(case((TrafficRecord.ground_truth == 0, 1), else_=0)),
                   func.sum(case(((TrafficRecord.ground_truth == 0) & (Detection.final_decision == 1), 1), else_=0)),
                   func.sum(case((TrafficRecord.ground_truth == 1, 1), else_=0)),
                   func.sum(case(((TrafficRecord.ground_truth == 1) & (Detection.final_decision == 1), 1), else_=0)))
    total, suspicious, labeled, benign_truth, fp, attack_truth, tp = session.execute(query.join(TrafficRecord).where(*clauses)).one()
    active = session.scalar(select(func.count(Alert.id)).join(Detection).join(TrafficRecord).where(*clauses, Alert.acknowledged.is_(False)))
    datasets = session.execute(select(Detection.dataset, func.count(), func.sum(Detection.final_decision)).join(TrafficRecord).where(*clauses).group_by(Detection.dataset)).all()
    strategies = session.execute(select(Detection.dataset, Detection.strategy, func.count()).join(TrafficRecord).where(*clauses).group_by(Detection.dataset, Detection.strategy)).all()
    return {'total': total, 'benign': total-suspicious, 'suspicious': suspicious,
            'suspicious_share': suspicious/total if total else None, 'active_alerts': active, 'labeled_records': labeled,
            'false_positive_count': int(fp or 0) if benign_truth else None,
            'false_positive_rate': fp/benign_truth if benign_truth else None,
            'reference_recall': tp/attack_truth if attack_truth else None,
            'reference_note': 'Reference metrics use optional submitted ground-truth labels, not independent verification. Unlabeled predictions are excluded.',
            'datasets': [{'dataset': ds, 'total': n, 'suspicious': positive} for ds, n, positive in datasets],
            'strategies': [{'dataset': ds, 'strategy': strategy, 'count': n} for ds, strategy, n in strategies]}


@api.get('/dashboard/trends')
def trends(clauses=Depends(filters), session=Depends(get_db), bucket: Literal['hour', 'day'] = 'day'):
    period = func.date_trunc(bucket, Detection.created_at)
    rows = session.execute(select(period.label('period'), func.count(Detection.id).label('total'),
                                  func.sum(Detection.final_decision).label('suspicious'),
                                  func.sum(case((Alert.id.is_not(None), 1), else_=0)).label('alerts'))
                           .join(TrafficRecord).outerjoin(Alert, Alert.detection_id == Detection.id)
                           .where(*clauses).group_by(period).order_by(period.desc()).limit(366)).mappings().all()
    return {'items': [dict(row) for row in reversed(rows)], 'bucket': bucket, 'limit': 366,
            'note': 'Latest 366 time buckets; apply date filters to focus long histories.'}


@api.get('/dashboard/attack-distribution')
def distribution(clauses=Depends(filters), session=Depends(get_db)):
    rows = session.execute(select(Detection.dataset, Detection.rf_category, func.count()).join(TrafficRecord)
                           .where(*clauses, Detection.final_decision == 1)
                           .group_by(Detection.dataset, Detection.rf_category).order_by(func.count().desc())).all()
    return {'items': [{'dataset': ds, 'category': category, 'count': n} for ds, category, n in rows],
            'meaning': 'Separate RF-predicted categories among final suspicious decisions. These are not verified attack types; an RF benign category can disagree with fusion.'}
