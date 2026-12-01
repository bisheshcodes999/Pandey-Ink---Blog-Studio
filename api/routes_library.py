""""Improve an existing draft" endpoint.

POST /api/revise  -> upload a draft (.md/.txt/.docx) + instruction

Same helpers the Streamlit app uses (ui/docx_import.py,
pipeline.revise_draft). The revised post is still written to
<slug>_revised.md as before, and is now also saved to the signed-in
user's blogs.

The old GET /api/posts endpoints listed every .md file in the project
folder. With accounts that would show one user's posts to everyone, so
the React app's history now comes from GET /api/blogs (per-user, see
routes_blogs.py). The .md files and the Streamlit app are unchanged.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

import pipeline as pipeline_module
from api.auth import current_user
from api.blog_store import save_blog
from api.job_manager import create_completed_job, serialize_final_state
from api.models import User
from ui.docx_import import extract_draft_text
from ui.saved_posts import extract_title_from_md

router = APIRouter(prefix="/api", tags=["library"])

_MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def _result_from_md(md: str, title: str) -> dict:
    state = {"final": md, "plan": {"blog_title": title, "tasks": []}, "evidence": [], "image_specs": []}
    return serialize_final_state(state)


@router.post("/revise")
async def revise(
    file: UploadFile = File(...),
    instruction: str = Form(...),
    user: User = Depends(current_user),
):
    if not instruction.strip():
        raise HTTPException(400, "Describe what you want changed.")
    data = await file.read()
    if len(data) > _MAX_UPLOAD_BYTES:
        raise HTTPException(413, "That file is larger than 5 MB.")
    try:
        draft_md = extract_draft_text(file.filename or "", data)
    except ValueError as exc:
        raise HTTPException(400, "Upload a .md, .txt or .docx file.") from exc
    if not draft_md.strip():
        raise HTTPException(400, "That file doesn't seem to have any text in it.")

    try:
        revised_md = pipeline_module.revise_draft(draft_md, instruction.strip())
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            502,
            "The revise call failed. This usually means Ollama isn't running or the "
            "configured model isn't pulled locally.",
        ) from exc

    title = extract_title_from_md(revised_md, Path(file.filename or "draft").stem)
    filename = f"{pipeline_module.safe_slug(title)}_revised.md"
    Path(filename).write_text(revised_md, encoding="utf-8")

    blog_id = save_blog(user.id, title=title, topic=instruction.strip(), content=revised_md, kind="revise")

    result = _result_from_md(revised_md, title)
    return {
        "job_id": create_completed_job(result, user_id=user.id),
        "result": result,
        "filename": filename,
        "blog_id": blog_id,
    }
