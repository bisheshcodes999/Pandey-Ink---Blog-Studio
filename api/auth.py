"""Password hashing, server-side sessions and the `current_user`
dependency that protects every private endpoint.

- Passwords: Argon2id (argon2-cffi's PasswordHasher defaults, the
  OWASP-recommended algorithm). Hashes are upgraded transparently on
  login if the parameters ever change.
- Sessions: a 256-bit random token in an HttpOnly, SameSite=Lax
  cookie. The database stores only SHA-256(token), so the table can't
  be used to forge cookies. Logout deletes the row (instant revoke).
"""
from __future__ import annotations

import hashlib
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import timedelta
from typing import Deque, Dict, Optional, Tuple

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from api import settings
from api.db import get_db, utcnow
from api.models import AuthSession, User

_hasher = PasswordHasher()
# Verified against when the email doesn't exist, so "no such user" and
# "wrong password" take the same time and can't be told apart.
_DUMMY_HASH = _hasher.hash("not-a-real-password-" + secrets.token_hex(8))


# ---------------------------------------------------------------- passwords

def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def verify_and_maybe_rehash(db: Session, user: Optional[User], password: str) -> bool:
    if user is None:
        verify_password(_DUMMY_HASH, password)
        return False
    if not verify_password(user.password_hash, password):
        return False
    if _hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
        db.commit()
    return True


# ---------------------------------------------------------------- sessions

def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db: Session, user: User, response: Response, user_agent: str = "") -> None:
    token = secrets.token_urlsafe(32)
    now = utcnow()
    # Housekeeping: drop this user's expired sessions while we're here.
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id, AuthSession.expires_at <= now))
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=_token_hash(token),
            created_at=now,
            expires_at=now + timedelta(days=settings.SESSION_TTL_DAYS),
            user_agent=(user_agent or "")[:300] or None,
        )
    )
    db.commit()
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.SESSION_TTL_DAYS * 24 * 3600,
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


def end_session(db: Session, request: Request, response: Response) -> None:
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if token:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == _token_hash(token)))
        db.commit()
    clear_session_cookie(response)


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite="lax",
    )


def get_optional_user(request: Request, db: Session = Depends(get_db)) -> Optional[User]:
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not token:
        return None
    row = db.execute(
        select(User)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(AuthSession.token_hash == _token_hash(token), AuthSession.expires_at > utcnow())
    ).scalar_one_or_none()
    return row


def current_user(user: Optional[User] = Depends(get_optional_user)) -> User:
    """Dependency for every private endpoint: 401 unless signed in."""
    if user is None:
        raise HTTPException(status_code=401, detail="Please sign in to continue.")
    return user


# ---------------------------------------------------------------- sign-in throttle

class LoginThrottle:
    """Counts events (failed sign-ins, reset emails) per (client IP, email)
    in a sliding window. In-process on purpose: it only slows abuse and
    resets on restart, it isn't account state. Swap for Redis if you run
    several workers."""

    def __init__(self, max_events: Optional[int] = None, window_seconds: Optional[int] = None) -> None:
        self._fails: Dict[Tuple[str, str], Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._max = max_events
        self._window = window_seconds

    @property
    def max_events(self) -> int:
        return self._max if self._max is not None else settings.LOGIN_MAX_FAILURES

    @property
    def window(self) -> int:
        return self._window if self._window is not None else settings.LOGIN_WINDOW_SECONDS

    def _prune(self, key: Tuple[str, str], now: float) -> Deque[float]:
        q = self._fails[key]
        while q and now - q[0] > self.window:
            q.popleft()
        return q

    def retry_after(self, ip: str, email: str) -> int:
        now = time.monotonic()
        with self._lock:
            q = self._prune((ip, email), now)
            if len(q) < self.max_events:
                return 0
            return max(1, int(self.window - (now - q[0])))

    def record_failure(self, ip: str, email: str) -> None:
        with self._lock:
            self._fails[(ip, email)].append(time.monotonic())

    def reset(self, ip: str, email: str) -> None:
        with self._lock:
            self._fails.pop((ip, email), None)


login_throttle = LoginThrottle()
reset_throttle = LoginThrottle(settings.RESET_MAX_REQUESTS, settings.RESET_WINDOW_SECONDS)


def token_hash(token: str) -> str:
    return _token_hash(token)
