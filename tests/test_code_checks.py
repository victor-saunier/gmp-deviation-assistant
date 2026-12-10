"""v4.4 code checks: rule E1 (repeat window and cause) and the SOP-001 §2 product scope."""
import json

import pytest

from backend.agent import check_draft, investigate, out_of_scope
from tests.test_agent import DRAFT, ScriptedLLM

SEEN = {"SOP-002 §5.1", "SOP-002 §5.2", "DEV-2025-001 §4"}  # DEV-2025-001: 2025-01-09, Environment


def draft(justification, cause="Environment", similar=("DEV-2025-001",)):
    return json.dumps({
        **DRAFT, "severity": "major",
        "severity_justification": {"text": justification,
                                   "citations": ["SOP-002 §5.1", "SOP-002 §5.2"]},
        "root_cause_category": cause,
        "root_cause_hypothesis": {"text": "HVAC compressor failed",
                                  "citations": ["DEV-2025-001 §4"]},
        "similar_past_deviations": list(similar)})


E1 = "rule m7, raised one level by rule E1: a repeat of DEV-2025-001"


def test_a_true_repeat_is_accepted():
    ok, error = check_draft(draft(E1), SEEN, "investigation_v4_4", "2025-09-16")
    assert error is None and ok.severity == "major"


@pytest.mark.parametrize("reported, cause", [
    ("2026-03-12", "Environment"),  # 14 months later: too old
    ("2025-09-16", "Machine"),  # within 12 months, but another cause
])
def test_a_false_repeat_is_sent_back(reported, cause):
    ok, error = check_draft(draft(E1, cause), SEEN, "investigation_v4_4", reported)
    assert ok is None
    assert "DEV-2025-001: dated 2025-01-09, root cause Environment -> not a repeat" in error


def test_no_e1_no_repeat_check():
    _, error = check_draft(draft("rule M6", similar=()), SEEN, "investigation_v4_4",
                           "2026-03-12")
    assert error is None


def test_v4_3_does_not_check_repeats():
    _, error = check_draft(draft(E1), SEEN, "investigation_v4_3", "2026-03-12")
    assert error is None


@pytest.mark.parametrize("product, refused", [
    ("Clinical trial kits, study HX-CT-07", True),
    ("HX-Pen 1.0 mL", False), ("HX-Pen 1.0 mL and HX-Pen 2.25 mL", False),
    ("n/a", False), (None, False),
])
def test_product_scope(product, refused):
    assert bool(out_of_scope({"product": product})) is refused


def test_out_of_scope_product_is_refused_without_calling_the_model(monkeypatch):
    monkeypatch.setenv("PROMPT_VERSION", "investigation_v4_4")
    llm = ScriptedLLM()
    result, meta = investigate({"id": "X", "date": "2027-03-18", "area": "packaging",
                                "product": "Clinical trial kits, study HX-CT-07",
                                "description": "Wrong randomisation list."}, llm)
    assert llm.sent == []
    assert result.insufficient_evidence and "SOP-001 §2" in result.missing_information[0]
    assert (meta["triage"], meta["steps"], meta["prompt_tokens"]) == ("refused (scope)", 0, 0)
