from datetime import datetime, timedelta, timezone
import hashlib
from threading import Lock
from time import monotonic
import uuid
import jwt
from pwdlib import PasswordHash
from .errors import AppError

password_hash = PasswordHash.recommended()
# Verify a real Argon2 hash on unknown-user login too, avoiding a cheap username oracle.
DUMMY_HASH = password_hash.hash('unusable-' + str(uuid.uuid4()))


def hash_password(password):
    if not 12 <= len(password) <= 256:
        raise ValueError('Use a password between 12 and 256 characters')
    return password_hash.hash(password)


def verify_password(password, encoded):
    try:
        return password_hash.verify(password, encoded)
    except Exception:
        return False


def digest_token_id(value):
    return hashlib.sha256(value.encode()).hexdigest()


def issue_token(user_id, settings):
    now = datetime.now(timezone.utc)
    expiry = now + timedelta(minutes=settings.access_token_minutes)
    identifier = str(uuid.uuid4())
    token = jwt.encode({'sub': str(user_id), 'jti': identifier, 'iat': now, 'exp': expiry,
                        'iss': 'ids-api', 'aud': 'ids-dashboard'}, settings.jwt_secret.get_secret_value(), algorithm='HS256')
    return token, digest_token_id(identifier), expiry


def decode_token(token, settings):
    try:
        claims = jwt.decode(token, settings.jwt_secret.get_secret_value(), algorithms=['HS256'],
                            audience='ids-dashboard', issuer='ids-api', options={'require': ['exp', 'iat', 'sub', 'jti']})
        uuid.UUID(claims['sub'])
        uuid.UUID(claims['jti'])
        return claims
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise AppError(401, 'authentication_failed', 'Your session is invalid or expired. Please sign in again.') from None


class LoginLimiter:
    """Bounded per-process login throttle; one API worker is the documented deployment."""
    def __init__(self):
        self.failures, self.lock = {}, Lock()

    def check(self, key):
        with self.lock:
            now = monotonic()
            self.failures = {k: v for k, v in self.failures.items() if now-v[1] < 600}
            if len(self.failures) > 2000:
                raise AppError(429, 'login_limited', 'Login is busy. Please try again later.')
            if self.failures.get(key, (0, now))[0] >= 5:
                raise AppError(429, 'login_limited', 'Too many failed sign-ins. Try again in ten minutes.')

    def failed(self, key):
        with self.lock:
            count, _ = self.failures.get(key, (0, 0))
            self.failures[key] = (count+1, monotonic())

    def succeeded(self, key):
        with self.lock:
            self.failures.pop(key, None)
