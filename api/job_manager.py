"""In-memory job manager bridging pipeline.py's callback-based
run_pipeline() to an HTTP/SSE-friendly job model.

New file -- doesn't touch pipeline.py, bwa_backend.py, or anything in
backend/. pipeline.run_pipeline() is synchronous and can block for
minutes on a real LLM run, so each job runs on its own background
thread; progress events get pushed onto a per-job queue.Queue that the
SSE endpoint (routes_generate.py) drains and forwards to the browser as
they happen.

Single-process, in-memory job store -- matches the existing app's own
single-user, single-machine, local-first design (same spirit as
pipeline.py's RUN_QUOTA_FILE being a plain JSON file, not a real
datastore). Not meant to survive a server restart or scale beyond one
worker process; if this ever needs to run behind multiple API workers,
swap this dict for something shared (Redis, a DB row) without changing
any route's contract.
"""
from __future__ import annotations

import queue
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import pipeline as pipeline_module

from api.blog_store import save_blog
from api.rendering import render_article_html


def _serialize_evidence(evidence: List[Any]) -> List[dict]:
    return [e.model_dump() if hasattr(e, "model_dump") else e for e in (evidence or [])]


def serialize_final_state(final_state: Dict[str, Any]) -> Dict[str, Any]:
    """Mirrors exactly what bwa_frontend.py does before rendering --
    `plan` is a Pydantic Plan object, `evidence` items are Pydantic
    EvidenceItem objects, neither JSON-serializable as-is. Also bakes
    in the rendered article_html so the frontend never needs its own
    Markdown/citation parser."""
    plan_obj = final_state.get("plan")
    if hasattr(plan_obj, "model_dump"):
        plan_dict = plan_obj.model_dump()
    elif isinstance(plan_obj, dict):
        plan_dict = plan_obj
    else:
        plan_dict = {}

    evidence = _serialize_evidence(final_state.get("evidence"))
    final_md = final_state.get("final") or ""

    return {
        "plan": plan_dict,
        "evidence": evidence,
        "image_specs": final_state.get("image_specs") or [],
        "final": final_md,
        "article_html": render_article_html(final_md, evidence),
        "mode": final_state.get("mode") or "",
        "topic": final_state.get("topic") or "",
        "as_of": final_state.get("as_of") or "",
        "recency_days": final_state.get("recency_days") or 7,
        "desired_language": final_state.get("desired_language") or "",
        "fact_check_findings": final_state.get("fact_check_findings") or [],
        "critic_findings": final_state.get("critic_findings") or [],
        "repurposed_content": final_state.get("repurposed_content"),
    }


@dataclass
class Job:
    id: str
    user_id: int  # owner; every lookup checks it (see get_job)
    status: str = "running"  # running | done | error
    events: "queue.Queue" = field(default_factory=queue.Queue)
    result: Optional[Dict[str, Any]] = None  # serialize_final_state() output, once done
    timing_summary: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    blog_id: Optional[int] = None  # row in the blogs table, once saved


_JOBS: Dict[str, Job] = {}
_LOCK = threading.Lock()


def get_job(job_id: str, user_id: int) -> Optional[Job]:
    """The job, only if it belongs to user_id. Someone else's job id
    looks exactly like an unknown one (None -> 404)."""
    job = _JOBS.get(job_id)
    if job is None or job.user_id != user_id:
        return None
    return job


def _run(job: Job, inputs: Dict[str, Any]) -> None:
    """Runs on a background thread. Every callback just enqueues a
    plain-dict event -- no Streamlit widgets, no direct HTTP writes --
    so this function has zero knowledge of SSE/HTTP and stays testable
    on its own."""

    def on_step(node_name: str, elapsed: float) -> None:
        job.events.put({"type": "step", "node": node_name, "elapsed": elapsed})

    def on_tick(order: List[str], timings: Dict[str, Dict[str, float]]) -> None:
        job.events.put({"type": "tick", "order": order, "timings": timings})

    def on_token(event: Dict[str, Any]) -> None:
        if event.get("type") != "section_delta":
            return
        job.events.put(
            {
                "type": "token",
                "task_id": event.get("task_id", 0),
                "delta": event.get("delta", ""),
            }
        )

    # Live "sources" / "plan" events so the UI can show research results
    # and the outline the moment they exist, not only once the run ends.
    # Only re-sent when something actually changed, to keep the stream lean.
    seen = {"evidence": 0, "plan": False}

    def on_state(state: Dict[str, Any]) -> None:
        evidence = state.get("evidence") or []
        if len(evidence) != seen["evidence"]:
            seen["evidence"] = len(evidence)
            job.events.put({"type": "sources", "evidence": _serialize_evidence(evidence)})
        plan_obj = state.get("plan")
        if plan_obj is not None and not seen["plan"]:
            seen["plan"] = True
            plan_dict = plan_obj.model_dump() if hasattr(plan_obj, "model_dump") else plan_obj
            if isinstance(plan_dict, dict):
                job.events.put({"type": "plan", "plan": plan_dict})

    try:
        final_state, timing_summary = pipeline_module.run_pipeline(
            inputs, on_step=on_step, on_tick=on_tick, on_token=on_token, on_state=on_state
        )
        final_state["final"] = pipeline_module.add_cost_badge(
            final_state.get("final", ""),
            timing_summary["total_seconds"],
            images_used=bool(final_state.get("image_specs")),
        )
        result = serialize_final_state(final_state)
        job.blog_id = save_blog(
            job.user_id,
            title=(result.get("plan") or {}).get("blog_title") or result.get("topic") or "Untitled post",
            topic=inputs.get("topic") or "",
            content=result.get("final") or "",
            kind="generate",
            sources=result.get("evidence"),
        )
        job.result = result
        job.timing_summary = timing_summary
        job.status = "done"
        job.events.put(
            {"type": "done", "result": result, "timing_summary": timing_summary, "blog_id": job.blog_id}
        )
    except pipeline_module.RunQuotaExceeded as exc:
        job.status = "error"
        job.error = str(exc)
        job.events.put({"type": "error", "message": str(exc), "kind": "quota"})
    except Exception as exc:  # noqa: BLE001 - surface every failure to the client, never crash the thread silently
        job.status = "error"
        job.error = (
            "The pipeline raised an error before finishing. This usually means Ollama "
            "isn't running, the configured model isn't pulled locally, or a research/"
            "image-generation call failed."
        )
        job.events.put(
            {"type": "error", "message": job.error, "detail": str(exc), "kind": "runtime"}
        )


def create_completed_job(result: Dict[str, Any], user_id: int) -> str:
    """Registers an already-finished result (a revised draft, a reopened
    saved post) as a job, so the same /api/generate/{job_id}/download/*
    endpoints work for it without any special-casing."""
    job_id = uuid.uuid4().hex
    job = Job(id=job_id, user_id=user_id, status="done", result=result)
    with _LOCK:
        _JOBS[job_id] = job
    return job_id


def start_generate_job(inputs: Dict[str, Any], user_id: int) -> str:
    job_id = uuid.uuid4().hex
    job = Job(id=job_id, user_id=user_id)
    with _LOCK:
        _JOBS[job_id] = job
    thread = threading.Thread(target=_run, args=(job, inputs), daemon=True)
    thread.start()
    return job_id
