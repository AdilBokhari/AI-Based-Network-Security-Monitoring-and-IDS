from datetime import datetime, timezone
import uuid
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from .errors import AppError
from .security import decode_token, digest_token_id
from ..db.models import AuthSession, User

bearer = HTTPBearer(auto_error=False)


def get_db(request: Request):
    with request.app.state.session_factory() as session:
        try:
            yield session
        except Exception:
            session.rollback()
            raise


def current_user(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer), session=Depends(get_db)):
    if credentials is None:
        raise AppError(401, 'authentication_required', 'Sign in to access the security workspace.')
    claims = decode_token(credentials.credentials, request.app.state.settings)
    auth = session.scalar(select(AuthSession).where(AuthSession.token_digest == digest_token_id(claims['jti']),
                                                   AuthSession.revoked.is_(False), AuthSession.expires_at > datetime.now(timezone.utc)))
    user = session.get(User, uuid.UUID(claims['sub']))
    if auth is None or user is None or not user.active or auth.user_id != user.id:
        raise AppError(401, 'authentication_failed', 'Your session has ended. Please sign in again.')
    request.state.auth_session = auth
    return user
