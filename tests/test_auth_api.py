"""End-to-end API tests for accounts and per-user blog storage.

Runs the real FastAPI app against a throwaway SQLite file (migrated by
Alembic on startup, exactly like production) with the LLM pipeline
stubbed out, so it's fast and needs no Ollama.
"""
from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path

# Must be set before anything imports api.settings.
_TMP = Path(tempfile.mkdtemp(prefix="bwa-auth-test-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP / 'test.db').as_posix()}"
os.environ["LOGIN_MAX_FAILURES"] = "3"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

import pipeline  # noqa: E402
from api import settings  # noqa: E402
from api.auth import login_throttle  # noqa: E402
from api.db import SessionLocal  # noqa: E402
from api.main import app  # noqa: E402
from api.models import AuthSession, Blog, User  # noqa: E402

assert "bwa-auth-test-" in settings.DATABASE_URL, "tests must never touch the real database"

PASSWORD = "correct horse battery"


@pytest.fixture(autouse=True)
def _isolate(monkeypatch, tmp_path):
    # revise writes <slug>_revised.md into the cwd; keep that out of the repo.
    monkeypatch.chdir(tmp_path)
    login_throttle._fails.clear()

    def fake_run_pipeline(inputs, on_step=None, on_tick=None, on_token=None, on_state=None):
        state = {
            "topic": inputs["topic"],
            "plan": {"blog_title": f"All about {inputs['topic']}", "tasks": []},
            "evidence": [{"title": "A source", "url": "https://example.com/a", "snippet": "x"}],
            "image_specs": [],
            "final": f"# All about {inputs['topic']}\n\nBody text for {inputs['topic']}.",
        }
        return state, {"total_seconds": 1.0}

    monkeypatch.setattr(pipeline, "run_pipeline", fake_run_pipeline)
    monkeypatch.setattr(pipeline, "revise_draft", lambda md, instr: "# Revised title\n\nBetter words.")


def _client() -> TestClient:
    return TestClient(app)


def _signup(c: TestClient, email: str, name: str = "Test User", password: str = PASSWORD):
    return c.post("/api/auth/signup", json={"name": name, "email": email, "password": password})


def _generate(c: TestClient, topic: str) -> dict:
    job_id = c.post("/api/generate/start", json={"topic": topic}).json()["job_id"]
    for _ in range(100):
        data = c.get(f"/api/generate/{job_id}/result").json()
        if data["status"] != "running":
            return {"job_id": job_id, **data}
        time.sleep(0.02)
    raise AssertionError("generate job never finished")


# ------------------------------------------------------------------ sign up

def test_signup_creates_user_with_hashed_password_and_signs_in():
    with _client() as c:
        r = _signup(c, "  Asha@Example.COM ", name="  Asha   Rai ")
        assert r.status_code == 201
        user = r.json()["user"]
        assert user["email"] == "asha@example.com"  # normalised
        assert user["name"] == "Asha Rai"
        assert "password" not in str(user).lower()

        cookie = r.headers["set-cookie"].lower()
        assert settings.SESSION_COOKIE_NAME in cookie and "httponly" in cookie and "samesite=lax" in cookie

        assert c.get("/api/auth/me").json()["user"]["email"] == "asha@example.com"

    with SessionLocal() as db:
        row = db.scalar(select(User).where(User.email == "asha@example.com"))
        assert row.password_hash.startswith("$argon2id$")
        assert PASSWORD not in row.password_hash
        # only a hash of the cookie token is stored
        token_hash = db.scalar(select(AuthSession.token_hash).where(AuthSession.user_id == row.id))
        assert len(token_hash) == 64


def test_duplicate_email_is_rejected_case_insensitively():
    with _client() as c:
        assert _signup(c, "dup@example.com").status_code == 201
    with _client() as c:
        r = _signup(c, "DUP@example.com")
        assert r.status_code == 409
        assert "already exists" in r.json()["detail"]


@pytest.mark.parametrize(
    "body, message",
    [
        ({"name": "", "email": "a@example.com", "password": PASSWORD}, "Enter your name"),
        ({"name": "A", "email": "not-an-email", "password": PASSWORD}, "valid email"),
        ({"name": "A", "email": "a2@example.com", "password": "short"}, "at least 8"),
        ({"email": "a3@example.com", "password": PASSWORD}, "Name is required"),
    ],
)
def test_signup_validation_messages(body, message):
    with _client() as c:
        r = c.post("/api/auth/signup", json=body)
        assert r.status_code == 400
        assert message in r.json()["detail"]


# ------------------------------------------------------------------ sign in / out

def test_login_logout_and_session_revocation():
    with _client() as c:
        _signup(c, "login@example.com")
        c.post("/api/auth/logout")
        assert c.get("/api/auth/me").status_code == 401

        bad = c.post("/api/auth/login", json={"email": "login@example.com", "password": "wrong password"})
        assert bad.status_code == 401
        unknown = c.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrong password"})
        assert unknown.json()["detail"] == bad.json()["detail"]  # no account enumeration

        ok = c.post("/api/auth/login", json={"email": "LOGIN@example.com", "password": PASSWORD})
        assert ok.status_code == 200
        token = c.cookies.get(settings.SESSION_COOKIE_NAME)
        assert token and c.get("/api/auth/me").status_code == 200

        assert c.post("/api/auth/logout").status_code == 204
        assert c.get("/api/auth/me").status_code == 401

    # The old cookie is dead server-side even if a client kept it.
    with _client() as c2:
        c2.cookies.set(settings.SESSION_COOKIE_NAME, token)
        assert c2.get("/api/auth/me").status_code == 401


def test_repeated_failed_logins_are_throttled():
    with _client() as c:
        _signup(c, "throttle@example.com")
        c.post("/api/auth/logout")
        for _ in range(3):
            assert c.post("/api/auth/login", json={"email": "throttle@example.com", "password": "nope nope"}).status_code == 401
        r = c.post("/api/auth/login", json={"email": "throttle@example.com", "password": PASSWORD})
        assert r.status_code == 429 and "Retry-After" in r.headers


# ------------------------------------------------------------------ protection

@pytest.mark.parametrize(
    "method, path",
    [
        ("get", "/api/auth/me"),
        ("get", "/api/blogs"),
        ("get", "/api/blogs/1"),
        ("post", "/api/generate/start"),
        ("get", "/api/generate/abc/result"),
        ("get", "/api/generate/abc/stream"),
        ("get", "/api/generate/abc/download/markdown"),
        ("post", "/api/revise"),
    ],
)
def test_private_endpoints_require_sign_in(method, path):
    with _client() as c:
        kwargs = {"json": {"topic": "x"}} if path.endswith("start") else {}
        assert getattr(c, method)(path, **kwargs).status_code == 401


def test_private_responses_are_not_cached():
    with _client() as c:
        _signup(c, "nocache@example.com")
        assert c.get("/api/blogs").headers["cache-control"] == "no-store"
        job_id = _generate(c, "Caching")["job_id"]
        assert c.get(f"/api/generate/{job_id}/download/markdown").headers["cache-control"] == "no-store"


def test_cross_site_post_is_blocked():
    with _client() as c:
        r = c.post(
            "/api/auth/login",
            json={"email": "x@example.com", "password": PASSWORD},
            headers={"Origin": "https://evil.example"},
        )
        assert r.status_code == 403


# ------------------------------------------------------------------ blogs

def test_generated_blog_is_saved_for_its_owner_only():
    alice, bob = _client(), _client()
    with alice, bob:
        _signup(alice, "alice@example.com", name="Alice")
        _signup(bob, "bob@example.com", name="Bob")

        run = _generate(alice, "Mount Everest")
        assert run["status"] == "done" and run["blog_id"]

        blogs = alice.get("/api/blogs").json()
        assert blogs["total"] == 1
        saved = blogs["blogs"][0]
        assert saved["title"] == "All about Mount Everest"
        assert saved["topic"] == "Mount Everest"
        assert saved["kind"] == "generate" and saved["created_at"].endswith("Z")

        opened = alice.get(f"/api/blogs/{saved['id']}").json()
        assert "Body text for Mount Everest" in opened["result"]["final"]
        assert opened["result"]["evidence"][0]["url"] == "https://example.com/a"
        assert alice.get(f"/api/generate/{opened['job_id']}/download/markdown").status_code == 200

        # Bob sees none of it: not in his list, and every direct id is a 404.
        assert bob.get("/api/blogs").json() == {"blogs": [], "total": 0}
        assert bob.get(f"/api/blogs/{saved['id']}").status_code == 404
        assert bob.get(f"/api/generate/{run['job_id']}/result").status_code == 404
        assert bob.get(f"/api/generate/{run['job_id']}/stream").status_code == 404
        assert bob.get(f"/api/generate/{run['job_id']}/download/docx").status_code == 404
        assert bob.get(f"/api/generate/{opened['job_id']}/download/markdown").status_code == 404

        assert alice.get("/api/auth/me").json()["user"]["blog_count"] == 1
        assert bob.get("/api/auth/me").json()["user"]["blog_count"] == 0

    with SessionLocal() as db:
        row = db.get(Blog, saved["id"])
        assert row.user.email == "alice@example.com"


def test_revised_draft_is_saved_to_my_blogs():
    with _client() as c:
        _signup(c, "reviser@example.com")
        r = c.post(
            "/api/revise",
            files={"file": ("draft.md", b"# Old\n\nOld words.", "text/markdown")},
            data={"instruction": "Make it punchier"},
        )
        assert r.status_code == 200 and r.json()["blog_id"]
        blog = c.get("/api/blogs").json()["blogs"][0]
        assert blog["kind"] == "revise"
        assert blog["title"] == "Revised title"
        assert blog["topic"] == "Make it punchier"
        assert Path(r.json()["filename"]).is_file()  # the .md file is still written, as before


def test_deleting_a_user_cascades_to_sessions_and_blogs():
    with _client() as c:
        _signup(c, "gone@example.com")
        _generate(c, "Cascades")
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == "gone@example.com"))
        uid = user.id
        db.delete(user)
        db.commit()
        assert db.scalar(select(Blog).where(Blog.user_id == uid)) is None
        assert db.scalar(select(AuthSession).where(AuthSession.user_id == uid)) is None


