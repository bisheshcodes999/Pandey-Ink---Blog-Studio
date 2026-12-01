"""Download endpoints for a finished generate job -- mirrors
bwa_frontend.py's three Article-tab download buttons (Markdown, Word,
zip bundle) exactly, reusing the same pipeline.py/ui.docx_export
functions the Streamlit app already calls.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

import pipeline as pipeline_module
from api.auth import current_user
from api.job_manager import get_job
from api.models import User
from ui.docx_export import markdown_to_docx_bytes
from ui.saved_posts import extract_title_from_md

router = APIRouter(prefix="/api/generate", tags=["downloads"])


def _require_final_md(job_id: str, user: User) -> tuple[str, str]:
    job = get_job(job_id, user.id)
    if job is None or job.result is None:
        raise HTTPException(404, "No finished result for this job yet.")
    final_md = job.result.get("final") or ""
    plan = job.result.get("plan") or {}
    blog_title = plan.get("blog_title") or extract_title_from_md(final_md, "Untitled post")
    return final_md, blog_title


@router.get("/{job_id}/download/markdown")
def download_markdown(job_id: str, user: User = Depends(current_user)):
    final_md, blog_title = _require_final_md(job_id, user)
    filename = f"{pipeline_module.safe_slug(blog_title)}.md"
    return Response(
        content=final_md.encode("utf-8"),
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{job_id}/download/docx")
def download_docx(job_id: str, user: User = Depends(current_user)):
    final_md, blog_title = _require_final_md(job_id, user)
    try:
        docx_bytes = markdown_to_docx_bytes(final_md)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(500, "Couldn't convert this post to Word.") from exc
    filename = f"{pipeline_module.safe_slug(blog_title)}.docx"
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{job_id}/download/bundle")
def download_bundle(job_id: str, user: User = Depends(current_user)):
    final_md, blog_title = _require_final_md(job_id, user)
    filename = f"{pipeline_module.safe_slug(blog_title)}.md"
    zip_bytes = pipeline_module.bundle_zip(final_md, filename, Path("images"))
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{pipeline_module.safe_slug(blog_title)}_bundle.zip"'
        },
    )
