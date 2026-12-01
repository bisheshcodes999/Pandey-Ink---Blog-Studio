"""FastAPI app exposing PandeyInk's existing pipeline.py functions over
HTTP for the React frontend, plus user accounts and per-user blog
storage (SQLite by default, via SQLAlchemy + Alembic).

The Streamlit app (bwa_frontend.py) keeps working exactly as before
and can run side by side with this; both call the same pipeline.py
functions.

Run from the project root:

    uvicorn api.main:app --reload --port 8000

Database migrations run automatically on startup.
"""
from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

# So `import pipeline` / `import backend...` resolve the same way they
# do for bwa_frontend.py, regardless of the exact cwd uvicorn was
# launched from.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api import settings
from api.db import run_migrations
from api.routes_auth import router as auth_router
from api.routes_password import router as password_router
from api.routes_blogs import router as blogs_router
from api.routes_downloads import router as downloads_router
from api.routes_generate import router as generate_router
from api.routes_library import router as library_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    run_migrations()
    yield


app = FastAPI(title="PandeyInk API", version="0.2.0", lifespan=lifespan)

_UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@app.middleware("http")
async def check_origin(request: Request, call_next):
    """Defence in depth against CSRF on top of the SameSite=Lax cookie:
    a state-changing request that says it comes from a browser origin
    must come from one we trust (or from this API's own origin)."""
    if request.method in _UNSAFE_METHODS:
        origin = (request.headers.get("origin") or "").rstrip("/")
        if origin:
            own = f"{request.url.scheme}://{request.headers.get('host', '')}"
            if origin not in settings.CORS_ORIGINS and origin != own:
                return JSONResponse({"detail": "Request blocked: unknown origin."}, status_code=403)
    response = await call_next(request)
    # API responses are per-user and private: never let the browser (or
    # a proxy) keep a copy that outlives the session, e.g. after logout
    # on a shared computer.
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    """One readable message (e.g. "Enter a valid email address") instead
    of FastAPI's raw 422 list, so forms can show it as-is."""
    errors = exc.errors()
    first = errors[0] if errors else {}
    msg = str(first.get("msg") or "Check the form and try again.")
    msg = msg.removeprefix("Value error, ")
    loc = first.get("loc") or ()
    field = loc[-1] if loc and loc[0] == "body" and len(loc) > 1 else None
    if first.get("type") == "missing" and field:
        msg = f"{str(field).capitalize()} is required."
    return JSONResponse({"detail": msg, "field": field}, status_code=400)


app.include_router(auth_router)
app.include_router(password_router)
app.include_router(blogs_router)
app.include_router(generate_router)
app.include_router(downloads_router)
app.include_router(library_router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