# ------------------------------------------------------------------ password reset

import re as _re  # noqa: E402

from api import routes_password  # noqa: E402
from api.auth import reset_throttle  # noqa: E402
from api.models import PasswordResetToken  # noqa: E402


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(routes_password, "send_email", lambda to, subject, text, html=None: sent.append(
        {"to": to, "subject": subject, "text": text, "html": html}))
    reset_throttle._fails.clear()
    return sent


def _token_from(mail: dict) -> str:
    return _re.search(r"reset-password\?token=([A-Za-z0-9_\-]+)", mail["text"]).group(1)


def test_forgot_password_never_reveals_whether_email_exists(outbox):
    with _client() as c:
        _signup(c, "known@example.com")
        known = c.post("/api/auth/forgot-password", json={"email": "Known@Example.com"})
        unknown = c.post("/api/auth/forgot-password", json={"email": "nobody-here@example.com"})
        assert known.status_code == unknown.status_code == 200
        assert known.json() == unknown.json()
        assert [m["to"] for m in outbox] == ["known@example.com"]
        assert "/reset-password?token=" in outbox[0]["text"] and "Reset your password" in outbox[0]["html"]


def test_reset_password_flow_changes_password_and_signs_out_everywhere(outbox):
    other_device = _client()
    with _client() as c, other_device:
        _signup(c, "forgetful@example.com")
        other_device.post("/api/auth/login", json={"email": "forgetful@example.com", "password": PASSWORD})
        assert other_device.get("/api/auth/me").status_code == 200

        c.post("/api/auth/forgot-password", json={"email": "forgetful@example.com"})
        token = _token_from(outbox[-1])
        assert c.post("/api/auth/reset-password/verify", json={"token": token}).json() == {"valid": True}

        r = c.post("/api/auth/reset-password", json={"token": token, "password": "brand-new-pass-1"})
        assert r.status_code == 200

        # every existing session is revoked
        assert c.get("/api/auth/me").status_code == 401
        assert other_device.get("/api/auth/me").status_code == 401
        # old password no longer works, new one does
        assert c.post("/api/auth/login", json={"email": "forgetful@example.com", "password": PASSWORD}).status_code == 401
        assert c.post("/api/auth/login", json={"email": "forgetful@example.com", "password": "brand-new-pass-1"}).status_code == 200
        # the link is single-use
        again = c.post("/api/auth/reset-password", json={"token": token, "password": "another-pass-22"})
        assert again.status_code == 400 and "invalid or has expired" in again.json()["detail"]
        assert c.post("/api/auth/reset-password/verify", json={"token": token}).json() == {"valid": False}


