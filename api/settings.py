"""Settings for the API layer's database and auth, read from env vars
(and .env, via python-dotenv -- same as backend/config.py).

Nothing here is secret by default: the database is a local SQLite
file and sessions are random server-side tokens (no signing key), so
the app runs with zero configuration. Every value can be overridden
per deployment without touching code.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


# SQLAlchemy URL. Default is an absolute path to pandeyink.db in the
# project root, so it's the same file whatever directory uvicorn was
# started from. Point this at PostgreSQL later with e.g.
# postgresql+psycopg://user:pass@host/dbname -- the models and
# migrations don't change.
DATABASE_URL = os.getenv("DATABASE_URL", "").strip() or f"sqlite:///{(PROJECT_ROOT / 'pandeyink.db').as_posix()}"

# Session cookie. HttpOnly always (JS can never read it) and
# SameSite=Lax (not sent on cross-site POSTs, which blocks CSRF).
# Secure must be on in production (HTTPS); it's off by default only
# because local dev runs on plain http://localhost.
SESSION_COOKIE_NAME = os.getenv("SESSION_COOKIE_NAME", "bwa_session").strip() or "bwa_session"
SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", False)
SESSION_TTL_DAYS = int(os.getenv("SESSION_TTL_DAYS", "14") or "14")

# Browser origins allowed to call the API (CORS + the Origin check on
# state-changing requests in api/main.py). Comma-separated.
CORS_ORIGINS = [
    o.strip().rstrip("/")
    for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]

# Where the web app lives -- used to build the link in password-reset
# emails. Set to the real frontend URL when deployed.
APP_BASE_URL = (os.getenv("APP_BASE_URL", "").strip() or "http://localhost:5173").rstrip("/")

# Password reset: how long an emailed link works, and how many reset
# emails one email address / IP can request per window.
PASSWORD_RESET_TTL_MINUTES = int(os.getenv("PASSWORD_RESET_TTL_MINUTES", "30") or "30")
RESET_MAX_REQUESTS = int(os.getenv("RESET_MAX_REQUESTS", "3") or "3")
RESET_WINDOW_SECONDS = int(os.getenv("RESET_WINDOW_SECONDS", "900") or "900")

# Outgoing email over SMTP -- works with Gmail (smtp.gmail.com:587 and an
# App Password), Outlook, Zoho, SendGrid, Brevo, Mailgun, Amazon SES...
# Leave SMTP_HOST empty in local dev: emails are then printed to the API
# console instead of sent, so the reset flow still works end to end.
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587") or "587")
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
# "starttls" (port 587, Gmail default), "ssl" (port 465) or "none".
SMTP_SECURITY = (os.getenv("SMTP_SECURITY", "starttls").strip().lower() or "starttls")
# From address shown to users. Gmail requires it to be your own address.
SMTP_FROM = os.getenv("SMTP_FROM", "").strip() or SMTP_USERNAME
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "PandeyInk").strip() or "PandeyInk"

# Sign-in throttle: this many failed attempts for one email from one IP
# within the window locks that pair out until the window passes.
LOGIN_MAX_FAILURES = int(os.getenv("LOGIN_MAX_FAILURES", "5") or "5")
LOGIN_WINDOW_SECONDS = int(os.getenv("LOGIN_WINDOW_SECONDS", "900") or "900")
