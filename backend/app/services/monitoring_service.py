"""Replay orchestration. Extractors submit through authenticated HTTP, never write DBs."""
from datetime import timedelta
import hashlib
import json
from pathlib import Path
import tempfile
from threading import Event, Thread
import uuid
import httpx
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from ..core.errors import AppError
from ..db.models import now
from ..db.monitoring import CaptureSession, CaptureFlow
from ..monitoring_schemas import NativeFlow
from src.traffic_capture.adapters import adapt
from src.traffic_capture.pcap import PcapReader, replay
from src.traffic_capture.processing import Extractor

ACTIVE = ('pending', 'running', 'stopping')


def own(row, user):
    if row is None:
        raise AppError(404, 'monitoring_not_found', 'Monitoring record was not found.')
    if row.user_id != user.id:
        raise AppError(403, 'monitoring_owner_required', 'Only the owning operator can control this monitoring resource.')
    return row


def persist_flows(db, models, capture, records):
    if capture.status not in ACTIVE:
        raise AppError(409, 'session_not_active', 'The capture session is no longer accepting flows.')
    entry = models.entries[capture.dataset]
    if not entry.get('available'):
        raise AppError(503, 'model_contract_unavailable', 'The saved model schema is unavailable.')
    stored, errors = [], []
    for index, raw in enumerate(records, 1):
        try:
            record = NativeFlow.model_validate(raw)
        except ValidationError:
            errors.append({'row': index, 'code': 'invalid_native_flow', 'message': 'Header flow fields, values or counters are invalid.'})
            continue
        native = record.model_dump(mode='json')
        digest = hashlib.sha256(json.dumps(native, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
        outcome = adapt(capture.dataset, native, entry['feature_schema'])
        values = {'id': uuid.uuid4(), 'session_id': capture.id, 'sequence': record.sequence,
                  'native_features': native, 'content_sha256': digest, 'processing_status': outcome['code'],
                  'reason': outcome['reason'], 'created_at': now()}
        db.execute(insert(CaptureFlow).values(**values).on_conflict_do_nothing(index_elements=['session_id', 'sequence']))
        row = db.scalar(select(CaptureFlow).where(CaptureFlow.session_id == capture.id, CaptureFlow.sequence == record.sequence))
        if row.content_sha256 != digest:
            raise AppError(409, 'duplicate_flow_conflict', 'The sequence was already stored with different content.')
        stored.append({'id': str(row.id), 'sequence': row.sequence, 'processing_status': row.processing_status,
                       'detection_id': None, 'reason': row.reason})
    db.commit()
    return {'received': len(records), 'stored': len(stored), 'rejected': len(errors), 'errors': errors, 'predicted': 0, 'items': stored}


class TransientSubmission(Exception):
    transient = True


class ReplayManager:
    def __init__(self, app):
        self.app = app
        self.directory = tempfile.TemporaryDirectory(prefix='ids-pcap-')
        self.paths, self.jobs = {}, {}

    def recover(self):
        with self.app.state.session_factory() as db:
            for row in db.scalars(select(CaptureSession).where(CaptureSession.status.in_((*ACTIVE, 'uploaded')))):
                row.status, row.ended_at, row.error_code = 'interrupted', now(), 'backend_restarted'
            db.commit()

    def cleanup(self, db):
        for row in db.scalars(select(CaptureSession).where(CaptureSession.status == 'uploaded', CaptureSession.created_at < now()-timedelta(hours=24))):
            self.remove(row.id)
            row.status, row.error_code, row.ended_at = 'interrupted', 'upload_expired', now()
        db.commit()

    def remove(self, identifier):
        path = self.paths.pop(str(identifier), None)
        if path:
            path.unlink(missing_ok=True)

    def save(self, identifier, content):
        path = Path(self.directory.name)/(str(identifier)+'.pcap')
        path.write_bytes(content)
        path.chmod(0o600)
        try:
            count = PcapReader(path).validate()
        except Exception:
            path.unlink(missing_ok=True)
            raise
        self.paths[str(identifier)] = path
        return count

    def start(self, identifier, token, configuration):
        path = self.paths.get(str(identifier))
        if path is None or not path.exists():
            raise AppError(409, 'upload_expired', 'Upload bytes expired or the backend restarted. Upload the PCAP again.')
        stop = Event()
        thread = Thread(target=self._run, args=(str(identifier), path, token, configuration, stop), daemon=True)
        self.jobs[str(identifier)] = (stop, thread)
        thread.start()

    def _run(self, identifier, path, token, config, stop):
        from src.traffic_capture.client import ApiClient
        client = ApiClient(self.app.state.settings.monitor_api_base, token=token)
        extractor = Extractor(lambda rows: client.send_flows(identifier, rows), config)
        done = Event()
        control_lost = Event()
        def progress():
            failures = 0
            while not done.wait(1):
                try:
                    response = client.progress(identifier, extractor.stats())
                    failures = 0
                    if response.get('stop_requested'):
                        stop.set()
                except Exception:
                    failures += 1
                    if failures >= 3:
                        control_lost.set()
                        stop.set()
                        return
        reporter = Thread(target=progress, daemon=True)
        reporter.start()
        status, code = 'completed', None
        try:
            for timestamp, data, link, fraction in replay(PcapReader(path), stop, config['speed']):
                extractor.accept(timestamp, data, link, fraction)
            status = 'stopped' if stop.is_set() else 'completed'
            if control_lost.is_set():
                status, code = 'failed', 'control_api_unavailable'
        except Exception:
            status, code = 'failed', 'capture_failed'
        finally:
            try:
                extractor.finish()
            except TimeoutError:
                status, code = 'failed', 'submission_shutdown_timeout'
            done.set()
            reporter.join(timeout=8)
            # Final bookkeeping survives an expired browser token using the internal job owner;
            # no extraction code or worker ever receives a database connection.
            with self.app.state.session_factory() as db:
                row = db.scalar(select(CaptureSession).where(CaptureSession.id == uuid.UUID(identifier)).with_for_update())
                if row and row.status in ACTIVE:
                    if status == 'completed' and stop.is_set():
                        status = 'stopped'
                    row.status, row.ended_at, row.error_code = status, now(), code
                    row.statistics = {k: v for k, v in extractor.stats().items() if k != 'error_codes'}
                    db.commit()
            self.remove(identifier)
            client.close()
            self.jobs.pop(identifier, None)

    def stop(self, identifier):
        job = self.jobs.get(str(identifier))
        if job:
            job[0].set()

    def close(self):
        for stop, _ in list(self.jobs.values()):
            stop.set()
        for _, thread in list(self.jobs.values()):
            thread.join(timeout=12)
        self.directory.cleanup()
