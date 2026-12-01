"""SQLAlchemy engine/session setup and migration runner.

The schema is owned by Alembic (migrations/ in the project root), not
by Base.metadata.create_all(), so every change ships as a reviewable,
reversible migration. run_migrations() is called once at API startup,
which means a fresh checkout creates the database on first run and an
existing one is upgraded in place -- no manual step needed.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from api import settings


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    """Naive UTC timestamp. SQLite has no timezone-aware column type, so
    everything is stored and compared as naive UTC; the API adds the
    'Z' suffix when serializing."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso_utc(value: datetime | None) -> str | None:
    return value.isoformat(timespec="seconds") + "Z" if value else None


_is_sqlite = settings.DATABASE_URL.startswith("sqlite")

engine = create_engine(
    settings.DATABASE_URL,
    # Generation runs on background threads (api/job_manager.py) and
    # saves its blog from there, so connections cross threads.
    connect_args={"check_same_thread": False, "timeout": 15} if _is_sqlite else {},
    pool_pre_ping=True,
)

if _is_sqlite:

    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_conn, _record):  # pragma: no cover - trivial
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")  # enforce ON DELETE CASCADE
        cur.execute("PRAGMA journal_mode=WAL")  # readers don't block the writer
        cur.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_migrations() -> None:
    """alembic upgrade head, programmatically."""
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(settings.PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(settings.PROJECT_ROOT / "migrations"))
    cfg.attributes["configure_logger"] = False  # keep uvicorn's logging config
    command.upgrade(cfg, "head")