def test_only_the_newest_reset_link_works(outbox):
    with _client() as c:
        _signup(c, "twice@example.com")
        c.post("/api/auth/forgot-password", json={"email": "twice@example.com"})
        c.post("/api/auth/forgot-password", json={"email": "twice@example.com"})
        first, second = _token_from(outbox[0]), _token_from(outbox[1])
        assert c.post("/api/auth/reset-password", json={"token": first, "password": "new-password-1"}).status_code == 400
        assert c.post("/api/auth/reset-password", json={"token": second, "password": "new-password-1"}).status_code == 200


def test_expired_and_bogus_reset_links_are_rejected(outbox):
    with _client() as c:
        _signup(c, "late@example.com")
        c.post("/api/auth/forgot-password", json={"email": "late@example.com"})
        token = _token_from(outbox[-1])
        with SessionLocal() as db:
            row = db.scalar(
                select(PasswordResetToken)
                .join(User, User.id == PasswordResetToken.user_id)
                .where(User.email == "late@example.com", PasswordResetToken.used_at.is_(None))
            )
            from datetime import timedelta
            row.expires_at = row.created_at - timedelta(minutes=1)
            # only the hash is stored, never the emailed token
            assert token not in row.token_hash
            db.commit()
        assert c.post("/api/auth/reset-password", json={"token": token, "password": "new-password-1"}).status_code == 400
        assert c.post("/api/auth/reset-password", json={"token": "made-up", "password": "new-password-1"}).status_code == 400


def test_reset_validates_new_password_and_throttles_requests(outbox):
    with _client() as c:
        _signup(c, "rules@example.com")
        c.post("/api/auth/forgot-password", json={"email": "rules@example.com"})
        token = _token_from(outbox[-1])
        weak = c.post("/api/auth/reset-password", json={"token": token, "password": "short"})
        assert weak.status_code == 400 and "at least 8" in weak.json()["detail"]
        assert c.post("/api/auth/forgot-password", json={"email": "not-an-email"}).status_code == 400
        # 3 requests per window (default); one used above
        c.post("/api/auth/forgot-password", json={"email": "rules@example.com"})
        c.post("/api/auth/forgot-password", json={"email": "rules@example.com"})
        limited = c.post("/api/auth/forgot-password", json={"email": "rules@example.com"})
        assert limited.status_code == 429 and "Retry-After" in limited.headers
