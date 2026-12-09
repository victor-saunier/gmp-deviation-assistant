"""Agent loop tests with a scripted fake LLM: no network, no embedding model."""
import json

from backend.agent import CORE_SECTIONS, MAX_STEPS, investigate

DEVIATION = {"id": "DEV-TEST-001", "date": "2026-01-15", "area": "assembly",
             "description": "Activation force 6.9 N, spec 8-20 N.",
             "expected": {"severity": "major", "root_cause_category": "Material"}}
DRAFT = {"insufficient_evidence": False, "severity": "major",
         "severity_justification": {"text": "Out of spec, rule M1",
                                    "citations": ["SOP-002 §5.1"]},
         "root_cause_category": "Material",
         "root_cause_hypothesis": {"text": "New lot", "citations": ["SOP-002 §5.1"]},
         "proposed_capa": [{"type": "corrective", "action": "Block lot",
                            "citations": ["SOP-002 §5.1"]}],
         "confidence": "medium"}


def call(name, args, i=0):
    return {"role": "assistant", "tool_calls": [{"id": f"c{i}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}]}


READ = call("get_document_section", {"citation_id": "SOP-002 §5.1"})


class ScriptedLLM:
    """Returns the scripted assistant messages in order and records what it was sent."""
    provider, model = "fake", "fake-model"

    def __init__(self, *replies):
        self.replies, self.sent = list(replies), []

    def chat(self, messages, tools=None, prompt_version="", tool_choice=None):
        self.sent.append((json.dumps(messages, ensure_ascii=False), tools))
        self.tool_choice = tool_choice
        reply = self.replies.pop(0) if self.replies else {"role": "assistant", "content": "?"}
        return reply, {"prompt_tokens": 10, "completion_tokens": 2}, False


def test_search_then_grounded_draft():
    llm = ScriptedLLM(READ, call("submit_draft", DRAFT, 1))
    draft, meta = investigate(DEVIATION, llm)
    assert draft.severity == "major"
    assert meta["retrieved"] == list(CORE_SECTIONS)  # v3: given up front
    assert (meta["steps"], meta["prompt_tokens"], meta["error"]) == (2, 20, None)
    assert meta["prompt_version"] == "investigation_v3"


def test_eval_labels_never_reach_the_llm():
    llm = ScriptedLLM(READ, call("submit_draft", DRAFT, 1))
    investigate(DEVIATION, llm)
    user = json.loads(llm.sent[0][0])[1]["content"]  # the user message after the system prompt
    report, core = user.split("Core rules (already retrieved):")
    assert "SOP-002 §5.1" in core
    assert "6.9 N" in report
    assert "expected" not in report and "Material" not in report


def test_citation_not_retrieved_is_sent_back_then_fixed():
    bad = {**DRAFT, "similar_past_deviations": ["DEV-2025-007"]}  # never searched
    llm = ScriptedLLM(READ, call("submit_draft", bad, 1), call("submit_draft", DRAFT, 2))
    draft, meta = investigate(DEVIATION, llm)
    assert draft is not None and meta["steps"] == 3
    assert "DEV-2025-007" in llm.sent[2][0] and "not returned by any tool" in llm.sent[2][0]


def test_invalid_draft_is_sent_back():
    llm = ScriptedLLM(call("submit_draft", {"insufficient_evidence": True,
                                            "confidence": "low"}),
                      call("submit_draft", {"insufficient_evidence": True, "confidence": "low",
                                            "missing_information": ["batch"]}, 1))
    draft, meta = investigate(DEVIATION, llm)
    assert draft.insufficient_evidence and meta["steps"] == 2
    assert "missing information" in llm.sent[1][0]


def test_step_cap_forces_submit_and_then_gives_up():
    llm = ScriptedLLM(*[READ] * MAX_STEPS)
    draft, meta = investigate(DEVIATION, llm)
    assert draft is None and meta["steps"] == MAX_STEPS and "no valid draft" in meta["error"]
    assert [t["function"]["name"] for t in llm.sent[-1][1]] == ["submit_draft"]
    assert llm.tool_choice == {"type": "function", "function": {"name": "submit_draft"}}


def test_cli_prints_the_draft_and_its_run(monkeypatch, capsys):
    from backend import draft as cli
    abstain = {"insufficient_evidence": True, "confidence": "low",
               "missing_information": ["batch number", "measured forces"]}
    monkeypatch.setattr(cli, "LLM", lambda provider: ScriptedLLM(call("submit_draft", abstain)))
    assert cli.main(["examples/DEMO-003.yaml"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["deviation"] == "DEMO-003" and out["draft"]["insufficient_evidence"]
    assert out["run"]["model"] == "fake-model"


def test_draft_written_as_plain_json_is_accepted_after_the_same_checks():
    text = {"role": "assistant", "content": "```json\n" + json.dumps(DRAFT) + "\n```"}
    draft, meta = investigate(DEVIATION, ScriptedLLM(READ, text))
    assert draft.severity == "major" and meta["steps"] == 2
    unseen = {"role": "assistant",  # cites a deviation that no tool returned
              "content": json.dumps({**DRAFT, "similar_past_deviations": ["DEV-2025-007"]})}
    draft, meta = investigate(DEVIATION, ScriptedLLM(unseen))
    assert draft is None


def test_severity_without_a_rule_id_is_sent_back():
    vague = {**DRAFT, "severity_justification": {"text": "Out of spec",
                                                 "citations": ["SOP-002 §5.1"]}}
    llm = ScriptedLLM(call("submit_draft", vague), call("submit_draft", DRAFT, 1))
    draft, meta = investigate(DEVIATION, llm)
    assert draft is not None and meta["steps"] == 2
    assert "must name the SOP-002 rule" in llm.sent[1][0]


def test_v4_severity_must_be_the_level_of_a_named_rule(monkeypatch):
    from backend import agent
    monkeypatch.setenv("PROMPT_VERSION", "investigation_v4")
    monkeypatch.setattr(agent.case_file, "build", lambda intake: ({}, []))  # no model needed
    wrong = {**DRAFT, "severity": "minor"}  # names rule M1, a major rule (EVAL-001 pattern)
    llm = ScriptedLLM(call("submit_draft", wrong), call("submit_draft", DRAFT, 1))
    draft, meta = investigate(DEVIATION, llm)
    assert draft.severity == "major" and meta["steps"] == 2
    assert "at another level" in llm.sent[1][0]


def test_severity_check_allows_e1_one_level_up_and_skips_e2():
    from backend.agent import severity_mismatch
    from backend.schema import InvestigationDraft

    def draft(severity, text):
        return InvestigationDraft.model_validate(
            {**DRAFT, "severity": severity,
             "severity_justification": {"text": text, "citations": ["SOP-002 §5.1"]}})
    assert severity_mismatch(draft("major", "rule m2, repeat so rule E1")) is None
    assert severity_mismatch(draft("major", "m5 or M1, unclear, so rule E2")) is None
    assert severity_mismatch(draft("minor", "rule m5 applies, rule M1 does not")) is None
    assert severity_mismatch(draft("minor", "rule M5")) is not None
    assert severity_mismatch(draft("critical", "rule M1")) is not None
