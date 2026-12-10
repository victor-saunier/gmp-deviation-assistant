"""Eval runner, scorer and judge tests: fakes only, no network, no embedding model."""
import csv
import json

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


def test_held_out_cases_load_only_by_id_and_are_never_indexed():
    from backend.chunks import build_chunks
    from backend.corpus import HELDOUT, INDEXED
    assert not [c for c in load_cases() if c["id"].startswith("HELD-")]
    ids = {f"HELD-{i:03d}" for i in range(1, 11)}
    assert {c["id"] for c in load_cases(ids)} == ids
    assert HELDOUT not in INDEXED
    assert not [c["id"] for c in build_chunks() if "HELD-" in c["id"] + c["text"]]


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


class JudgeLLM:
    """Answers every judge request: pair 1 supported, pair 2 unsupported, others missing."""
    provider, model = "fake", "judge"

    def __init__(self):
        self.requests = []

    def chat(self, messages, tools=None, prompt_version=""):
        self.requests.append(messages[1]["content"])
        answer = {"verdicts": [{"n": 1, "verdict": "supported", "reason": "ok"},
                               {"n": 2, "verdict": "unsupported", "reason": "no"}]}
        return {"role": "assistant", "content": json.dumps(answer)}, {}, False


def test_judge_rows_batches_and_blind_spot_check(tmp_path):
    from eval.judge import agreement, judge_run, support_summary, write_sheet
    raw = tmp_path / "raw"
    raw.mkdir()
    for case, draft in (("EVAL-001", ANSWER), ("EVAL-004", ABSTAIN)):
        (raw / f"{case}.json").write_text(json.dumps({"case": case, "draft": draft,
                                                      "run": META}), encoding="utf-8")
    llm = JudgeLLM()
    pairs = judge_run(tmp_path, llm)["pairs"]
    assert len(pairs) == 5  # 2 + 2 claim citations + 1 CAPA citation; abstain draft skipped
    assert all("6.9 N" in r for r in llm.requests)  # every request carries the report
    assert [p["verdict"] for p in pairs][:2] == ["supported", "unsupported"]
    s = support_summary(pairs)
    assert s["n"] + s["judge_failed"] == 5 and s["rate"] == round(s["supported"] / s["n"], 3)

    sheet = write_sheet(tmp_path, 3)
    text = sheet.read_text(encoding="utf-8-sig")
    assert "unsupported" not in text and "your_verdict" in text  # blind: no judge verdicts
    assert agreement(tmp_path) is None  # nothing filled in yet
    rows = list(csv.reader(text.splitlines(), delimiter=";"))
    for r in rows[1:]:
        r[4] = "supported"
    with sheet.open("w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f, delimiter=";").writerows(rows)
    a = agreement(tmp_path)
    assert a["n"] == 3 and a["agree"] == sum(p["verdict"] == "supported" for p in pairs
                                             if p["id"] in {r[0] for r in rows[1:]})
    assert "Citation support rate" in markdown(score_run(tmp_path))
