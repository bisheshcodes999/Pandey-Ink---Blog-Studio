"""The signed-in user's saved blogs ("My Blogs").

GET /api/blogs          -> newest first, paginated
GET /api/blogs/{id}     -> reopen one (+ job_id so exports work)

Every query is filtered by the current user's id, and another user's
blog id returns 404 (not 403), so ids can't be probed for existence.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.auth import current_user
from api.blog_store import blog_sources, blog_summary
from api.db import get_db
from api.job_manager import create_completed_job, serialize_final_state
from api.models import Blog, User

router = APIRouter(prefix="/api/blogs", tags=["blogs"])


@router.get("")
def list_blogs(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    total = db.scalar(select(func.count(Blog.id)).where(Blog.user_id == user.id)) or 0
    rows = db.scalars(
        select(Blog)
        .where(Blog.user_id == user.id)
        .order_by(Blog.created_at.desc(), Blog.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return {"blogs": [blog_summary(b) for b in rows], "total": total}


@router.get("/{blog_id}")
def open_blog(blog_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    blog = db.scalar(select(Blog).where(Blog.id == blog_id, Blog.user_id == user.id))
    if blog is None:
        raise HTTPException(404, "That blog doesn't exist.")
    result = serialize_final_state(
        {
            "final": blog.content,
            "plan": {"blog_title": blog.title, "tasks": []},
            "evidence": blog_sources(blog),
            "image_specs": [],
            "topic": blog.topic,
        }
    )
    return {
        "job_id": create_completed_job(result, user_id=user.id),
        "result": result,
        "blog": blog_summary(blog),
    }
