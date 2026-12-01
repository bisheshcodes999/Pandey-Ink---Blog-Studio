"""Env vars + tunable constants for the backend.

Keeping these in one place so a value like "3 images max" or the image
model name only lives in one spot instead of being copy-pasted wherever
it's needed.
"""
from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

# ---- LLM ----
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b").strip()

# Speed settings for the local Ollama client (llm_client.py). Qwen3 is a
# "thinking" model: left on, it writes a long hidden chain of thought
# before every answer, which multiplies latency on every node (even the
# tiny router call). OLLAMA_REASONING=false turns that off; set it to
# "true" only if you want slower, more deliberate output.
OLLAMA_REASONING = os.getenv("OLLAMA_REASONING", "false").strip().lower() in ("1", "true", "yes")
# Context window in tokens. Bigger = more VRAM (can push a model off the
# GPU and onto the slow CPU path), smaller risks truncating long prompts
# (outline + evidence). 8192 covers this app's prompts comfortably.
OLLAMA_NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "8192") or "8192")
# How long Ollama keeps the model loaded after a call, so consecutive
# nodes/runs don't pay the model-load cost again.
OLLAMA_KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "30m").strip()

# LLM_PROVIDER: "ollama" (default -- local, free, what every dev machine
# runs) or "hosted" (an OpenAI-compatible hosted API, for when this app
# is actually deployed somewhere Ollama can't run). Same reasoning as
# KanunMitra's rag.py LLM_PROVIDER switch: a deployed box has no local
# GPU/RAM budget for a model server, so production points at a hosted
# provider instead, while local dev keeps using Ollama for free.
#
# HOSTED_BASE_URL/HOSTED_MODEL default to DeepSeek's API since it's
# currently one of the cheapest options that still handles structured
# output/function calling well (this app's nodes lean on
# with_structured_output() throughout) -- swap both for Groq, Together,
# Fireworks, or any other OpenAI-compatible endpoint without touching
# any node's code, since llm_client.py is the only place that reads
# these three.
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
HOSTED_MODEL = os.getenv("HOSTED_MODEL", "deepseek-chat")
HOSTED_BASE_URL = os.getenv("HOSTED_BASE_URL", "https://api.deepseek.com")
HOSTED_API_KEY = os.getenv("HOSTED_API_KEY")

# Soft usage cap for a public deployment -- 0 means unlimited (the local-
# dev default). This is a courtesy limit only; the real backstop against
# a runaway bill is the hard spend cap set on the hosted provider's own
# dashboard, which this app has no way to enforce from inside itself.
MAX_RUNS_PER_DAY = int(os.getenv("MAX_RUNS_PER_DAY", "0") or "0")
RUN_QUOTA_FILE = os.getenv("RUN_QUOTA_FILE", ".run_quota.json")

# ---- Research (Tavily) ----
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
MAX_RESEARCH_QUERIES = 10
MAX_RESULTS_PER_QUERY = 6
MAX_EVIDENCE_FOR_PLANNING_PROMPT = 16
MAX_EVIDENCE_FOR_WORKER_PROMPT = 20
MAX_EVIDENCE_FOR_FACT_CHECK = 20

# ---- Outline planning ----
# qwen3:8b doesn't always follow a numeric instruction like "5-9 tasks"
# in the orchestrator prompt, so orchestrator_node re-asks (up to
# MAX_PLAN_RETRIES times) instead of just accepting a 1-section outline.
# MIN_PLAN_TASKS is the fallback when no length preset matches (same as
# the "medium" preset below).
MIN_PLAN_TASKS = 5
MAX_PLAN_RETRIES = 2

# Length choice from the sidebar -> target word count + how many outline
# sections that should take. Keeps the outline sized to what was actually
# asked for instead of always aiming for "5-9 tasks" no matter the length.
LENGTH_PRESETS = {
    "short": {"total_words": (500, 900), "min_tasks": 3, "max_tasks": 4},
    "medium": {"total_words": (1000, 1800), "min_tasks": 5, "max_tasks": 7},
    "long": {"total_words": (2200, 3500), "min_tasks": 7, "max_tasks": 9},
}
DEFAULT_LENGTH = "medium"

# Optional "Sections" choice from the sidebar: an exact section count
# the user can pin instead of letting the model land anywhere in the
# length preset's min_tasks-max_tasks range. 0 = auto. Values outside
# this range are ignored (treated as auto). Each section's target_words
# is limited to roughly 120-550 (see schemas.Task), which these bounds
# keep the word totals reachable for.
MIN_SECTIONS_CHOICE = 2
MAX_SECTIONS_CHOICE = 10

RECENCY_DAYS_BY_MODE = {
    "open_book": 7,
    "hybrid": 45,
    "closed_book": 3650,
}

# Language choice from the sidebar -> the actual instruction dropped
# into the orchestrator/worker prompts. Keeping the instruction text
# here (not just "english"/"nepali") means the wording only needs
# tuning in one place if a model ever needs a stronger nudge to
# actually write in Devanagari instead of transliterating/reverting
# to English mid-draft.
LANGUAGE_OPTIONS = {
    "english": "English",
    "nepali": "Nepali - write in the Devanagari script (नेपाली), not romanized/transliterated Nepali.",
}
DEFAULT_LANGUAGE = "english"

