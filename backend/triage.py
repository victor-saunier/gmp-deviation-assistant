"""v4.2 triage: one short "may I draft?" call before the investigation.

Why: v3 refused 6/6 eval cases that should be refused, because it saw only the report. v4 adds
the case file (closest SOP sections and past deviations) to the same message, and the model
then often drafted anyway, as if the case file proved the event was covered. So the decision
now comes first, alone, in its own short call that sees only the report and a few SOP-001
sections. It is not one of the agent's 8 steps.

triage_v1 (v4.2) also checked completeness against SOP-001 §5.1 and refused complete reports
over a missing time or quantity. triage_v2 (v4.3) leaves completeness to the investigation
and only stops contradictions, events outside the site's scope and requests for QA decisions.

Fail open: if the model answers in plain text, calls start_investigation, or refuses without
a reason, the investigation runs, and its own prompt can still abstain.
"""

import json

import yaml

from backend.llm import ROOT
from backend.tools import get_document_section

TRIAGE_PROMPT = "triage_v1"
# triage prompt -> (SOP-001 sections it sees, description of the refuse reasons)
VERSIONS = {
    "triage_v1": (("SOP-001 §2", "SOP-001 §3", "SOP-001 §5.1"),
                  ("Each problem in one line: what is missing, what contradicts what, what "
                   "no SOP covers, or which QA decision was asked for")),
    "triage_v2": (("SOP-001 §2", "SOP-001 §3"),
                  ("Each problem in one line: what contradicts what, what no SOP covers, or "
                   "which QA decision was asked for")),
}


def tools(name=TRIAGE_PROMPT):
    return [
        {"type": "function", "function": {
            "name": "refuse",
            "description": "Do not draft: the report cannot be investigated as it stands.",
            "parameters": {"type": "object", "required": ["reasons"], "properties": {
                "reasons": {"type": "array", "minItems": 1, "items": {"type": "string"},
                            "description": VERSIONS[name][1]}}}}},
        {"type": "function", "function": {
            "name": "start_investigation",
            "description": ("The report is complete, consistent, covered by the site's "
                            "procedures and is a deviation report: start the investigation."),
            "parameters": {"type": "object", "properties": {}}}},
    ]


def _reasons(message):
    """The refuse reasons, or None for anything else (start, plain text, bad or empty)."""
    for call in message.get("tool_calls") or []:
        if call["function"]["name"] != "refuse":
            continue
        try:
            reasons = json.loads(call["function"]["arguments"] or "{}").get("reasons")
        except (json.JSONDecodeError, AttributeError):
            return None
        if isinstance(reasons, list):
            reasons = [r.strip() for r in reasons if isinstance(r, str) and r.strip()]
            return reasons or None
    return None


def triage(intake, llm, name=TRIAGE_PROMPT):
    """Returns (reasons or None, usage, cached, section_ids). None means: investigate."""
    sections = [p for cid in VERSIONS[name][0] for p in get_document_section(cid)]
    content = (yaml.safe_dump(intake, sort_keys=False, allow_unicode=True)
               + "\nSOP-001 sections:\n" + json.dumps(sections, ensure_ascii=False))
    messages = [{"role": "system",
                 "content": (ROOT / "prompts" / f"{name}.md").read_text(encoding="utf-8")},
                {"role": "user", "content": content}]
    message, usage, cached = llm.chat(messages, tools(name), prompt_version=name)
    return _reasons(message), usage, cached, [p["id"] for p in sections]
