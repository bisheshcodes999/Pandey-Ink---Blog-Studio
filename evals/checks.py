"""Deterministic (no-LLM) checks.

Cheap, exact, and deterministic on purpose -- these catch failure
modes an LLM judge is bad at noticing reliably (leftover meta-
commentary, headings silently dropped) or that don't need a judge at
all (word count). Run alongside judge.py's LLM-as-judge scores, not
instead of them.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

_HEADING_RE = re.compile(r"^#{1,6}\s+.*$", re.MULTILINE)

# Phrases a model sometimes prepends/appends despite revise.py's
# REVISE_SYSTEM explicitly saying "don't add commentary about what you
# changed -- just the edited post itself." Catches the most common
# leak patterns without being so broad it flags legitimate post content.
_META_COMMENTARY_PATTERNS = [
    r"^here'?s (the|your) (revised|updated|edited)",
    r"^sure[,!]",
    r"^i('ve| have) (revised|updated|changed|made)",
    r"^certainly[,!]",
    r"below is the (revised|updated|edited)",
    r"let me know if you('d| would)",
    r"^\*\*revised draft\*\*",
]
_META_COMMENTARY_RE = re.compile("|".join(_META_COMMENTARY_PATTERNS), re.IGNORECASE | re.MULTILINE)

# Fenced code blocks (``` ... ```), across languages/no-language-tag.
# DOTALL so `.` crosses the newlines inside the block.
_CODE_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)


def word_count(md: str) -> int:
    return len(md.split())


def headings(md: str) -> List[str]:
    return [line.strip() for line in _HEADING_RE.findall(md)]


def code_blocks(md: str) -> List[str]:
    """Every fenced code block's exact text (fences included), in
    order. A tone/audience edit should never alter code -- comparing
    this list before/after is a hard check, not a judge's read."""
    return _CODE_BLOCK_RE.findall(md)


def check_revise_case(
    *,
    original_md: str,
    revised_md: str,
    instruction: str,
    expects_structure_change: bool,
) -> Dict[str, Any]:
    """Structural checks for one revise_draft() case. Returns a flat
    dict of pass/fail booleans plus the raw numbers a human would want
    to see next to them -- easy to dump straight into a CSV row."""
    orig_headings = headings(original_md)
    new_headings = headings(revised_md)
    orig_wc = word_count(original_md)
    new_wc = word_count(revised_md)

    meta_leak = bool(_META_COMMENTARY_RE.search(revised_md.strip()[:300]))
    non_empty_output = bool(revised_md.strip())

    headings_unchanged = orig_headings == new_headings
    structure_ok = headings_unchanged or expects_structure_change

    # A revision that's suspiciously close to a full rewrite (< 20% of
    # original word count survives, roughly) is worth flagging even
    # without a judge -- revise_draft() is meant to be a targeted edit,
    # not a rewrite from scratch.
    wc_ratio = (new_wc / orig_wc) if orig_wc else 0.0

    orig_code = code_blocks(original_md)
    new_code = code_blocks(revised_md)
    # Only meaningful when the original actually had code -- True by
    # default for drafts with none, so it doesn't drag down cases that
    # were never testing this in the first place.
    code_blocks_preserved = (orig_code == new_code) if orig_code else True

    return {
        "non_empty_output": non_empty_output,
        "no_meta_commentary_leak": not meta_leak,
        "headings_unchanged": headings_unchanged,
        "structure_check_passed": structure_ok,
        "orig_word_count": orig_wc,
        "revised_word_count": new_wc,
        "word_count_ratio": round(wc_ratio, 2),
        "orig_heading_count": len(orig_headings),
        "revised_heading_count": len(new_headings),
        "orig_code_block_count": len(orig_code),
        "code_blocks_preserved": code_blocks_preserved,
    }


def check_generation_case(*, final_md: str, target_word_range: tuple[int, int]) -> Dict[str, Any]:
    """Structural checks for one full-generation case. target_word_range
    should come from backend/config.py's LENGTH_PRESETS for whatever
    desired_length the case used (dataset.py's GENERATION_CASES all use
    "short" -> (500, 900))."""
    wc = word_count(final_md)
    lo, hi = target_word_range
    # Give it slack either side -- these are soft targets the model is
    # asked for, not a hard contract, so flag only a real miss.
    within_target = (lo * 0.6) <= wc <= (hi * 1.6)

    has_title = bool(re.match(r"^#\s+\S", final_md.strip()))
    section_headings = [h for h in headings(final_md) if h.startswith("## ")]

    return {
        "non_empty_output": bool(final_md.strip()),
        "has_title": has_title,
        "word_count": wc,
        "within_target_word_range": within_target,
        "target_word_range": f"{lo}-{hi}",
        "section_count": len(section_headings),
    }
