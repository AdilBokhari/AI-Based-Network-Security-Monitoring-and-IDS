from datetime import timedelta
import re
import uuid
from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from ..core.dependencies import current_user, get_db
from ..core.errors import AppError
from ..db.models import now, Detection, Alert
from ..db.monitoring import CaptureWorker, CaptureSession, CaptureFlow
from ..monitoring_schemas import CaptureConfig, LiveStart, WorkerRegistration, Progress, FlowBatch
from ..schemas import Dataset
from ..services.monitoring_service import ACTIVE, own, persist_flows
from src.traffic_capture.adapters import compatibility
from src.traffic_capture.pcap import PcapError

monitoring = APIRouter(prefix='/api/monitoring', tags=['Monitoring'], dependencies=[Depends(current_user)])


def capture_row(db, identifier, user=None):
    row = db.scalar(select(CaptureSession).where(CaptureSession.id == identifier).with_for_update().execution_options(populate_existing=True)) if user else db.get(CaptureSession, identifier)
    if row is None:
        raise AppError(404, 'monitoring_not_found', 'Capture session was not found.')
    return own(row, user) if user else row


def session_view(db, row):
    total = db.scalar(select(func.count()).select_from(CaptureFlow).where(CaptureFlow.session_id == row.id))
    predicted = db.scalar(select(func.count()).select_from(CaptureFlow).where(CaptureFlow.session_id == row.id, CaptureFlow.detection_id.is_not(None)))
    detection_ids = select(CaptureFlow.detection_id).where(CaptureFlow.session_id == row.id, CaptureFlow.detection_id.is_not(None))
    benign = db.scalar(select(func.count()).select_from(Detection).where(Detection.id.in_(detection_ids), Detection.final_decision == 0))
    suspicious = db.scalar(select(func.count()).select_from(Detection).where(Detection.id.in_(detection_ids), Detection.final_decision == 1))
    alerts = [{'id': str(alert.id), 'detection_id': str(alert.detection_id), 'severity': alert.severity, 'acknowledged': alert.acknowledged}
              for alert in db.scalars(select(Alert).where(Alert.detection_id.in_(detection_ids)).order_by(Alert.created_at.desc()).limit(5))]
    return {k: getattr(row, k) for k in ['id', 'kind', 'source', 'dataset', 'status', 'configuration', 'statistics', 'error_code', 'created_at', 'started_at', 'ended_at', 'worker_id']} | {
        'flows_stored': total, 'flows_processed': predicted, 'flows_blocked': total-predicted,
        'benign': benign, 'suspicious': suspicious, 'alerts': alerts,
        'prediction_note': 'Capture-derived features are unclassified until training/extractor parity is verified.'}


def flow_view(row, detail=False):
    features = row.native_features
    return {'id': row.id, 'session_id': row.session_id, 'sequence': row.sequence,
            'processing_status': row.processing_status, 'reason': row.reason, 'detection_id': row.detection_id,
            'source_ip': features['source_ip'], 'destination_ip': features['destination_ip'],
            'source_port': features['source_port'], 'destination_port': features['destination_port'],
            'protocol': features['protocol'], 'packets': features['packets'], 'ip_bytes': features['ip_bytes'],
            'start': features['start'], 'end': features['end'], **({'features': features} if detail else {})}


def no_active(db):
    if db.scalar(select(CaptureSession.id).where(CaptureSession.status.in_(ACTIVE)).limit(1)):
        raise AppError(409, 'capture_already_active', 'Stop the active session before starting another capture or replay.')


@monitoring.get('/compatibility')
def contracts(request: Request):
    return {'items': [compatibility(dataset, entry['feature_schema']) for dataset, entry in request.app.state.models.entries.items() if entry.get('available')]}


@monitoring.get('/interfaces')
def interfaces(db=Depends(get_db)):
    items = []
    for worker in db.scalars(select(CaptureWorker).order_by(CaptureWorker.last_seen.desc(), CaptureWorker.name)):
        online = worker.last_seen > now()-timedelta(seconds=45)
        for interface in worker.interfaces:
            items.append({**interface, 'worker_id': worker.id, 'worker_name': worker.name, 'online': online,
                          'capture_available': online and interface['capture_available']})
    return {'items': items, 'note': 'Only explicitly registered and armed worker interfaces are eligible. Docker interfaces are not Windows host interfaces.'}