# ---- Audience / structure / citations (sidebar quick controls) ----
# Same pattern as LANGUAGE_OPTIONS above: the sidebar only ever sends a
# short internal key ("beginners", "diagram", etc.), and the actual
# instruction text the model sees lives here in one place. Empty string
# key means "auto -- let the model decide", used when the user leaves
# a control on its default option.
AUDIENCE_OPTIONS = {
    "": "",
    "beginners": "complete beginners with little to no background in the topic",
    "practitioners": "practitioners/engineers who already work in this space day-to-day",
    "executives": "non-technical executives or decision-makers evaluating this at a high level",
    "students": "students learning this for the first time in a course-like setting",
}

# blog_kind values match Plan.blog_kind's Literal options in schemas.py
# exactly, so forcing plan.blog_kind = STRUCTURE_OPTIONS[key] is always
# a valid value -- no separate mapping/translation step needed.
STRUCTURE_OPTIONS = {
    "": "",
    "explainer": "explainer",
    "tutorial": "tutorial",
    "comparison": "comparison",
    "news_roundup": "news_roundup",
    "system_design": "system_design",
}

CITATION_MODES = {"auto", "always", "never"}
DEFAULT_CITATION_MODE = "auto"

IMAGE_STYLE_OPTIONS = {
    "": "",
    # "labeled boxes/arrows" used to be in here, but sd-turbo (2 inference
    # steps, guidance_scale 0.0 -- see LOCAL_IMAGE_STEPS below) cannot
    # render legible text/labels at all; asking for them just produces
    # garbled pseudo-text. Describes the same whiteboard/technical *feel*
    # without inviting the model to attempt anything readable.
    "diagram": "clean minimalist technical illustration style: simple abstract shapes and a single clear visual metaphor, minimal color, whiteboard-like, no readable text or labels",
    "flat": "flat vector illustration style, muted color palette, simple shapes, no text in the image",
    "sketch": "hand-drawn whiteboard sketch style, black ink linework on a white background, no readable text or labels",
    "photorealistic": "photorealistic, high detail, natural lighting",
}

# ---- Images (local Stable Diffusion via diffusers, CPU) ----
# Replaced the Google AI Studio path entirely - that one needed a
# billing-linked Google account to get real quota, and even then every
# call would've cost money. This runs fully offline instead: sd-turbo
# is a distilled model that only needs 1-4 inference steps, which is
# what makes CPU generation workable at all (a normal ~50-step SD model
# would take minutes per image on CPU). See backend/local_image_gen.py.
LOCAL_IMAGE_MODEL = os.getenv("LOCAL_IMAGE_MODEL", "stabilityai/sd-turbo").strip()
# 0 = auto: 4 steps when a CUDA GPU is available (noticeably cleaner
# images), 2 on CPU (keeps generation tolerable). sd-turbo supports 1-4.
LOCAL_IMAGE_STEPS = int(os.getenv("LOCAL_IMAGE_STEPS", "0") or 0)
LOCAL_IMAGE_GUIDANCE_SCALE = 0.0
LOCAL_IMAGE_SIZE = int(os.getenv("LOCAL_IMAGE_SIZE", "512") or 512)
# Where image-model weights are downloaded/cached. Blank = Hugging Face's
# default (~/.cache/huggingface). Point it at a roomier drive, e.g.
# D:\pandeyink\hf-models -- SDXL-class models are ~7 GB.
LOCAL_IMAGE_CACHE_DIR = os.getenv("LOCAL_IMAGE_CACHE_DIR", "").strip() or None
# On a GPU, ask Ollama to unload its model right before images are
# generated. An 8 GB card can't hold an ~8B LLM and an SDXL model at
# once; Ollama reloads the LLM by itself on the next text call.
LOCAL_IMAGE_UNLOAD_OLLAMA = os.getenv("LOCAL_IMAGE_UNLOAD_OLLAMA", "1").strip() != "0"
OLLAMA_HOST = (os.getenv("OLLAMA_HOST", "").strip() or "http://127.0.0.1:11434").rstrip("/")
if not OLLAMA_HOST.startswith("http"):
    OLLAMA_HOST = "http://" + OLLAMA_HOST
IMAGES_DIR_NAME = "images"
MAX_IMAGES_PER_POST = 3

# Sidebar's "Include images" checkbox starts on this value. Local dev
# keeps it True (torch/diffusers are installed, images work out of the
# box). A cloud deployment that didn't install torch/diffusers (see
# requirements-deploy.txt) should set DEFAULT_INCLUDE_IMAGES=0 so
# visitors don't toggle on a feature that's going to fail every time --
# generate_and_place_images() already degrades gracefully with a visible
# "[IMAGE GENERATION FAILED]" note if someone re-enables it anyway, this
# just avoids that being the default experience.
DEFAULT_INCLUDE_IMAGES = os.getenv("DEFAULT_INCLUDE_IMAGES", "1") != "0"
