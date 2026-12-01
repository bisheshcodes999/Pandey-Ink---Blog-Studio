"""Drives the compiled LangGraph pipeline (bwa_backend.app) and reports
progress via plain callbacks - no Streamlit, no HTML, no styling here.

Same run/streaming/timing logic that used to live inline in
bwa_frontend.py (stream_graph, _node_name_from_update, _merge_state,
run_pipeline), pulled out so the UI layer just decides how to *show*
progress without needing to know about CSS classes or widgets. Also
exposes regenerate_section() and splice_section() for the "regenerate
this section" UI action, and a live token-delta callback (on_token) for
the streaming draft preview.
"""
from __future__ import annotations

import json
import re
import time
import zipfile
from datetime import date
from io import BytesIO
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

from bwa_backend import app as blog_graph
from bwa_backend import draft_app, planning_app
from bwa_backend import regenerate_section as _regenerate_section
from bwa_backend import revise_draft as _revise_draft
from backend.config import MAX_RUNS_PER_DAY, RUN_QUOTA_FILE
from backend.reducer.post_formatting import build_cost_badge, format_duration, insert_after_title
from backend.schemas import Plan


class RunQuotaExceeded(Exception):
    """Raised by _check_and_record_run() once MAX_RUNS_PER_DAY is hit.

    A distinct exception (rather than a plain RuntimeError) so
    bwa_frontend.py can show "you've hit today's demo limit" instead of
    the generic "Ollama isn't running" message its other except blocks
    show for every other failure.
    """


