"""v4.2 triage call ("may I draft?") before the investigation: scripted LLM, no model."""
import json

import pytest

from backend import case_file
from backend.agent import investigate
from tests.test_agent import DEVIATION, DRAFT, ScriptedLLM, call


@pytest.fixture(autouse=True)
def v4_2(monkeypatch):
    monkeypatch.setenv("PROMPT_VERSION", "investigation_v4_2")
    monkeypatch.setattr(case_file, "build", lambda intake: ({}, []))  # no embedding model


def test_refuse_gives_an_abstain_draft_without_investigating():
    reasons = ["Contradiction: all units passed, yet the batch failed"]
    llm = ScriptedLLM(call("refuse", {"reasons": reasons}))
    draft, meta = investigate(DEVIATION, llm)
    assert len(llm.sent) == 1
    assert [t["function"]["name"] for t in llm.sent[0][1]] == ["refuse", "start_investigation"]
    assert draft.insufficient_evidence and draft.missing_information == reasons
    assert (meta["triage"], meta["steps"], meta["prompt_tokens"]) == ("refused", 0, 10)
    assert meta["retrieved"] == ["SOP-001 §2", "SOP-001 §3", "SOP-001 §5.1"]


def test_v4_3_uses_triage_v2_without_the_completeness_section(monkeypatch):
    monkeypatch.setenv("PROMPT_VERSION", "investigation_v4_3")
    llm = ScriptedLLM(call("refuse", {"reasons": ["Not covered: clinical-trial kits"]}))
    draft, meta = investigate(DEVIATION, llm)
    messages, tools = json.loads(llm.sent[0][0]), llm.sent[0][1]
    assert "never a reason to refuse here" in messages[0]["content"]  # triage_v2.md
    assert meta["retrieved"] == ["SOP-001 §2", "SOP-001 §3"]
    assert "missing" not in tools[0]["function"]["parameters"]["properties"]["reasons"][
        "description"]
    assert draft.insufficient_evidence


@pytest.mark.parametrize("first", [
    call("start_investigation", {}),
    {"role": "assistant", "content": "The report looks fine."},  # plain text: fail open
    call("refuse", {"reasons": ["  "]}),  # no real reason: fail open
])
def test_anything_but_a_reasoned_refusal_starts_the_investigation(first):
    llm = ScriptedLLM(first, call("submit_draft", DRAFT, 1))
    draft, meta = investigate(DEVIATION, llm)
    assert draft is not None and draft.severity == "major"
    assert len(llm.sent) == 2
    assert (meta["triage"], meta["steps"], meta["prompt_tokens"]) == ("investigate", 1, 20)
