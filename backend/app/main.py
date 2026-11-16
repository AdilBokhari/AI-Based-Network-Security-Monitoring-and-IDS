from contextlib import asynccontextmanager
import logging
from time import perf_counter
import uuid
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException
from .api.routes import api, auth
from .api.monitoring import monitoring
from .services.monitoring_service import ReplayManager
from .core.config import get_settings
from .core.errors import AppError
from .core.security import LoginLimiter
from .db.session import make_database
from .ml.hybrid_service import HybridService

log = logging.getLogger('ids.api')


class BodyLimit:
    def __init__(self, app, limit):
        self.app, self.limit = app, limit

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        chunks, size = [], 0
        while True:
            message = await receive()
            if message['type'] == 'http.disconnect':
                return
            size += len(message.get('body', b''))
            if size > self.limit:
                response = JSONResponse({'error': {'code': 'request_too_large', 'message': 'Request exceeds the configured byte limit.'}}, status_code=413)
                return await response(scope, receive, send)
            chunks.append(message.get('body', b''))
            if not message.get('more_body', False):
                break
        delivered = False
        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {'type': 'http.request', 'body': b''.join(chunks), 'more_body': False}
            return await receive()
        await self.app(scope, replay, send)


def create_app(settings=None):
    settings = settings or get_settings()
    engine, factory = make_database(settings)

    @asynccontextmanager
    async def lifespan(app):
        app.state.models = HybridService(settings)
        app.state.monitoring = ReplayManager(app)
        app.state.monitoring.recover()
        yield
        app.state.monitoring.close()
        app.state.models.pipeline = None
        engine.dispose()

    app = FastAPI(title='Aegis Network IDS API', version='1.1.0', lifespan=lifespan,
                  description='Authenticated flow analysis and explicit header-only capture/replay. Frozen model contracts remain at /api/models/{dataset}/schema. Capture-derived inference fails closed until extractor/training parity is verified. No automatic blocking or calibrated threat probability.')
    app.state.settings, app.state.engine, app.state.session_factory = settings, engine, factory
    app.state.login_limiter = LoginLimiter()
    origins = [s.strip() for s in settings.cors_origins.split(',') if s.strip()]
    if '*' in origins:
        raise ValueError('Specify explicit development CORS origins')
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False,
                       allow_methods=['GET', 'POST', 'PATCH', 'OPTIONS'], allow_headers=['Authorization', 'Content-Type'])
    app.add_middleware(BodyLimit, limit=settings.max_request_bytes)

    @app.middleware('http')
    async def audit_request(request: Request, call_next):
        tick = perf_counter()
        identifier = str(uuid.uuid4())
        response = await call_next(request)
        response.headers['X-Request-ID'] = identifier
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Server-Timing'] = f'api;dur={(perf_counter()-tick)*1000:.3f}'
        # No bodies, submitted flow values, credentials or authorization headers in logs.
        log.info('request id=%s method=%s status=%s ms=%.2f', identifier, request.method, response.status_code, (perf_counter()-tick)*1000)
        return response

    @app.exception_handler(AppError)
    async def app_error(request, error):
        headers = {'WWW-Authenticate': 'Bearer'} if error.status == 401 else None
        return JSONResponse({'error': {'code': error.code, 'message': error.message, 'details': error.details}}, status_code=error.status, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, error):
        return JSONResponse({'error': {'code': 'invalid_request', 'message': 'Request validation failed.',
                            'details': [{'field': '.'.join(str(x) for x in e['loc']), 'message': e['msg']} for e in error.errors()]}}, status_code=422)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, error):
        log.warning('database_operation_failed reason=%s', type(error).__name__)
        return JSONResponse({'error': {'code': 'database_unavailable', 'message': 'Database operation failed. No partial result was committed.'}}, status_code=503)

    @app.exception_handler(HTTPException)
    async def http_error(request, error):
        return JSONResponse({'error': {'code': 'http_error', 'message': 'Route or HTTP operation is unavailable.'}}, status_code=error.status_code)

    @app.exception_handler(Exception)
    async def internal_error(request, error):
        log.warning('request_failed reason=%s', type(error).__name__)
        return JSONResponse({'error': {'code': 'internal_error', 'message': 'The request could not be completed. Contact the operator with the request ID.'}}, status_code=500)

    @app.get('/api/health', tags=['Health'])
    def health():
        connected = migrated = False
        try:
            with engine.connect() as connection:
                connected = connection.scalar(text('SELECT 1')) == 1
                migrated = bool(connection.scalar(text('SELECT version_num FROM alembic_version')))
        except SQLAlchemyError:
            pass
        ready = app.state.models.ready
        return JSONResponse({'application': 'up', 'database': {'connected': connected, 'migrated': migrated},
                             'models': {'ready': ready, 'loaded_pipelines': int(app.state.models.loaded_dataset is not None)}},
                            status_code=200 if connected and migrated and ready else 503)

    app.include_router(auth)
    app.include_router(api)
    app.include_router(monitoring)
    return app


app = create_app()
