"""Eval harness entry point.

Run from the project root (same place you'd run `streamlit run
bwa_frontend.py` from), so `pipeline` and `backend` import cleanly:

    python -m evals.run_evals --suite revise
    python -m evals.run_evals --suite generation
    python -m evals.run_evals --suite all
    python -m evals.run_evals --suite revise --dry-run   # no LLM calls, checks the harness itself

Needs a working model behind backend.llm_client.llm to do anything real
-- either a local Ollama server running the model in OLLAMA_MODEL
(backend/config.py), or LLM_PROVIDER=hosted with HOSTED_API_KEY set in
.env. --dry-run skips all model calls (generation, revision, and
judging) and fabricates placeholder rows instead, just to prove the
runner/report code itself works end to end.

Writes two files per run into evals/results/:
  eval_results_<suite>_<timestamp>.csv       -- one row per case, every metric
  eval_summary_<suite>_<timestamp>.md        -- averages + pass rate, human-readable
"""
from __future__ import annotations
import argparse
import csv
import sys
import time
import traceback
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from evals.dataset import GENERATION_CASES, REVISE_CASES, SEED_DRAFTS, build_generation_inputs
from evals import checks

RESULTS_DIR = Path(__file__).resolve().parent / "results"

# Matches backend/config.py's LENGTH_PRESETS["short"]["total_words"] --
# duplicated here rather than imported so this script doesn't need a
# working backend.config import (which pulls in dotenv/env state) just
# to run in --dry-run mode.
SHORT_TARGET_WORDS = (500, 900)


def _run_revise_suite(dry_run: bool) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []

    if not dry_run:
        from pipeline import revise_draft
        from evals.judge import judge_revise

    for case in REVISE_CASES:
        row: Dict[str, Any] = {"case_id": case["id"], "instruction": case["instruction"]}
        original_md = SEED_DRAFTS[case["seed_draft"]]
        t0 = time.monotonic()
        try:
            if dry_run:
                row.update({"status": "dry_run", "elapsed_seconds": 0.0})
                rows.append(row)
                continue

            revised_md = revise_draft(original_md, case["instruction"])
            elapsed = time.monotonic() - t0

            structural = checks.check_revise_case(
                original_md=original_md,
                revised_md=revised_md,
                instruction=case["instruction"],
                expects_structure_change=case["expects_structure_change"],
            )
            score = judge_revise(original_md=original_md, instruction=case["instruction"], revised_md=revised_md)

            row.update(structural)
            row.update(score.model_dump())
            row["elapsed_seconds"] = round(elapsed, 1)
            row["status"] = "ok"
        except Exception as exc:  # noqa: BLE001 - want every case to run even if one blows up
            row["status"] = "error"
            row["error"] = f"{type(exc).__name__}: {exc}"
            print(f"[revise:{case['id']}] FAILED: {exc}", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
        rows.append(row)
    return rows


def _run_generation_suite(dry_run: bool) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []

    if not dry_run:
        from pipeline import run_pipeline
        from evals.judge import judge_generation

    as_of_iso = date.today().isoformat()

    for case in GENERATION_CASES:
        row: Dict[str, Any] = {"case_id": case["id"], "topic": case["topic"], "tone": case["tone"], "audience": case["audience"]}
        t0 = time.monotonic()
        try:
            if dry_run:
                row.update({"status": "dry_run", "elapsed_seconds": 0.0})
                rows.append(row)
                continue

            inputs = build_generation_inputs(case, as_of_iso=as_of_iso)
            final_state, _timing = run_pipeline(inputs)
            final_md = final_state.get("final") or final_state.get("merged_md", "")
            elapsed = time.monotonic() - t0

            structural = checks.check_generation_case(final_md=final_md, target_word_range=SHORT_TARGET_WORDS)
            score = judge_generation(topic=case["topic"], tone=case["tone"], audience=case["audience"], final_md=final_md)

            row.update(structural)
            row.update(score.model_dump())
            row["critic_findings_count"] = len(final_state.get("critic_findings") or [])
            row["fact_check_findings_count"] = len(final_state.get("fact_check_findings") or [])
            row["elapsed_seconds"] = round(elapsed, 1)
            row["status"] = "ok"
        except Exception as exc:  # noqa: BLE001
            row["status"] = "error"
            row["error"] = f"{type(exc).__name__}: {exc}"
            print(f"[generation:{case['id']}] FAILED: {exc}", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
        rows.append(row)
    return rows


def _write_csv(rows: List[Dict[str, Any]], path: Path) -> None:
    if not rows:
        return
    fieldnames: List[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _numeric_avg(rows: List[Dict[str, Any]], key: str) -> float | None:
    values = [row[key] for row in rows if isinstance(row.get(key), (int, float))]
    return round(sum(values) / len(values), 2) if values else None


def _write_summary(rows: List[Dict[str, Any]], suite: str, path: Path, score_keys: List[str]) -> None:
    ok_rows = [r for r in rows if r.get("status") == "ok"]
    error_rows = [r for r in rows if r.get("status") == "error"]
    verdict_counts: Dict[str, int] = {}
    for r in ok_rows:
        v = r.get("verdict", "n/a")
        verdict_counts[v] = verdict_counts.get(v, 0) + 1

    lines = [f"# Eval summary -- {suite}", "", f"Run at: {datetime.now().isoformat(timespec='seconds')}", "",
              f"Cases: {len(rows)} total, {len(ok_rows)} scored, {len(error_rows)} errored", ""]

    if verdict_counts:
        lines.append("## Verdicts")
        lines.append("")
        for v in ("pass", "borderline", "fail", "n/a"):
            if v in verdict_counts:
                lines.append(f"- {v}: {verdict_counts[v]}")
        lines.append("")

    if ok_rows:
        lines.append("## Average scores (1-5)")
        lines.append("")
        for key in score_keys:
            avg = _numeric_avg(ok_rows, key)
            if avg is not None:
                lines.append(f"- {key}: {avg}")
        lines.append("")

    if error_rows:
        lines.append("## Errors")
        lines.append("")
        for r in error_rows:
            lines.append(f"- {r.get('case_id')}: {r.get('error')}")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


REVISE_SCORE_KEYS = ["tone_match", "instruction_compliance", "meaning_preserved", "formatting_preserved"]
GENERATION_SCORE_KEYS = ["topic_relevance", "coherence", "tone_audience_fit", "structural_quality"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run PandeyInk evals.")
    parser.add_argument("--suite", choices=["revise", "generation", "all"], default="all")
    parser.add_argument("--dry-run", action="store_true", help="Skip all LLM calls; just exercises the runner/report code.")
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    suites = ["revise", "generation"] if args.suite == "all" else [args.suite]

    for suite in suites:
        print(f"\n=== Running suite: {suite} (dry_run={args.dry_run}) ===")
        if suite == "revise":
            rows = _run_revise_suite(args.dry_run)
            score_keys = REVISE_SCORE_KEYS
        else:
            rows = _run_generation_suite(args.dry_run)
            score_keys = GENERATION_SCORE_KEYS

        csv_path = RESULTS_DIR / f"eval_results_{suite}_{timestamp}.csv"
        summary_path = RESULTS_DIR / f"eval_summary_{suite}_{timestamp}.md"
        _write_csv(rows, csv_path)
        if not args.dry_run:
            _write_summary(rows, suite, summary_path, score_keys)
            print(summary_path.read_text(encoding="utf-8"))
        print(f"Wrote {csv_path}")


if __name__ == "__main__":
    main()