@monitoring.post('/workers/register')
def register(body: WorkerRegistration, user=Depends(current_user), db=Depends(get_db)):
    row = db.get(CaptureWorker, body.id)
    if row:
        own(row, user)
    else:
        if db.scalar(select(func.count()).select_from(CaptureWorker)) >= 32:
            raise AppError(409, 'worker_limit', 'The local application supports at most 32 registered workers.')
        row = CaptureWorker(id=body.id, user_id=user.id)
        db.add(row)
    row.name, row.interfaces, row.last_seen = body.name, [i.model_dump() for i in body.interfaces], now()
    db.commit()
    return {'id': row.id}


@monitoring.get('/workers/{worker_id}/poll')
def poll(worker_id: uuid.UUID, user=Depends(current_user), db=Depends(get_db)):
    worker = own(db.get(CaptureWorker, worker_id), user)
    worker.last_seen = now()
    row = db.scalar(select(CaptureSession).where(CaptureSession.worker_id == worker.id, CaptureSession.status.in_(ACTIVE)).limit(1).with_for_update())
    claimed = bool(row and row.status == 'pending')
    if claimed:
        row.status, row.started_at = 'running', now()
    db.commit()
    return {'session': session_view(db, row) if row else None, 'claimed': claimed, 'lease_seconds': 30}


@monitoring.post('/start', status_code=201)
def start(body: LiveStart, user=Depends(current_user), db=Depends(get_db)):
    worker = own(db.get(CaptureWorker, body.worker_id), user)
    interface = next((item for item in worker.interfaces if item['name'] == body.interface), None)
    if not interface or not interface['capture_available'] or worker.last_seen < now()-timedelta(seconds=45):
        raise AppError(409, 'capture_unavailable', 'The interface is unavailable, unarmed or lacks capture permissions. See the worker runbook.')
    no_active(db)
    row = CaptureSession(user_id=user.id, worker_id=worker.id, kind='live', source=body.interface,
                         dataset=body.dataset, configuration=body.configuration.model_dump(), status='pending', statistics={})
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, 'capture_already_active', 'Another session started concurrently.') from None
    return session_view(db, row)


@monitoring.post('/pcap/upload', status_code=201)
def upload(request: Request, dataset: Dataset = Query('cicids2017'), file: UploadFile = File(...), user=Depends(current_user), db=Depends(get_db)):
    manager = request.app.state.monitoring
    manager.cleanup(db)
    if db.scalar(select(func.count()).select_from(CaptureSession).where(CaptureSession.status == 'uploaded')) >= 32:
        raise AppError(409, 'upload_limit', 'Start or discard pending uploads before uploading more captures.')
    if not (file.filename or '').lower().endswith('.pcap'):
        raise AppError(422, 'invalid_pcap', 'Upload a classic .pcap capture; PCAPNG is not supported.')
    content = file.file.read(1_500_001)
    if len(content) > 1_500_000:
        raise AppError(413, 'pcap_too_large', 'PCAP limit is 1,500,000 bytes.')
    identifier = uuid.uuid4()
    try:
        packets = manager.save(identifier, content)
    except (PcapError, OSError):
        raise AppError(422, 'invalid_pcap', 'PCAP is empty, malformed, unsupported or truncated.') from None
    name = re.sub(r'[^a-zA-Z0-9_. -]', '_', (file.filename or 'capture.pcap').replace('\\', '/').split('/')[-1])[:120]
    row = CaptureSession(id=identifier, user_id=user.id, kind='pcap', source=name, dataset=dataset,
                         configuration=CaptureConfig().model_dump(), statistics={'file_packets': packets, 'file_bytes': len(content)}, status='uploaded')
    db.add(row)
    try:
        db.commit()
    except Exception:
        manager.remove(identifier)
        raise
    return session_view(db, row)


@monitoring.post('/pcap/{session_id}/start')
def replay_start(session_id: uuid.UUID, body: CaptureConfig, request: Request, user=Depends(current_user), db=Depends(get_db)):
    row = capture_row(db, session_id, user)
    if row.kind != 'pcap' or row.status != 'uploaded':
        raise AppError(409, 'replay_not_startable', 'Only an uploaded, unstarted PCAP can be replayed.')
    if str(row.id) not in request.app.state.monitoring.paths:
        raise AppError(409, 'upload_expired', 'Upload bytes are no longer available. Upload the file again.')
    no_active(db)
    row.status, row.started_at, row.configuration = 'running', now(), body.model_dump()
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, 'capture_already_active', 'Another session started concurrently.') from None
    token = request.headers['authorization'].split(' ', 1)[1]
    request.app.state.monitoring.start(row.id, token, row.configuration)
    return session_view(db, row)


