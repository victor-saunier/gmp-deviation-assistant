"""The agent loop: the LLM calls search tools, then hands in an InvestigationDraft.

Code, not the LLM, checks the result: the draft must fit the schema, and every citation
must be a passage a tool returned in this run. Otherwise the error goes back to the LLM.
"""

import json
import re
import time

import yaml
from pydantic import ValidationError

from backend.llm import LLM, ROOT
from backend.schema import SUBMIT_DRAFT, InvestigationDraft
from backend.tools import SPECS, get_document_section, run_tool

PROMPT_VERSION = "investigation_v3"
# v3: every case needs these, so they are given up front instead of costing search steps
CORE_SECTIONS = ("SOP-002 §5.1", "SOP-002 §5.2", "SOP-003 §5.3")
RULE_ID = re.compile(r"\b(C[1-4]|M[1-7]|m[1-7]|E[12])\b")  # SOP-002 §5.1 and §5.2 rule IDs
MAX_STEPS = 8  # LLM calls per deviation; protects the free quota from an endless loop
INTAKE_FIELDS = ("id", "date", "area", "product", "batch", "reporter", "description",
                 "immediate_actions")  # SPEC §4.1; anything else (e.g. eval labels) is dropped


def prompt():
    return (ROOT / "prompts" / f"{PROMPT_VERSION}.md").read_text(encoding="utf-8")


def check_draft(arguments, seen):
    """Return (draft, None) if the submitted JSON is valid and grounded, else (None, error)."""
    try:
        draft = InvestigationDraft.model_validate_json(arguments)
    except ValidationError as e:
        return None, f"The draft is invalid, fix it and call submit_draft again:\n{e}"
    if (not draft.insufficient_evidence and draft.severity_justification
            and not RULE_ID.search(draft.severity_justification.text)):
        return None, ("severity_justification must name the SOP-002 rule that decides the "
                      "severity (for example 'rule M1'). Fix it and call submit_draft again.")
    seen_docs = {i.split(" §")[0] for i in seen}
    ungrounded = ([c for c in draft.citations() if c not in seen]
                  + [d for d in draft.similar_past_deviations if d not in seen_docs])
    if ungrounded:
        return None, ("These IDs were not returned by any tool in this investigation: "
                      f"{', '.join(ungrounded)}. Search for them or remove them, then call "
                      "submit_draft again.")
    return draft, None


def investigate(deviation, llm=None):
    """Draft an investigation for one deviation (a dict of intake fields).
    Returns (draft or None, run metadata for the audit trail and the evaluation)."""
    llm = llm or LLM()
    intake = {k: deviation[k] for k in INTAKE_FIELDS if k in deviation}
    core = [p for cid in CORE_SECTIONS for p in get_document_section(cid)]
    report = yaml.safe_dump(intake, sort_keys=False, allow_unicode=True)
    messages = [{"role": "system", "content": prompt()},
                {"role": "user", "content": report + "\nCore rules (already retrieved):\n"
                 + json.dumps(core, ensure_ascii=False)}]
    meta = {"provider": llm.provider, "model": llm.model, "prompt_version": PROMPT_VERSION,
            "retrieved": [], "steps": 0, "prompt_tokens": 0, "completion_tokens": 0,
            "cached": True, "error": None}
    seen, start = {p["id"] for p in core}, time.perf_counter()
    meta["retrieved"] = [p["id"] for p in core]

    for step in range(1, MAX_STEPS + 1):
        last = step == MAX_STEPS
        if step == MAX_STEPS - 1:  # v2: models can't count steps, so say it before the end
            messages.append({"role": "user", "content": (
                "2 steps left: call submit_draft now. The last step is only for fixing a "
                "rejected draft.")})
        if last:
            messages.append({"role": "user", "content": "Last step: call submit_draft now."})
        tools = [SUBMIT_DRAFT] if last else [*SPECS, SUBMIT_DRAFT]
        # Last step: force submit_draft. Without it, a model that still calls a search tool
        # gets a 400 from Groq ("tool not in request.tools") and the case is lost.
        force = {"type": "function", "function": {"name": "submit_draft"}} if last else None
        message, usage, cached = llm.chat(messages, tools, prompt_version=PROMPT_VERSION,
                                          tool_choice=force)
        meta["steps"] = step
        meta["cached"] &= cached
        for k in ("prompt_tokens", "completion_tokens"):
            meta[k] += usage.get(k) or 0
        messages.append(message)

        calls = message.get("tool_calls") or []
        if not calls:
            # Some models write the draft as plain JSON instead of calling submit_draft:
            # accept it under the same checks rather than lose the whole run.
            text = message.get("content") or ""
            draft, result = check_draft(text[text.find("{"):text.rfind("}") + 1], seen)
            if draft:
                meta["latency_s"] = round(time.perf_counter() - start, 1)
                return draft, meta
            messages.append({"role": "user", "content": "Answer only by calling a tool."})
        for call in calls:
            name, arguments = call["function"]["name"], call["function"]["arguments"]
            if name == "submit_draft":
                draft, result = check_draft(arguments, seen)
                if draft:
                    meta["latency_s"] = round(time.perf_counter() - start, 1)
                    return draft, meta
            else:
                result, ids = run_tool(name, arguments)
                seen.update(ids)
                meta["retrieved"] += [i for i in ids if i not in meta["retrieved"]]
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})

    meta["latency_s"] = round(time.perf_counter() - start, 1)
    meta["error"] = f"no valid draft after {MAX_STEPS} steps"
    return None, meta

