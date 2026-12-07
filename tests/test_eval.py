"""Eval runner and scorer tests: fake agent, no network, no embedding model."""
import httpx
import openai

import eval.run as runner
from backend.llm import QuotaError
from backend.schema import InvestigationDraft
from eval.score import load_cases, markdown, score_case, score_run

CLAIM = {"text": "x", "citations": ["SOP-002 §5.1", "SOP-008 §5.3"]}
ANSWER = {"insufficient_evidence": False, "severity": "major", "severity_justification": CLAIM,
          "root_cause_category": "Material", "root_cause_hypothesis": CLAIM,
          "similar_past_deviations": ["DEV-2024-009"], "confidence": "medium",
          "proposed_capa": [{"type": "corrective", "action": "y", "citations": ["SOP-003 §5.3"]}]}
ABSTAIN = {"insufficient_evidence": True, "missing_information": ["values"], "confidence": "low"}
EXPECTED = {"severity": "major", "root_cause_category": "Material", "should_abstain": False,
            "required_docs": ["SOP-002", "SOP-003", "SOP-006", "SOP-008"],
            "expected_similar": ["DEV-2024-009", "DEV-2025-007"]}
EXPECTED_ABSTAIN = {"severity": None, "root_cause_category": None, "should_abstain": True,
                    "required_docs": ["SOP-001"]}
META = {"provider": "fake", "model": "m", "prompt_version": "v", "steps": 3, "latency_s": 9.0,
        "prompt_tokens": 100, "completion_tokens": 10, "cached": False, "error": None}


def test_correct_answer():
    row = score_case(EXPECTED, ANSWER)
    assert row["severity_ok"] and row["cause_ok"] and not row["false_abstention"]
    assert row["doc_recall"] == 0.75  # SOP-006 not cited
    assert row["similar_recall"] == 0.5


def test_wrong_cause_is_scored_apart_from_severity():
    row = score_case(EXPECTED, {**ANSWER, "root_cause_category": "Man"})
    assert row["severity_ok"] and not row["cause_ok"]


def test_false_abstention_and_failed_run_count_as_wrong():
    for draft in (ABSTAIN, None):
        row = score_case(EXPECTED, draft)
        assert not row["severity_ok"] and not row["cause_ok"] and row["doc_recall"] == 0
    assert score_case(EXPECTED, ABSTAIN)["false_abstention"]
    assert score_case(EXPECTED, None)["failed"]


def test_abstention_cases():
    assert score_case(EXPECTED_ABSTAIN, ABSTAIN)["abstain_ok"]
    assert not score_case(EXPECTED_ABSTAIN, ANSWER)["abstain_ok"]
    assert not score_case(EXPECTED_ABSTAIN, None)["abstain_ok"]


def test_all_30_cases_have_labels_the_scorer_needs():
    cases = load_cases()
    assert len(cases) == 30
    for c in cases:
        assert score_case(c["expected"], None)["failed"]


class FakeLLM:
    provider, model = "fake", "m"


def test_run_records_failures_stops_on_quota_and_resumes(tmp_path, monkeypatch):
    cases = load_cases({"EVAL-001", "EVAL-004", "EVAL-009"})
    seen = []

    def fake_investigate(case, llm):
        seen.append(case["id"])
        if case["id"] == "EVAL-004":
            return InvestigationDraft(**ABSTAIN), META
        if case["id"] == "EVAL-009" and seen.count("EVAL-009") == 1:
            raise QuotaError("daily quota")
        raise openai.APIStatusError("Request too large", body=None, response=httpx.Response(
            413, request=httpx.Request("POST", "https://x")))

    monkeypatch.setattr(runner, "investigate", fake_investigate)
    assert runner.run(cases, FakeLLM(), tmp_path) is False  # stopped at EVAL-009
    assert sorted(p.stem for p in (tmp_path / "raw").iterdir()) == ["EVAL-001", "EVAL-004"]

    assert runner.run(cases, FakeLLM(), tmp_path) is True  # next day: only EVAL-009 runs
    assert seen == ["EVAL-001", "EVAL-004", "EVAL-009", "EVAL-009"]

    result = score_run(tmp_path)
    s = result["summary"]
    assert s["failed_runs"] == ["EVAL-001", "EVAL-009"]  # recorded, never dropped
    assert s["abstention_correct"] == {"hits": 1, "n": 2, "rate": 0.5}
    assert s["severity_accuracy"] == {"hits": 0, "n": 1, "rate": 0.0}
    assert "| EVAL-009 | abstain | failed |" in markdown(result)
