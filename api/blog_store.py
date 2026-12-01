"""Saving finished posts to the database, and turning a saved row back
into the result shape the frontend renders.

Called from the generate job thread (api/job_manager.py) and the
revise endpoint. The pipeline still writes its <slug>.md file exactly
as before; this is an additional, per-user copy.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from api.db import SessionLocal, iso_utc
from api.models import Blog

log = logging.getLogger(__name__)


def _excerpt(md: str, limit: int = 160) -> str:
    for line in md.splitlines():
        text = line.strip()
        if text and not text.startswith(("#", "!", ">", "|", "```", "-", "*", "<")):
            return text[:limit] + ("..." if len(text) > limit else "")
    return ""


def save_blog(
    user_id: int,
    *,
    title: str,
    topic: str,
    content: str,
    kind: str = "generate",
    sources: Optional[List[Dict[str, Any]]] = None,
) -> Optional[int]:
    """Insert one blog row for user_id; returns its id. Never raises:
    a database hiccup must not throw away a post the user just waited
    minutes for (it's still in the .md file and in the live result)."""
    db = SessionLocal()
    try:
        blog = Blog(
            user_id=user_id,
            title=(title or "Untitled post").strip()[:300] or "Untitled post",
            topic=(topic or "").strip(),
            content=content or "",
            kind=kind,
            sources_json=json.dumps(sources) if sources else None,
            word_count=len((content or "").split()),
        )
        db.add(blog)
        db.commit()
        return blog.id
    except Exception:  # noqa: BLE001
        db.rollback()
        log.exception("Couldn't save blog for user %s", user_id)
        return None
    finally:
        db.close()


def blog_summary(blog: Blog) -> Dict[str, Any]:
    return {
        "id": blog.id,
        "title": blog.title,
        "topic": blog.topic,
        "kind": blog.kind,
        "excerpt": _excerpt(blog.content),
        "words": blog.word_count,
        "created_at": iso_utc(blog.created_at),
    }


def blog_sources(blog: Blog) -> List[Dict[str, Any]]:
    if not blog.sources_json:
        return []
    try:
        data = json.loads(blog.sources_json)
        return data if isinstance(data, list) else []
    except ValueError:
        return []
