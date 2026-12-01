"""One shared chat client - every node builds its calls from this.

Backed by local Ollama by default (LLM_PROVIDER=ollama, every dev
machine). Set LLM_PROVIDER=hosted to point the exact same client
interface at an OpenAI-compatible hosted API instead -- the only real
option once this app is actually deployed somewhere, since a deployed
box has no local GPU/RAM budget to run a model server. Every node
already just imports `llm` from here, so this is the one place that
needs to know which provider is active.
"""
from __future__ import annotations

from backend.config import (
    HOSTED_API_KEY,
    HOSTED_BASE_URL,
    HOSTED_MODEL,
    LLM_PROVIDER,
    OLLAMA_KEEP_ALIVE,
    OLLAMA_MODEL,
    OLLAMA_NUM_CTX,
    OLLAMA_REASONING,
)

if LLM_PROVIDER == "hosted":
    if not HOSTED_API_KEY:
        raise RuntimeError(
            "LLM_PROVIDER=hosted but HOSTED_API_KEY isn't set. Set it to an "
            "API key for whichever OpenAI-compatible provider HOSTED_BASE_URL "
            "points at (DeepSeek, Groq, Together, Fireworks, etc.)."
        )
    from langchain_openai import ChatOpenAI

    llm = ChatOpenAI(model=HOSTED_MODEL,
                     base_url=HOSTED_BASE_URL, api_key=HOSTED_API_KEY)
else:
    from langchain_ollama import ChatOllama

    # reasoning=False skips Qwen3's hidden "thinking" pass (the biggest
    # per-node latency cost); num_ctx/keep_alive are tuned in config.py.
    llm = ChatOllama(
        model=OLLAMA_MODEL,
        reasoning=OLLAMA_REASONING,
        num_ctx=OLLAMA_NUM_CTX,
        keep_alive=OLLAMA_KEEP_ALIVE,
    )
