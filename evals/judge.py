"""LLM-as-judge scorers.

Same pattern backend/reducer/critic.py already uses in the app itself:
llm.with_structured_output(<pydantic schema>) instead of parsing free
text. Importing backend.llm_client.llm means the judge runs on
whatever provider the app is currently configured for (local Ollama or
a hosted OpenAI-compatible API) -- no second API key/config path to
maintain.

Note: using the SAME model to both produce and judge output is a real
limitation (a model's own blind spots don't get caught by asking it to
judge itself). It's a fine default while you're smoke-testing the
harness; if a judgment call matters (e.g. a launch/no-launch decision),
temporarily point HOSTED_MODEL at a different, ideally stronger model
than whatever generated the drafts.
"""
from __future__ import annotations

from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from backend.llm_client import llm


class ReviseScore(BaseModel):
    """Rubric for one revise_draft() (tone/edit) case."""

    tone_match: int = Field(..., ge=1, le=5, description="Does the revised draft actually sound like the requested tone/style change, not just a token gesture at it?")
    instruction_compliance: int = Field(..., ge=1, le=5, description="Was ONLY the requested change applied? Penalize the model rewriting parts nobody asked it to touch.")
    meaning_preserved: int = Field(..., ge=1, le=5, description="Are the original facts, claims, and overall argument intact aside from what was asked to change?")
    formatting_preserved: int = Field(..., ge=1, le=5, description="Is Markdown formatting (headings, lists, code blocks, links) preserved unless the instruction asked to change it?")
    rationale: str = Field(..., description="2-4 sentences justifying the scores above, quoting or pointing at specific text from the revision.")
    verdict: Literal["pass", "borderline", "fail"] = Field(..., description="Overall call: pass = ships as-is, borderline = usable but flawed, fail = would need a redo.")


class GenerationScore(BaseModel):
    """Rubric for one full topic-to-blog generation case."""

    topic_relevance: int = Field(..., ge=1, le=5, description="Does the post actually address the given topic, without wandering or padding?")
    coherence: int = Field(..., ge=1, le=5, description="Does it flow logically section to section, with no contradictions or repeated points?")
    tone_audience_fit: int = Field(..., ge=1, le=5, description="Does the actual writing match the requested tone and audience -- not just a title claiming to.")
    structural_quality: int = Field(..., ge=1, le=5, description="Sensible title, intro, section headings, and a real conclusion -- not just a wall of text.")
    rationale: str = Field(..., description="2-4 sentences justifying the scores above.")
    verdict: Literal["pass", "borderline", "fail"]


REVISE_JUDGE_SYSTEM = """You are grading an AI blog-editing tool. A user uploaded
their own draft and gave a one-line instruction for what to change. The tool
produced a revision. Your job is to grade the REVISION, not the original
draft's quality.

Be a strict, skeptical reviewer:
- If the instruction asked for a tone change, check the revision actually
  reads differently, not just a few swapped adjectives.
- If the instruction was narrow (e.g. "shorten the intro"), anything
  outside that scope that got rewritten anyway is a real compliance problem
  even if the rewrite is well-written.
- If the revision dropped or altered a factual claim the instruction never
  mentioned, that's a meaning_preserved problem, regardless of how good the
  prose reads.
- A revision that starts with "Here's the revised draft:" or similar
  meta-commentary, instead of the draft itself, should lower
  formatting_preserved.

Score each dimension 1-5. 1 = clearly failed that dimension, 5 = fully met
it with nothing to criticize. Don't default to the middle -- use the full
range."""

GENERATION_JUDGE_SYSTEM = """You are grading an AI blog-writing tool's output
against the brief it was given (topic, tone, audience). Your job is to
assess whether a real reader in that audience, expecting that tone, would
find this a well-written, on-topic post.

Be a strict, skeptical reviewer:
- Don't reward length -- a shorter post that's tight and on-topic beats a
  long one that pads with generic filler.
- Check tone_audience_fit against the ACTUAL prose, not just whether a
  section header sounds like it's for the right audience.
- A post that reads like generic AI output regardless of the specific
  topic (could be about anything with a find-and-replace) should score low
  on topic_relevance even if it's fluently written.

Score each dimension 1-5. 1 = clearly failed that dimension, 5 = fully met
it with nothing to criticize. Don't default to the middle -- use the full
range."""


def judge_revise(*, original_md: str, instruction: str, revised_md: str) -> ReviseScore:
    judge = llm.with_structured_output(ReviseScore)
    return judge.invoke(
        [
            SystemMessage(content=REVISE_JUDGE_SYSTEM),
            HumanMessage(
                content=(
                    f"Instruction given to the tool: {instruction}\n\n"
                    "Original draft:\n---\n"
                    f"{original_md.strip()}\n---\n\n"
                    "Tool's revision:\n---\n"
                    f"{revised_md.strip()}\n---\n"
                )
            ),
        ]
    )


def judge_generation(*, topic: str, tone: str, audience: str, final_md: str) -> GenerationScore:
    judge = llm.with_structured_output(GenerationScore)
    audience_desc = audience or "general readers (no specific audience was requested)"
    tone_desc = tone or "whatever tone best fits the topic (no specific tone was requested)"
    return judge.invoke(
        [
            SystemMessage(content=GENERATION_JUDGE_SYSTEM),
            HumanMessage(
                content=(
                    f"Topic brief: {topic}\n"
                    f"Requested tone: {tone_desc}\n"
                    f"Requested audience: {audience_desc}\n\n"
                    "Generated post:\n---\n"
                    f"{final_md.strip()}\n---\n"
                )
            ),
        ]
    )