def _check_and_record_run() -> None:
    """Soft daily cap on full pipeline runs, for a public deployment
    with no other rate limiting in front of it. MAX_RUNS_PER_DAY=0 (the
    local-dev default) skips this entirely.

    This is a courtesy limit, not the real safety net -- it's a plain
    JSON file on disk, which most free hosting tiers wipe on every
    redeploy/restart, so a determined visitor could reset it by
    accident. The actual backstop against a runaway bill is the hard
    spend cap set on the hosted model provider's own dashboard; this
    just keeps a normal demo visitor from casually triggering 50 runs
    in an afternoon.
    """
    if MAX_RUNS_PER_DAY <= 0:
        return

    today = date.today().isoformat()
    quota_path = Path(RUN_QUOTA_FILE)

    try:
        data = json.loads(quota_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        data = {}

    if data.get("date") != today:
        data = {"date": today, "count": 0}

    if data["count"] >= MAX_RUNS_PER_DAY:
        raise RunQuotaExceeded(
            f"This demo is capped at {MAX_RUNS_PER_DAY} generations per day to keep "
            f"hosting costs predictable. Please try again tomorrow."
        )

    data["count"] += 1
    quota_path.write_text(json.dumps(data), encoding="utf-8")

# ------------------------------------------------------------------
# File helpers (slugs, zip bundles)
# ------------------------------------------------------------------


def safe_slug(title: str) -> str:
    slug = title.strip().lower()
    slug = re.sub(r"[^a-z0-9 _-]+", "", slug)
    slug = re.sub(r"\s+", "_", slug).strip("_")
    return slug or "blog"


def bundle_zip(md_text: str, md_filename: str, images_dir: Path) -> bytes:
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(md_filename, md_text.encode("utf-8"))
        if images_dir.is_dir():
            for path in images_dir.rglob("*"):
                if path.is_file():
                    zf.write(path, arcname=str(path))
    return buf.getvalue()


def images_zip(images_dir: Path) -> Optional[bytes]:
    if not images_dir.is_dir():
        return None
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in images_dir.rglob("*"):
            if path.is_file():
                zf.write(path, arcname=str(path))
    return buf.getvalue()


# ------------------------------------------------------------------
# Graph execution + timing
# ------------------------------------------------------------------
def stream_graph(inputs: Dict[str, Any], graph: Optional[Any] = None) -> Iterator[Tuple[str, Any]]:
    """Streams graph progress, trying the mode that also carries live
    per-token "custom" events (see backend/nodes/worker.py) first, then
    falling back in order to: plain single-mode streaming (older
    LangGraph versions without multi-mode/custom streams), then a
    single blocking invoke.

    `graph` defaults to the full one-shot pipeline (bwa_backend.app),
    but plan_outline()/generate_from_plan() below pass planning_app/
    draft_app instead, for the two-phase interactive-outline flow.

    Yields ("updates" | "values" | "custom" | "final", payload).

    The graph runs exactly once. The final state comes from the last
    full-state "values" snapshot of that same run (which applies the
    state reducers, e.g. operator.add on `sections`), never from a
    second graph.invoke() -- that used to re-run the whole pipeline
    (every LLM call and image) just to read the result. If a mode only
    yields "updates", "final" is None and run_pipeline() falls back to
    its own merged state.

    A fallback to the next mode only happens when a mode fails before
    yielding anything (i.e. it's unsupported). A failure mid-run is a
    real error and is raised, not silently retried from scratch.
    """
    graph = blog_graph if graph is None else graph

    attempts = (
        ["updates", "values", "custom"],
        ["updates", "custom"],
        ["updates", "values"],
        "updates",
        "values",
    )
    for stream_mode in attempts:
        multi = isinstance(stream_mode, list)
        last_values: Optional[Dict[str, Any]] = None
        started = False
        try:
            for item in graph.stream(inputs, stream_mode=stream_mode):
                mode, payload = item if multi else (stream_mode, item)
                started = True
                if mode == "values":
                    # Full-state snapshot: keep for "final", don't forward
                    # (callers drive progress off "updates").
                    last_values = payload
                    if stream_mode == "values":
                        yield (mode, payload)
                    continue
                yield (mode, payload)
        except Exception:
            if started:
                raise
            continue
        yield ("final", last_values)
        return

    # Nothing streamed at all -- run once, blocking.
    yield ("final", graph.invoke(inputs))


def _node_name_from_update(payload: Any) -> Optional[str]:
    if isinstance(payload, dict) and len(payload) == 1:
        (key, value), = payload.items()
        if isinstance(value, dict):
            return key
    return None


def _merge_state(current: Dict[str, Any], payload: Any) -> Dict[str, Any]:
    if isinstance(payload, dict):
        node_name = _node_name_from_update(payload)
        current.update(payload[node_name] if node_name else payload)
    return current


OnStep = Callable[[str, float], None]
OnTick = Callable[[List[str], Dict[str, Dict[str, float]]], None]
OnToken = Callable[[dict], None]
OnState = Callable[[Dict[str, Any]], None]


def run_pipeline(
    inputs: Dict[str, Any],
    on_step: Optional[OnStep] = None,
    on_tick: Optional[OnTick] = None,
    on_token: Optional[OnToken] = None,
    graph: Optional[Any] = None,
    on_state: Optional[OnState] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Drives the graph, firing callbacks as nodes complete, returns
    (final_state, timing_summary).

    `graph` defaults to the full one-shot pipeline; pass planning_app
    or draft_app (via plan_outline()/generate_from_plan() below) to run
    just one half of it.

    on_step(node_name, elapsed_seconds) fires once per completed node
    (status log line). on_tick(order, timings) fires after every state
    update (re-renders the live progress view). on_token(event) fires
    for each live section-drafting delta ({"type": "section_delta",
    "task_id": ..., "delta": ...}) while a worker streams its section -
    if the installed LangGraph/model don't support that, it just never
    fires and everything else works the same. on_state(current_state)
    fires after every merged state update with the accumulated state so
    far (lets a UI show research sources / the plan as soon as they
    exist, before the run finishes). All callbacks are optional.

    Timing is wall-clock time between one node finishing and the next,
    off the same event stream the tracker renders from. It's an
    approximation for parallel branches (multiple worker calls firing
    at once all get lumped into "worker"), but gives a real sense of
    where the run's time actually goes.

    Every real entry point (plan_outline, generate_from_plan, and a
    direct one-shot call) funnels through here, which makes this the
    one place _check_and_record_run()'s daily quota needs to be
    enforced rather than duplicating the check at each call site.
    """
    _check_and_record_run()

    current_state: Dict[str, Any] = {}
    timings: Dict[str, Dict[str, float]] = {}
    order: List[str] = []

    run_start = time.monotonic()
    last_tick = run_start
    final_state: Dict[str, Any] = {}

    for kind, payload in stream_graph(inputs, graph=graph):
        if kind == "final":
            final_state = payload
            continue

        if kind == "custom":
            if on_token:
                on_token(payload)
            continue

        node_name = _node_name_from_update(payload)
        now = time.monotonic()
        elapsed = now - last_tick
        last_tick = now

        if node_name:
            if node_name not in timings:
                timings[node_name] = {"count": 0, "total": 0.0}
                order.append(node_name)
            timings[node_name]["count"] += 1
            timings[node_name]["total"] += elapsed
            if on_step:
                on_step(node_name, elapsed)

        current_state = _merge_state(current_state, payload)
        if on_state:
            on_state(current_state)
        if on_tick:
            on_tick(order, timings)

    total_seconds = time.monotonic() - run_start
    if on_tick:
        on_tick(order, timings)

    if not final_state:
        final_state = current_state

    summary = {
        "total_seconds": total_seconds,
        "by_node": timings,
        "order": order,
    }
    return final_state, summary


# ------------------------------------------------------------------
# Two-phase run: plan the outline, let the user review/edit it, then
# draft the rest -- powers the "interactive outline editing" flow.
# ------------------------------------------------------------------
def plan_outline(
    inputs: Dict[str, Any],
    on_step: Optional[OnStep] = None,
    on_tick: Optional[OnTick] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Runs just router -> (research?) -> orchestrator (backend.graph's
    planning_app) and stops there -- no drafting, no images. Returns
    (state, timing_summary), same shape as run_pipeline(), so the UI
    can show the outline (and title options) for review before calling
    generate_from_plan() below to actually write the post."""
    return run_pipeline(inputs, on_step=on_step, on_tick=on_tick, graph=planning_app)


def generate_from_plan(
    state: Dict[str, Any],
    on_step: Optional[OnStep] = None,
    on_tick: Optional[OnTick] = None,
    on_token: Optional[OnToken] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Runs the back half of the pipeline (backend.graph's draft_app:
    fanout -> workers -> reducer) starting from a state that already
    has a `plan` in it -- typically plan_outline()'s output state, with
    the user's edited outline/title spliced back in via
    rebuild_plan_from_editor() first. Returns (final_state,
    timing_summary).

    fanout() (backend/nodes/orchestrator.py) reads state["plan"] via
    attribute access (state["plan"].tasks) since that's how it's
    always been typed in State -- but rebuild_plan_from_editor()
    returns a plain dict (it doesn't import backend.schemas at all, on
    purpose, to stay a simple pure function). So this converts it back
    to a real Plan object here, once, right before the graph actually
    runs, rather than requiring every caller to remember to."""
    if isinstance(state.get("plan"), dict):
        state = {**state, "plan": Plan(**state["plan"])}
    return run_pipeline(state, on_step=on_step, on_tick=on_tick, on_token=on_token, graph=draft_app)


def combine_timings(first: Dict[str, Any], second: Dict[str, Any]) -> Dict[str, Any]:
    """Merges the two run_pipeline() timing summaries from the
    plan_outline() + generate_from_plan() two-phase flow into one, for
    display in the Performance tab exactly like a single-phase run
    would show. Safe to just concatenate rather than really merge --
    the node names in each phase never overlap (router/research/
    orchestrator vs worker/reducer)."""
    return {
        "total_seconds": first.get("total_seconds", 0.0) + second.get("total_seconds", 0.0),
        "by_node": {**first.get("by_node", {}), **second.get("by_node", {})},
        "order": list(first.get("order", [])) + list(second.get("order", [])),
    }


def rebuild_plan_from_editor(
    plan_dict: Dict[str, Any],
    edited_rows: List[Dict[str, Any]],
    selected_title: str,
) -> Dict[str, Any]:
    """Rebuilds a Plan dict from the outline editor's rows after the
    user has reviewed/edited them -- reuses each row's original
    bullets/tags/research-citation-code flags when it matches an
    existing task (looked up by the row's "original_id"), and falls
    back to simple defaults for a brand-new row the user typed in from
    scratch (there's no LLM-authored detail for it yet).

    Row order in `edited_rows` becomes the new section order regardless
    of what order the original outline had -- ids get reassigned 1..N
    in that order so fanout() and image placement (both keyed on
    Task.id) stay consistent no matter how much reordering happened.

    Raises ValueError if every row ended up blank/removed -- callers
    should catch this and ask the user to keep at least one section.
    """
    original_tasks = {t.get("id"): t for t in plan_dict.get("tasks", [])}

    new_tasks: List[Dict[str, Any]] = []
    for position, row in enumerate(edited_rows, start=1):
        title = str(row.get("title") or "").strip()
        if not title:
            continue  # blank/deleted row -- just drop it

        original = original_tasks.get(row.get("original_id"))

        goal = str(row.get("goal") or "").strip()
        if not goal:
            goal = original["goal"] if original else title

        try:
            target_words = int(row.get("target_words") or 0)
        except (TypeError, ValueError):
            target_words = 0
        if target_words <= 0:
            target_words = original["target_words"] if original else 250

        if original:
            bullets = original["bullets"]
            tags = original.get("tags", [])
            requires_research = original.get("requires_research", False)
            requires_citations = original.get("requires_citations", False)
            requires_code = original.get("requires_code", False)
        else:
            # A row the user added from scratch has no LLM-authored
            # bullets -- Task.bullets requires >=3 entries, so give the
            # worker something usable (the goal, restated) rather than
            # leaving it empty.
            bullets = [goal, goal, goal]
            tags = []
            requires_research = False
            requires_citations = False
            requires_code = False

        new_tasks.append(
            {
                "id": position,
                "title": title,
                "goal": goal,
                "bullets": bullets,
                "target_words": max(50, target_words),
                "tags": tags,
                "requires_research": requires_research,
                "requires_citations": requires_citations,
                "requires_code": requires_code,
            }
        )

    if not new_tasks:
        raise ValueError("The outline needs at least one section.")

    updated_plan = dict(plan_dict)
    updated_plan["tasks"] = new_tasks
    if selected_title and selected_title.strip():
        updated_plan["blog_title"] = selected_title.strip()
    return updated_plan


def add_cost_badge(final_md: str, total_seconds: float, *, images_used: bool = False) -> str:
    """Splices the $0-cost/runtime badge under the post's title (see
    backend/reducer/post_formatting.py for the pure logic). Only ever
    called for a post generated in this session -- same rule the
    Performance tab's timing telemetry already follows -- and baked
    into `final` before that gets stored in session state, so it
    travels with every download (Markdown/Word/bundle) too, not just
    the live view."""
    if not final_md.strip():
        return final_md
    return insert_after_title(final_md, build_cost_badge(total_seconds, images_used=images_used))


# ------------------------------------------------------------------
# Per-section regenerate
# ------------------------------------------------------------------
_SECTION_SPLIT_RE = re.compile(r"(?=^## )", re.MULTILINE)


def regenerate_section(
    *,
    task: dict,
    topic: str,
    mode: str,
    as_of: str,
    recency_days: int,
    plan: dict,
    evidence: list,
    language: str = "",
) -> str:
    """Re-drafts one section - thin wrapper around the backend's own
    regenerate_section, kept here so the frontend only ever imports
    from pipeline, never bwa_backend, directly."""
    return _regenerate_section(
        task=task,
        topic=topic,
        mode=mode,
        as_of=as_of,
        recency_days=recency_days,
        plan=plan,
        evidence=evidence,
        language=language,
    )


def splice_section(full_md: str, section_index: int, new_section_md: str) -> str:
    """Replaces the Nth (0-indexed) level-2 ("## ") section in full_md
    with new_section_md, leaving the title and every other section
    untouched.

    Used after regenerate_section() to drop a redrafted section back
    into the post without disturbing anything else (other sections'
    text, already-placed images, etc). If section_index can't be found
    (unexpected structure), just returns full_md unchanged instead of
    guessing.
    """
    parts = _SECTION_SPLIT_RE.split(
        full_md)  # parts[0] is the '# Title' preamble
    target = section_index + 1
    if target >= len(parts):
        return full_md
    parts[target] = new_section_md.strip() + "\n\n"
    return "".join(parts)


# ------------------------------------------------------------------
# Revise an imported draft
# ------------------------------------------------------------------
def revise_draft(draft_md: str, instruction: str) -> str:
    """Thin wrapper around the backend's own revise_draft, kept here so
    the frontend only ever imports from pipeline, never bwa_backend,
    directly. Used by the "Revise a draft" sidebar action."""
    return _revise_draft(draft_md, instruction)
