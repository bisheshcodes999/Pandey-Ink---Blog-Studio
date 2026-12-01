"""POST /api/generate/start, GET /api/generate/{job_id}/stream, and
GET /api/generate/{job_id}/result -- the "Generate blog" one-shot flow
(bwa_frontend.py's `sidebar_state.generate_now_clicked` branch).

The two-phase "Plan outline" -> review/edit -> "Generate full post"
flow is a later phase; this covers the direct one-shot path only.
"""
from __future__ import annotations

import json
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from api.auth import current_user
from api.job_manager import get_job, start_generate_job
from api.models import User
from api.schemas import GenerateRequest

router = APIRouter(prefix="/api/generate", tags=["generate"])


def _build_inputs(req: GenerateRequest) -> dict:
    """Same starting State dict shape as bwa_frontend.py's
    _build_pipeline_inputs() -- this is a new file, not an import from
    the Streamlit app, so the shape is kept in sync here by hand.
    Any drift would show up immediately as a KeyError from
    pipeline.run_pipeline()/backend's LangGraph nodes, not silently."""
    return {
        "topic": req.topic.strip(),
        "desired_length": req.length,
        "desired_sections": req.sections,
        "desired_tone": req.tone,
        "desired_language": req.language,
        "desired_audience": req.audience,
        "desired_blog_kind": req.blog_kind,
        "citation_mode": req.citation_mode,
        "include_images": req.include_images,
        "image_style": req.image_style,
        "mode": "",
        "needs_research": False,
        "queries": [],
        "evidence": [],
        "plan": None,
        "as_of": req.as_of or date.today().isoformat(),
        "recency_days": 7,
        "sections": [],
        "merged_md": "",
        "fact_check_findings": [],
        "critic_findings": [],
        "image_specs": [],
        "final": "",
        "repurposed_content": None,
    }


@router.post("/start")
def start_generate(req: GenerateRequest, user: User = Depends(current_user)):
    if not req.topic.strip():
        raise HTTPException(400, "Enter a topic before generating.")
    job_id = start_generate_job(_build_inputs(req), user_id=user.id)
    return {"job_id": job_id}


@router.get("/{job_id}/stream")
def stream_generate(job_id: str, user: User = Depends(current_user)):
    job = get_job(job_id, user.id)
    if job is None:
        raise HTTPException(404, "Unknown job id.")

    def event_source():
        # One consumer per job, matching this app's single-user, one-
        # run-at-a-time design (same spirit as the Streamlit version,
        # which only ever has one run in flight per session). Blocks on
        # queue.get() between events; the generator ends right after
        # the terminal "done"/"error" event so the HTTP response closes
        # cleanly instead of hanging open.
        while True:
            event = job.events.get()
            yield f"data: {json.dumps(event)}\n\n"
            if event["type"] in ("done", "error"):
                break

    return StreamingResponse(
        event_source(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/{job_id}/result")
def get_result(job_id: str, user: User = Depends(current_user)):
    """Fetches the current/final state without re-subscribing to the
    stream -- used on page reload, or if the SSE connection dropped
    after the job already reached a terminal state."""
    job = get_job(job_id, user.id)
    if job is None:
        raise HTTPException(404, "Unknown job id.")
    return {
        "status": job.status,
        "result": job.result,
        "timing_summary": job.timing_summary,
        "error": job.error,
        "blog_id": job.blog_id,
    }
