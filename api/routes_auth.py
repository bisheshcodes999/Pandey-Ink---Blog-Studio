"""POST /api/auth/signup, /login, /logout and GET /api/auth/me."""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, field_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.auth import (
    create_session,
    current_user,
    end_session,
    hash_password,
    login_throttle,
    verify_and_maybe_rehash,
)
from api.db import get_db, iso_utc
from api.models import Blog, User

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Pragmatic check (something@something.tld, no spaces). Real
# deliverability can only be proven by sending mail, which this app
# doesn't do.
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
MIN_PASSWORD = 8
MAX_PASSWORD = 128


def _normalize_email(value: str) -> str:
    return (value or "").strip().lower()


def check_password(v: str) -> str:
    """Password rules shared by sign-up and password reset."""
    v = v or ""
    if len(v) < MIN_PASSWORD:
        raise ValueError(f"Use at least {MIN_PASSWORD} characters for your password.")
    if len(v) > MAX_PASSWORD:
        raise ValueError(f"Keep your password under {MAX_PASSWORD} characters.")
    if v.strip() == "":
        raise ValueError("Your password can't be only spaces.")
    return v


class SignupRequest(BaseModel):
    name: str
    email: str
    password: str

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = " ".join((v or "").split())
        if not v:
            raise ValueError("Enter your name.")
        if len(v) > 100:
            raise ValueError("Keep your name under 100 characters.")
        return v

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = _normalize_email(v)
        if not v:
            raise ValueError("Enter your email address.")
        if len(v) > 254 or not _EMAIL_RE.match(v):
            raise ValueError("Enter a valid email address, like name@example.com.")
        return v

    @field_validator("password")
    @classmethod
    def _password(cls, v: str) -> str:
        return check_password(v)


class LoginRequest(BaseModel):
    email: str
    password: str


def user_public(user: User, db: Session | None = None) -> dict:
    data = {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "created_at": iso_utc(user.created_at),
    }
    if db is not None:
        data["blog_count"] = db.scalar(select(func.count(Blog.id)).where(Blog.user_id == user.id)) or 0
    return data


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(body: SignupRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    if db.scalar(select(User.id).where(User.email == body.email)) is not None:
        raise HTTPException(409, "An account with this email already exists. Sign in instead.")
    user = User(name=body.name, email=body.email, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two sign-ups for the same email at the same moment
        db.rollback()
        raise HTTPException(409, "An account with this email already exists. Sign in instead.")
    db.refresh(user)
    # Signed in straight away, so the new user lands in the studio.
    create_session(db, user, response, request.headers.get("user-agent", ""))
    return {"user": user_public(user, db)}


@router.post("/login")
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    email = _normalize_email(body.email)
    if not email or not body.password:
        raise HTTPException(400, "Enter your email and password.")

    ip = _client_ip(request)
    wait = login_throttle.retry_after(ip, email)
    if wait:
        minutes = max(1, round(wait / 60))
        raise HTTPException(
            429,
            f"Too many failed attempts. Try again in about {minutes} minute{'s' if minutes != 1 else ''}.",
            headers={"Retry-After": str(wait)},
        )

    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if not verify_and_maybe_rehash(db, user, body.password):
        login_throttle.record_failure(ip, email)
        # Same message either way: don't reveal which emails have accounts.
        raise HTTPException(401, "That email and password don't match an account.")

    login_throttle.reset(ip, email)
    create_session(db, user, response, request.headers.get("user-agent", ""))
    return {"user": user_public(user, db)}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, db: Session = Depends(get_db)):
    # Works whether or not the session is still valid, so a stale tab
    # can always sign out cleanly.
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    end_session(db, request, response)
    return response


@router.get("/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"user": user_public(user, db)}
