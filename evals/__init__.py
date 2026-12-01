"""Evaluation harness for PandeyInk.

Scores the two LLM-backed jobs the app actually does:

- backend/revise.py's revise_draft()   -- "bring your own draft, tell it
  what to change" (tone shifts, shortening, audience rewrites, etc.)
- pipeline.run_pipeline()              -- full topic-to-blog generation

Two kinds of checks run per case, same split the app itself already
uses internally (critic_node vs. plain structural code):

1. Deterministic checks (checks.py) -- no LLM call, just Python:
   word-count adherence, heading/structure preservation, leftover
   meta-commentary the model wasn't asked to add.
2. LLM-as-judge (judge.py) -- reuses backend.llm_client.llm (whatever
   provider the app is currently configured for) with a Pydantic
   rubric, same with_structured_output() pattern as
   backend/reducer/critic.py.

Entry point: run_evals.py.
"""
