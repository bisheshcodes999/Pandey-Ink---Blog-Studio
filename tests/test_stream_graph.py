"""Regression tests for pipeline.stream_graph / run_pipeline: the graph
must run exactly once per call (it used to stream, then graph.invoke()
the whole pipeline a second time just to read the final state), and the
final state must respect reducers like operator.add."""
from __future__ import annotations

import operator
from typing import Annotated, List, TypedDict

import pytest
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph

import pipeline


class _State(TypedDict, total=False):
    topic: str
    sections: Annotated[List[str], operator.add]
    final: str


def _build(calls: dict, fail_in: str | None = None):
    def node(name: str, sections: List[str]):
        def run(state: _State):
            calls[name] = calls.get(name, 0) + 1
            if name == fail_in:
                raise RuntimeError("boom")
            get_stream_writer()({"type": "section_delta", "task_id": 1, "delta": name})
            return {"sections": sections}
        return run

    def finish(state: _State):
        calls["finish"] = calls.get("finish", 0) + 1
        return {"final": " | ".join(state["sections"])}

    g = StateGraph(_State)
    g.add_node("a", node("a", ["one"]))
    g.add_node("b", node("b", ["two"]))
    g.add_node("finish", finish)
    g.add_edge(START, "a")
    g.add_edge("a", "b")
    g.add_edge("b", "finish")
    g.add_edge("finish", END)
    return g.compile()


@pytest.fixture(autouse=True)
def _no_quota(monkeypatch):
    # Don't touch the real daily-run quota file.
    monkeypatch.setattr(pipeline, "_check_and_record_run", lambda: None)


def test_graph_runs_once_and_final_state_uses_reducers():
    calls: dict = {}
    tokens, states = [], []
    final_state, summary = pipeline.run_pipeline(
        {"topic": "t", "sections": []},
        graph=_build(calls),
        on_token=tokens.append,
        on_state=lambda s: states.append(dict(s)),
    )
    assert calls == {"a": 1, "b": 1, "finish": 1}
    assert final_state["sections"] == ["one", "two"]
    assert final_state["final"] == "one | two"
    assert summary["order"] == ["a", "b", "finish"]
    assert [t["delta"] for t in tokens] == ["a", "b"]
    assert states and states[-1]["final"] == "one | two"


def test_mid_run_failure_is_raised_not_rerun():
    calls: dict = {}
    with pytest.raises(RuntimeError, match="boom"):
        pipeline.run_pipeline({"topic": "t", "sections": []}, graph=_build(calls, fail_in="b"))
    assert calls == {"a": 1, "b": 1}
