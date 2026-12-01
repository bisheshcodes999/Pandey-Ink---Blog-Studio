"""Thin wrapper around ui/blog_viewer.py's pure HTML-building function.

to_article_html() has zero Streamlit dependency -- only render_article()
(which calls st.markdown()) does. Importing to_article_html() directly
here means the API returns byte-for-byte the same article HTML
(headings, code blocks, local-image base64 inlining, failed-image
callouts, evidence-linked citation markers + References list) as the
Streamlit app always has, with no logic duplicated or reimplemented in
JavaScript.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ui.blog_viewer import to_article_html as _to_article_html


def render_article_html(md: str, evidence: Optional[List[Dict[str, Any]]] = None) -> str:
    """Same signature/behavior as ui.blog_viewer.to_article_html() --
    re-exported under this package so callers only ever import from
    api.rendering, not reach into ui/ directly."""
    if not md.strip():
        return ""
    return _to_article_html(md, evidence or [])
