"""v4 case file: the code reads the area's process SOP and the closest past deviations."""
import json

import pytest

from backend import case_file
from backend.agent import investigate
from tests.test_agent import DRAFT, READ, ScriptedLLM, call

AIRLOCK = {"id": "DEV-TEST-002", "date": "2026-02-17", "area": "environmental_monitoring",
           "description": "Pressure difference 4 Pa between assembly room and corridor, limit "
                          "10 Pa. The airlock door was found propped open with a trolley.",
           "immediate_actions": "Door closed, pens assembled during the excursion on hold."}


def test_area_maps_to_its_process_sop():
    assert case_file.area_sop("environmental_monitoring") == "SOP-011"
    assert case_file.area_sop("packaging") == "SOP-009"
    assert case_file.area_sop("documentation") == "SOP-005"
    assert case_file.area_sop("warehouse") is None


@pytest.mark.model
def test_case_file_reads_the_area_sop_and_only_earlier_deviations():
    case, ids = case_file.build(AIRLOCK)
    sops = case["process_sop_sections"]
    assert len(sops) == case_file.SOP_SECTIONS
    assert {s["id"].split(" §")[0] for s in sops} == {"SOP-011"}
    assert "SOP-011 §5.1" in ids  # pressure cascade, doors never propped open
    devs = case["past_deviations"]
    assert len(devs) == case_file.PAST_DEVIATIONS
    assert all(d["date"] < "2026-02-17" for d in devs)
    assert "DEV-2024-005" in [d["id"] for d in devs]  # airlock door closer failed
    assert len(json.dumps(case, ensure_ascii=False)) < 7000  # fits qwen3:8b's 12k context


@pytest.mark.model
def test_no_past_deviation_after_the_report_date():
    early = {**AIRLOCK, "date": "2024-06-01"}
    case, _ = case_file.build(early)
    assert all(d["date"] < "2024-06-01" for d in case["past_deviations"])
    old = [d for d in case["past_deviations"] if d["date"] < "2023-06-01"]
    assert not any(d["within_12_months_before_report"] for d in old)


@pytest.mark.model
@pytest.mark.parametrize("version", ["investigation_v4", "investigation_v4_1"])
def test_v4_gives_the_case_file_up_front_and_its_ids_can_be_cited(monkeypatch, version):
    monkeypatch.setenv("PROMPT_VERSION", version)
    cites = {**DRAFT, "similar_past_deviations": ["DEV-2024-005"],
             "root_cause_hypothesis": {"text": "Door propped open",
                                       "citations": ["SOP-011 §5.1", "DEV-2024-005 §4"]}}
    llm = ScriptedLLM(call("submit_draft", cites))
    draft, meta = investigate(AIRLOCK, llm)
    assert draft is not None and meta["steps"] == 1  # nothing searched, no step spent
    assert meta["prompt_version"] == version
    assert "SOP-011 §5.1" in meta["retrieved"]
    user = json.loads(llm.sent[0][0])[1]["content"]
    assert "Case file (already retrieved" in user and "within_12_months" in user


def test_v3_stays_unchanged_without_a_case_file(monkeypatch):
    monkeypatch.delenv("PROMPT_VERSION", raising=False)
    llm = ScriptedLLM(READ, call("submit_draft", DRAFT, 1))
    investigate(AIRLOCK, llm)
    assert "Case file" not in json.loads(llm.sent[0][0])[1]["content"]


def test_unknown_prompt_version_is_refused(monkeypatch):
    monkeypatch.setenv("PROMPT_VERSION", "investigation_v9")
    with pytest.raises(ValueError, match="PROMPT_VERSION"):
        investigate(AIRLOCK, ScriptedLLM())
