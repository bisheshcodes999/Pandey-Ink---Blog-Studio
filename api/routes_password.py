"""Forgot / reset password.

POST /api/auth/forgot-password        {email}            -> always the same reply
POST /api/auth/reset-password/verify  {token}            -> {valid}
POST /api/auth/reset-password         {token, password}  -> sets the new password

Flow: the user asks for a link; if the email has an account we store
SHA-256 of a random one-time token and email them
APP_BASE_URL/reset-password?token=<token>. The link works once, for
PASSWORD_RESET_TTL_MINUTES. Using it sets the new password, spends every
outstanding link for that user, and signs them out everywhere.

The reply to forgot-password never says whether the email exists, and
the email is sent in the background so response time doesn't tell
either. Tokens travel in the request body, not the URL, so they don't
end up in server access logs.
"""
from __future__ import annotations

import logging
import secrets
from datetime import timedelta
from html import escape

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, field_validator
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from api import settings
from api.auth import hash_password, reset_throttle, token_hash
from api.db import get_db, utcnow
from api.mailer import send_email
from api.models import AuthSession, PasswordResetToken, User
from api.routes_auth import _EMAIL_RE, _normalize_email, check_password

router = APIRouter(prefix="/api/auth", tags=["password"])
log = logging.getLogger("api.mailer")

GENERIC_REPLY = (
    "If an account exists for that email, we've sent a link to reset the password. "
    "Check your inbox (and spam folder)."
)


class ForgotRequest(BaseModel):
    email: str


class TokenRequest(BaseModel):
    token: str


class ResetRequest(BaseModel):
    token: str
    password: str

    @field_validator("password")
    @classmethod
    def _password(cls, v: str) -> str:
        return check_password(v)


def _reset_email(name: str, link: str) -> tuple[str, str, str]:
    minutes = settings.PASSWORD_RESET_TTL_MINUTES
    subject = "Reset your PandeyInk password"
    text = (
        f"Hi {name},\n\n"
        f"Someone (hopefully you) asked to reset the password for your PandeyInk account.\n\n"
        f"Reset it here (the link works once, for {minutes} minutes):\n{link}\n\n"
        f"If you didn't ask for this, ignore this email; your password won't change.\n\n"
        f"PandeyInk"
    )
    safe_link = escape(link, quote=True)
    html = f"""\
<!doctype html><html><body style="margin:0;background:#f6f6f4;font-family:Inter,Segoe UI,Arial,sans-serif;color:#1a1a1f">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="padding:32px 16px">
    <tr><td align="center">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:480px;background:#ffffff;border:1px solid #e7e5e1;border-radius:16px;padding:32px">
        <tr><td>
          <p style="margin:0 0 4px;font-size:20px;font-weight:600;font-family:Georgia,serif">Pandey<em style="color:#b8431a">Ink</em></p>
          <h1 style="margin:24px 0 12px;font-size:22px;font-family:Georgia,serif">Reset your password</h1>
          <p style="margin:0 0 20px;font-size:15px;line-height:1.55;color:#4b4b55">Hi {escape(name)}, someone (hopefully you) asked to reset the password for your PandeyInk account.</p>
          <p style="margin:0 0 24px"><a href="{safe_link}" style="display:inline-block;background:#b8431a;color:#ffffff;text-decoration:none;font-weight:600;font-size:15px;padding:12px 22px;border-radius:10px">Choose a new password</a></p>
          <p style="margin:0 0 8px;font-size:13px;color:#6b6b75">This link works once, for {minutes} minutes. If the button doesn't work, paste this into your browser:</p>
          <p style="margin:0 0 24px;font-size:12px;word-break:break-all;color:#6b6b75">{safe_link}</p>
          <p style="margin:0;font-size:13px;color:#6b6b75">If you didn't ask for this, ignore this email; your password won't change.</p>
        </td></tr>
      </table>
    </td></tr>
  </table>
</body></html>"""
    return subject, text, html


def _send_reset_email(to: str, name: str, link: str) -> None:
    subject, text, html = _reset_email(name, link)
    try:
        send_email(to, subject, text, html)
    except Exception:  # noqa: BLE001 - never surface delivery failures to the requester
        log.exception("Couldn't send the password reset email to %s", to)


def _valid_token_row(db: Session, raw: str) -> PasswordResetToken | None:
    raw = (raw or "").strip()
    if not raw or len(raw) > 200:
        return None
    return db.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash(raw),
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > utcnow(),
        )
    )


@router.post("/forgot-password")
def forgot_password(body: ForgotRequest, request: Request, background: BackgroundTasks, db: Session = Depends(get_db)):
    email = _normalize_email(body.email)
    if not email or not _EMAIL_RE.match(email):
        raise HTTPException(400, "Enter a valid email address, like name@example.com.")

    ip = request.client.host if request.client else "unknown"
    wait = reset_throttle.retry_after(ip, email)
    if wait:
        minutes = max(1, round(wait / 60))
        raise HTTPException(
            429,
            f"Too many reset requests. Try again in about {minutes} minute{'s' if minutes != 1 else ''}.",
            headers={"Retry-After": str(wait)},
        )
    reset_throttle.record_failure(ip, email)

    user = db.scalar(select(User).where(User.email == email))
    if user is not None:
        now = utcnow()
        # Only the newest link works: spend any earlier unused ones.
        db.execute(
            update(PasswordResetToken)
            .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
            .values(used_at=now)
        )
        raw = secrets.token_urlsafe(32)
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=token_hash(raw),
                created_at=now,
                expires_at=now + timedelta(minutes=settings.PASSWORD_RESET_TTL_MINUTES),
            )
        )
        db.commit()
        link = f"{settings.APP_BASE_URL}/reset-password?token={raw}"
        background.add_task(_send_reset_email, user.email, user.name, link)

    return {"message": GENERIC_REPLY}


@router.post("/reset-password/verify")
def verify_reset_token(body: TokenRequest, db: Session = Depends(get_db)):
    return {"valid": _valid_token_row(db, body.token) is not None}


@router.post("/reset-password")
def reset_password(body: ResetRequest, db: Session = Depends(get_db)):
    row = _valid_token_row(db, body.token)
    if row is None:
        raise HTTPException(400, "This reset link is invalid or has expired. Request a new one.")
    now = utcnow()
    user = db.get(User, row.user_id)
    user.password_hash = hash_password(body.password)
    # Spend this link and any others, and sign out every device: whoever
    # knew the old password (or had a session) is locked out now.
    db.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
        .values(used_at=now)
    )
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
    db.commit()
    return {"message": "Your password has been changed. Sign in with your new password."}
