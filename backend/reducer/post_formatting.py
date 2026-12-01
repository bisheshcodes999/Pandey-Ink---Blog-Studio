"""Pure string-manipulation helpers for post-level metadata (the cost/
runtime badge, headline splicing) - no LLM calls, no heavy deps. Same
pattern as image_placement.py: kept separate and dependency-free so
it's unit-testable on its own (see tests/test_post_formatting.py).
"""
from __future__ import annotations

import re

_TITLE_RE = re.compile(r"^#[ \t]+.*$", re.MULTILINE)


def format_duration(total_seconds: float) -> str:
    """Formats a run's wall-clock time as "3m 42s" (or just "48s" under
    a minute). Negative/garbage input floors to 0s instead of raising --
    this only ever feeds a cosmetic badge, never a calculation."""
    whole = max(0, int(round(total_seconds)))
    minutes, seconds = divmod(whole, 60)
    if minutes:
        return f"{minutes}m {seconds}s"
    return f"{seconds}s"


def build_cost_badge(total_seconds: float, *, images_used: bool = False) -> str:
    """Builds the Markdown blockquote line spliced right under the
    post's title stating the run cost $0 in API billing and ran fully
    locally -- makes the free/local differentiator visible on the post
    itself (and in every export -- Markdown, Word, bundle) instead of
    something that only lives in a README someone has to go read."""
    duration = format_duration(total_seconds)
    tools = "Ollama + local Stable Diffusion" if images_used else "Ollama"
    return f"> ⚡ **$0.00 API cost** — generated entirely locally via {tools} in {duration}."


def insert_after_title(md: str, block: str) -> str:
    """Inserts `block` right after the document's H1 title line (the
    first line starting with a single "# ", not "## " -- merge_content
    in backend/reducer/merge.py always writes the post as "# <title>"
    followed by the body). Falls back to prepending at the very top if
    no H1 is found, so the badge still shows up somewhere rather than
    silently getting dropped."""
    match = _TITLE_RE.search(md)
    if match is None:
        return block + "\n\n" + md
    insert_at = match.end()
    return md[:insert_at] + "\n\n" + block + md[insert_at:]
