"""Pydantic request models for the API layer.

Separate from backend/schemas.py on purpose -- those are the pipeline's
internal LLM-structured-output contracts; these are the HTTP request
shapes the React frontend sends. Keeping them apart means a frontend
API tweak never risks touching what the LLM calls are validated
against.
"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    """Body for POST /api/generate/start -- one-shot "Generate blog"
    (router -> research? -> orchestrator -> workers -> reducer in a
    single run), mirroring bwa_frontend.py's sidebar controls exactly."""

    topic: str
    length: str = "medium"           # short | medium | long (backend/config.py LENGTH_PRESETS keys)
    sections: int = Field(0, ge=0, le=10)  # 0 = auto; 2-10 pins the exact section count
    tone: str = ""                    # "" = auto; see ui/sidebar.py _TONE_OPTIONS values
    language: str = "english"         # english | nepali
    audience: str = ""                # "" | beginners | practitioners | executives | students
    blog_kind: str = ""               # "" | explainer | tutorial | comparison | news_roundup | system_design
    citation_mode: str = "auto"       # auto | always | never
    include_images: bool = True
    image_style: str = ""             # "" | diagram | flat | sketch | photorealistic
    as_of: Optional[str] = None       # ISO "YYYY-MM-DD"; defaults to today if omitted


class ReviseRequest(BaseModel):
    """Body for POST /api/revise -- "Revise a draft" flow. The draft
    text itself is uploaded separately as a file (see routes_revise.py);
    this only carries the instruction. Kept as its own model instead of
    reusing GenerateRequest since the two flows share almost no fields."""

    instruction: str
