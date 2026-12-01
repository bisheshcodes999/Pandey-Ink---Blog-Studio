# PandeyInk evals

Scores the two LLM-backed jobs the app does: `revise_draft()` (tone/edit
on an uploaded blog) and `run_pipeline()` (full topic-to-blog generation).

## Setup

Run from the project root, in the same environment you already run the app in:

```
pip install -r requirements.txt   # if not already installed
```

Needs a working model behind `backend.llm_client.llm`:
- **Local dev (default):** Ollama running, with the model in `OLLAMA_MODEL`
  (`backend/config.py`, default `qwen3:8b`) pulled.
- **Hosted:** set `LLM_PROVIDER=hosted` and `HOSTED_API_KEY` in `.env`
  (defaults to DeepSeek's API; see `backend/config.py`).

## Run

```
python -m evals.run_evals --suite revise
python -m evals.run_evals --suite generation
python -m evals.run_evals --suite all
```

`--dry-run` skips every LLM call and writes placeholder rows instead --
useful for confirming the harness itself runs cleanly before spending
real model calls/time.

## Output

Each run writes to `evals/results/`:
- `eval_results_<suite>_<timestamp>.csv` -- one row per test case, every metric
- `eval_summary_<suite>_<timestamp>.md` -- verdict counts + average scores

## What's scored

**Deterministic (`checks.py`, no LLM call):**
non-empty output, no leftover meta-commentary ("Here's the revised
draft:" etc.), headings preserved unless the instruction asked for new
ones, word-count ratio (revise) / word-count vs. target range
(generation).

**LLM-as-judge (`judge.py`, 1-5 each + pass/borderline/fail verdict):**
- Revise cases: `tone_match`, `instruction_compliance`, `meaning_preserved`, `formatting_preserved`
- Generation cases: `topic_relevance`, `coherence`, `tone_audience_fit`, `structural_quality`

The judge reuses whatever model the app itself is configured to run on
(`backend.llm_client.llm`) -- same model grading its own output is a real
limitation. For anything higher-stakes than a smoke test, point
`HOSTED_MODEL` at a different (ideally stronger) model than whatever
generated the drafts before judging.

## Test data

`dataset.py` has 7 revise cases (tone shifts, audience rewrites,
scoped edits like "shorten the intro only") against 3 seed drafts in
different starting tones, and 3 generation cases (explainer/beginner,
tutorial/practitioner, comparison/casual) using the "short" length
preset with images off, to keep a full run fast. Add cases directly in
`dataset.py` -- each one is a plain dict, no schema migration needed.
