"""Explicitly launched host/isolated-container agent; capture is armed but never automatic."""
import argparse
import getpass
import os
import signal
from threading import Event, Thread
import time
import uuid
from .capture import capture, interfaces
from .client import ApiClient
from .processing import Extractor


def run(args):
    username = os.environ.get('IDS_CAPTURE_USERNAME') or input('Analyst username: ')
    password = os.environ.get('IDS_CAPTURE_PASSWORD') or getpass.getpass('Analyst password: ')
    client = ApiClient(args.api, username, password)
    identifier = args.worker_id or str(uuid.uuid4())
    stop = Event()
    for name in ['SIGINT', 'SIGTERM']:
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), lambda *_: stop.set())
    allowed = args.interface if args.allow_live else []
    client.request('POST', '/api/monitoring/workers/register', json={'id': identifier, 'name': args.name, 'interfaces': interfaces(allowed)})
    print('Worker registered. Capture requires explicit authenticated Start and an armed interface.', flush=True)
    job = None
    job_stop = Event()
    job_state = {}

    def execute(session):
        config = session['configuration']
        extractor = Extractor(lambda rows: client.send_flows(session['id'], rows), config)
        job_state['extractor'] = extractor
        status, code = 'completed', None
        try:
            capture(session['source'], job_stop, config['duration'], extractor.accept, allowed, extractor.expire_live)
            status = 'stopped' if job_stop.is_set() else 'completed'
        except PermissionError:
            status, code = 'failed', 'capture_permission_denied'
        except (ValueError, OSError):
            status, code = 'failed', 'interface_unavailable'
        except Exception:
            status, code = 'failed', 'capture_failed'
        finally:
            try:
                extractor.finish()
            except TimeoutError:
                status, code = 'failed', 'submission_shutdown_timeout'
            try:
                client.progress(session['id'], extractor.stats(), status, code)
            except Exception:
                print('Final monitoring update unavailable; bounded queued records are not durably spooled.', flush=True)

    last_control = time.monotonic()
    try:
        while not stop.is_set():
            try:
                response = client.request('GET', f'/api/monitoring/workers/{identifier}/poll')
                last_control = time.monotonic()
                session = response['session']
                if session and response['claimed']:
                    if job and job.is_alive():
                        raise RuntimeError('Duplicate capture assignment refused')
                    job_stop = Event()
                    job_state.clear()
                    job = Thread(target=execute, args=(session,), daemon=True)
                    job.start()
                elif session and (not job or not job.is_alive()):
                    # A restarted worker must never resume an old running capture automatically.
                    client.progress(session['id'], {}, 'failed', 'worker_interrupted')
                if job and job.is_alive() and (not session or session['status'] == 'stopping'):
                    job_stop.set()
                if session and job and job.is_alive() and 'extractor' in job_state:
                    client.progress(session['id'], job_state['extractor'].stats())
            except Exception:
                if time.monotonic()-last_control >= 30:
                    job_stop.set()
                    print('Control lease lost; capture stopped. Restore the worker before starting a new session.', flush=True)
                    break
            stop.wait(1)
    finally:
        job_stop.set()
        if job:
            job.join(timeout=120)
        client.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--api', default='http://127.0.0.1:8126')
    parser.add_argument('--name', default='native-worker')
    parser.add_argument('--worker-id', type=str)
    parser.add_argument('--allow-live', action='store_true', help='Arm only the interfaces explicitly listed below')
    parser.add_argument('--interface', action='append', default=[])
    parser.add_argument('--list', action='store_true', help='Enumerate interfaces without registering or capturing')
    args = parser.parse_args()
    if args.list:
        import json
        print(json.dumps(interfaces(args.interface if args.allow_live else []), indent=2))
        return
    run(args)


if __name__ == '__main__':
    main()
