import json

import pytest
from pydantic import ValidationError

from backend.schema import SUBMIT_DRAFT, InvestigationDraft
from backend.tools import SPECS, run_tool

CLAIM = {"text": "Out-of-spec force on released units", "citations": ["SOP-002 §5.2"]}
COMPLETE = {
    "insufficient_evidence": False, "severity": "major", "severity_justification": CLAIM,
    "root_cause_category": "Material",
    "root_cause_hypothesis": {"text": "New coating", "citations": ["SOP-006 §5.1"]},
    "proposed_capa": [{"type": "corrective", "action": "Block lot",
                       "citations": ["SOP-003 §5.1", "SOP-002 §5.2"]}],
    "confidence": "medium",
}


def test_complete_draft_validates_and_lists_citations_once():
    draft = InvestigationDraft.model_validate(COMPLETE)
    assert draft.citations() == ["SOP-002 §5.2", "SOP-006 §5.1", "SOP-003 §5.1"]


def test_abstention_needs_missing_information_but_no_severity():
    ok = {"insufficient_evidence": True, "missing_information": ["batch number"],
          "confidence": "low"}
    assert InvestigationDraft.model_validate(ok).severity is None
    with pytest.raises(ValidationError, match="missing information"):
        InvestigationDraft.model_validate({**ok, "missing_information": []})


@pytest.mark.parametrize("drop", ["severity", "root_cause_hypothesis", "proposed_capa"])
def test_complete_draft_cannot_skip_a_part(drop):
    with pytest.raises(ValidationError, match=drop):
        InvestigationDraft.model_validate({**COMPLETE, drop: None if drop != "proposed_capa"
                                           else []})


def test_claim_without_citation_is_rejected():
    with pytest.raises(ValidationError):
        InvestigationDraft.model_validate(
            {**COMPLETE, "severity_justification": {"text": "x", "citations": []}})


def test_tool_schemas_are_flat():
    text = json.dumps([SUBMIT_DRAFT, *SPECS])
    for banned in ("$ref", "$defs", "anyOf", '"null"'):
        assert banned not in text
    params = SUBMIT_DRAFT["function"]["parameters"]
    assert params["required"] == ["insufficient_evidence", "confidence"]
    assert params["properties"]["severity"]["enum"] == ["minor", "major", "critical"]


def test_bad_tool_calls_become_readable_errors():
    assert "unknown tool" in run_tool("delete_everything", "{}")[0]
    assert "bad arguments" in run_tool("get_document_section", '{"q": 1}')[0]
    assert run_tool("get_document_section", '{"citation_id": "SOP-999 §1"}') == (
        '{"error": "nothing found"}', [])


def test_get_document_section_returns_its_citation_id():
    text, ids = run_tool("get_document_section", '{"citation_id": "SOP-002 §5.2"}')
    assert ids == ["SOP-002 §5.2"] and "SOP-002" in text


@pytest.mark.model
def test_each_search_tool_stays_in_its_corpus():
    for tool, prefix in [("search_sops", "SOP-"), ("search_past_deviations", "DEV-"),
                         ("search_regulations", "REG-")]:
        _, ids = run_tool(tool, json.dumps({"query": "activation force out of specification"}))
        assert len(ids) == 5 and all(i.startswith(prefix) for i in ids)
