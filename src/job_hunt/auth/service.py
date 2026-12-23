"""Password hashing, sessions and login throttling.

Sessions are random tokens. Only their SHA-256 is stored, so a leaked database
does not contain anything that can be used as a cookie.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from collections import deque
from datetime import datetime, timedelta
from threading import Lock

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from job_hunt.clock import utcnow
from job_hunt.models import AuthCredential, AuthSession

SESSION_LIFETIME = timedelta(days=30)
MIN_PASSWORD_LENGTH = 12

_N, _R, _P = 2**15, 8, 3  # OWASP-recommended scrypt cost
_MAXMEM = 128 * _N * _R * 2


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, maxmem=_MAXMEM)
    parts = (base64.b64encode(b).decode() for b in (salt, digest))
    return f"scrypt${_N}${_R}${_P}$" + "$".join(parts)


def verify_password(password: str, stored: str) -> bool:
    _, n, r, p, salt, digest = stored.split("$")
    n_i, r_i, p_i = int(n), int(r), int(p)
    candidate = hashlib.scrypt(
        password.encode(),
        salt=base64.b64decode(salt),
        n=n_i,
        r=r_i,
        p=p_i,
        maxmem=128 * n_i * r_i * 2,
    )
    return hmac.compare_digest(candidate, base64.b64decode(digest))


def is_configured(db: Session) -> bool:
    return db.get(AuthCredential, 1) is not None


def set_password(db: Session, password: str) -> None:
    """Set the owner's password and sign out every existing session."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Use at least {MIN_PASSWORD_LENGTH} characters.")
    db.merge(AuthCredential(id=1, password_hash=hash_password(password), updated_at=utcnow()))
    db.execute(delete(AuthSession))


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(db: Session, now: datetime | None = None) -> str:
    now = now or utcnow()
    db.execute(delete(AuthSession).where(AuthSession.expires_at <= now))
    token = secrets.token_urlsafe(32)
    db.add(
        AuthSession(
            token_hash=_token_hash(token), created_at=now, expires_at=now + SESSION_LIFETIME
        )
    )
    return token


def session_is_valid(db: Session, token: str | None, now: datetime | None = None) -> bool:
    if not token:
        return False
    row = db.scalar(select(AuthSession).where(AuthSession.token_hash == _token_hash(token)))
    return row is not None and row.expires_at > (now or utcnow())


def end_session(db: Session, token: str | None) -> None:
    if token:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == _token_hash(token)))


class LoginThrottle:
    """Allow a limited number of failed logins per window, for the whole app.

    There is one account and every request arrives through the web proxy, so
    counting per client address would count the proxy. Kept in memory: run one
    API process (SQLite wants that anyway).
    """

    def __init__(self, limit: int = 10, window: timedelta = timedelta(minutes=5)) -> None:
        self._limit = limit
        self._window = window
        self._failures: deque[datetime] = deque()
        self._lock = Lock()

    def retry_after(self, now: datetime | None = None) -> int:
        """Seconds to wait, or 0 if a login attempt is allowed."""
        now = now or utcnow()
        with self._lock:
            while self._failures and now - self._failures[0] >= self._window:
                self._failures.popleft()
            if len(self._failures) < self._limit:
                return 0
            return max(1, int((self._failures[0] + self._window - now).total_seconds()))

    def record_failure(self, now: datetime | None = None) -> None:
        with self._lock:
            self._failures.append(now or utcnow())

    def reset(self) -> None:
        with self._lock:
            self._failures.clear()


login_throttle = LoginThrottle()
