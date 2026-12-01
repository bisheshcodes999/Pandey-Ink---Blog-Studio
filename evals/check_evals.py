# Quick smoke test: fire one real call through the app's own LLM client
# (backend.llm_client.llm -- Ollama locally, per LLM_PROVIDER in .env)
# and confirm it shows up as a trace in LangSmith. Run from the project
# root as a module so `backend` resolves:
#
#   python -m evals.check_evals
#
# Needs LANGSMITH_TRACING=true and a real LANGSMITH_API_KEY in .env
# (no `export` prefix -- that's shell syntax, not .env syntax), and a
# local Ollama server running the model set in OLLAMA_MODEL.

from backend.llm_client import llm

result = llm.invoke("Is remote work better than office work?")
print(result.content)