@monitoring.post('/sessions/{session_id}/stop')
@monitoring.post('/pcap/{session_id}/stop')
def stop(session_id: uuid.UUID, request: Request, user=Depends(current_user), db=Depends(get_db)):
    row = capture_row(db, session_id, user)
    if row.status == 'uploaded':
        request.app.state.monitoring.remove(row.id)
        row.status, row.ended_at = 'stopped', now()
    elif row.status in ACTIVE:
        row.status = 'stopping'
        request.app.state.monitoring.stop(row.id)
    db.commit()
    return session_view(db, row)


@monitoring.post('/stop')
def stop_active(request: Request, user=Depends(current_user), db=Depends(get_db)):
    row = db.scalar(select(CaptureSession).where(CaptureSession.status.in_(ACTIVE)).limit(1))
    if not row:
        raise AppError(409, 'no_active_capture', 'There is no active capture.')
    return stop(row.id, request, user, db)


@monitoring.post('/sessions/{session_id}/progress')
def progress(session_id: uuid.UUID, body: Progress, user=Depends(current_user), db=Depends(get_db)):
    row = capture_row(db, session_id, user)
    if row.status not in ACTIVE:
        raise AppError(409, 'session_not_active', 'Session is no longer accepting progress.')
    stopped = row.status == 'stopping'
    row.statistics = body.statistics
    if body.status != 'running':
        row.status, row.ended_at, row.error_code = body.status, now(), body.error_code
    elif row.status == 'pending':
        row.status, row.started_at = 'running', now()
    db.commit()
    return {'stop_requested': stopped}


@monitoring.post('/sessions/{session_id}/flows')
def flows_submit(session_id: uuid.UUID, body: FlowBatch, request: Request, user=Depends(current_user), db=Depends(get_db)):
    row = capture_row(db, session_id, user)
    return persist_flows(db, request.app.state.models, row, body.records)


@monitoring.get('/status')
def status(request: Request, db=Depends(get_db)):
    request.app.state.monitoring.cleanup(db)
    # A worker that loses its control lease cannot silently resume a capture.
    for row in db.scalars(select(CaptureSession).where(CaptureSession.kind == 'live', CaptureSession.status.in_(ACTIVE)).with_for_update()):
        worker = db.get(CaptureWorker, row.worker_id)
        if worker.last_seen < now()-timedelta(seconds=45):
            row.status, row.ended_at, row.error_code = 'interrupted', now(), 'worker_lease_expired'
    db.commit()
    active = db.scalar(select(CaptureSession).where(CaptureSession.status.in_(ACTIVE)).limit(1))
    return {'active': session_view(db, active) if active else None,
            'total_sessions': db.scalar(select(func.count()).select_from(CaptureSession)),
            'total_flows': db.scalar(select(func.count()).select_from(CaptureFlow)),
            'note': 'Flow extraction is available. Model prediction is blocked until extractor/training feature parity is established.'}


@monitoring.get('/sessions')
def sessions(page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50), db=Depends(get_db)):
    count = db.scalar(select(func.count()).select_from(CaptureSession))
    rows = db.scalars(select(CaptureSession).order_by(CaptureSession.created_at.desc(), CaptureSession.id).offset((page-1)*page_size).limit(page_size))
    return {'items': [session_view(db, row) for row in rows], 'total': count, 'page': page, 'pages': max(1, (count+page_size-1)//page_size)}


@monitoring.get('/sessions/{session_id}')
@monitoring.get('/pcap/{session_id}/status')
def details(session_id: uuid.UUID, db=Depends(get_db)):
    return session_view(db, capture_row(db, session_id))


@monitoring.get('/sessions/{session_id}/flows')
def flows(session_id: uuid.UUID, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db=Depends(get_db)):
    capture_row(db, session_id)
    condition = CaptureFlow.session_id == session_id
    count = db.scalar(select(func.count()).select_from(CaptureFlow).where(condition))
    rows = db.scalars(select(CaptureFlow).where(condition).order_by(CaptureFlow.sequence).offset((page-1)*page_size).limit(page_size))
    return {'items': [flow_view(row) for row in rows], 'total': count, 'page': page, 'pages': max(1, (count+page_size-1)//page_size)}


@monitoring.get('/flows/{flow_id}')
def flow_detail(flow_id: uuid.UUID, db=Depends(get_db)):
    row = db.get(CaptureFlow, flow_id)
    if not row:
        raise AppError(404, 'flow_not_found', 'Extracted flow was not found.')
    return flow_view(row, True)
