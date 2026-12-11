"""The agent loop: the LLM calls search tools, then hands in an InvestigationDraft.

Code, not the LLM, checks the result: the draft must fit the schema, and every citation
must be a passage a tool returned in this run. Otherwise the error goes back to the LLM.
"""

import json
import os
import re
import time

import yaml
from pydantic import ValidationError

from backend import case_file, triage
from backend.chunks import get_section
from backend.corpus import load
from backend.llm import LLM, ROOT
from backend.schema import REPORT, SUBMIT_DRAFT, SUBMIT_DRAFT_QUOTES, InvestigationDraft
from backend.tools import SPECS, get_document_section, run_tool

PROMPT_VERSION = "investigation_v4_5"  # default; PROMPT_VERSION in .env picks another
VERSIONS = ("investigation_v3", "investigation_v4", "investigation_v4_1",  # v4_1: abstention
            "investigation_v4_2", "investigation_v4_3", "investigation_v4_4", "investigation_v4_5")
# v4: code also reads the area's process SOP and the closest past deviations up front
CASE_FILE_FROM = "investigation_v4"
# v4.2: a separate "may I draft?" call comes first (backend/triage.py); v4.3 narrows it
TRIAGE = {"investigation_v4_2": "triage_v1", "investigation_v4_3": "triage_v2",
          "investigation_v4_4": "triage_v2", "investigation_v4_5": "triage_v2"}
# v4.4: code checks what a documented rule decides: the E1 repeat window and cause, the
# product scope of SOP-001 §2
CODE_CHECKS_FROM = "investigation_v4_4"
# v4.5: every citation carries a quote; after the draft is in, code looks for it in the
# passage (or in the report for REPORT) and shows the reviewer which quotes it found. A quote
# it cannot find never sends the draft back (v5 did: 2.4x slower, labels no better).
QUOTES_FROM = "investigation_v4_5"
MIN_QUOTE_WORDS = 5
DEV_ID = re.compile(r"\bDEV-\d{4}-\d{3}\b")
# v3: every case needs these, so they are given up front instead of costing search steps
CORE_SECTIONS = ("SOP-002 §5.1", "SOP-002 §5.2", "SOP-003 §5.3")
RULE_ID = re.compile(r"\b(C[1-4]|M[1-7]|m[1-7]|E[12])\b")  # SOP-002 §5.1 and §5.2 rule IDs
LEVELS = ("minor", "major", "critical")
RULE_LEVEL = {"m": "minor", "M": "major", "C": "critical"}
MAX_STEPS = 8  # LLM calls per deviation; protects the free quota from an endless loop
INTAKE_FIELDS = ("id", "date", "area", "product", "batch", "reporter", "description",
                 "immediate_actions")  # intake only; anything else (e.g. eval labels) is dropped


def prompt_version():
    """The prompt and agent version to run. Read when a run starts, after LLM() loaded .env."""
    version = os.getenv("PROMPT_VERSION") or PROMPT_VERSION
    if version not in VERSIONS:
        raise ValueError(f"PROMPT_VERSION must be one of {', '.join(VERSIONS)}, not {version!r}")
    return version


def has_case_file(version):
    return VERSIONS.index(version) >= VERSIONS.index(CASE_FILE_FROM)


def has_code_checks(version):
    return VERSIONS.index(version) >= VERSIONS.index(CODE_CHECKS_FROM)


def has_quotes(version):
    return VERSIONS.index(version) >= VERSIONS.index(QUOTES_FROM)


def _words(text):
    """Quotes are compared on words only: case, punctuation, Markdown marks, table pipes and
    symbols (arrows, dashes, degrees) do not count."""
    return re.findall(r"[a-z0-9]+", (text or "").lower())


GAP = re.compile(r"\.\.\.|…|\[\.\.\.\]")  # a quote may skip words with "..."


def quote_found(quote, source):
    """Every piece of the quote between "..." gaps is in the source, in order."""
    text, pos = " " + " ".join(_words(source)) + " ", 0
    for piece in filter(None, (" ".join(_words(p)) for p in GAP.split(quote))):
        pos = text.find(f" {piece} ", pos)
        if pos < 0:
            return False
        pos += len(piece) + 1
    return True


def closest_sentence(quote, source):
    """The source sentence sharing most words with the quote, to show the model what to copy."""
    wanted = set(_words(quote))
    parts = [p.strip(" -|*") for p in re.split(r"(?<=[.!?])\s+|\n+", source or "")]
    best = max(parts, key=lambda p: len(wanted & set(_words(p))), default="")
    return re.sub(r"\*+|\s*\|\s*", " ", best).strip()[:220]


def report_text(intake):
    """What a REPORT citation points to: the report's description and immediate actions."""
    return f"{intake.get('description') or ''}\n{intake.get('immediate_actions') or ''}"


def quote_checks(draft, report):
    """v4.5: one entry per (field, citation): verified when its quote is in the passage, else
    unchecked, with the passage sentence closest to the quote as a hint for the reviewer."""
    if draft.insufficient_evidence:
        return []
    claims = [("severity_justification", draft.severity_justification),
              ("root_cause_hypothesis", draft.root_cause_hypothesis),
              *((f"proposed_capa[{i}]", c) for i, c in enumerate(draft.proposed_capa))]
    out = []
    for name, claim in claims:
        quotes = {e.citation: e.quote for e in claim.evidence}
        for cid in claim.citations:
            quote = quotes.get(cid, "")
            source = report if cid == REPORT else (get_section(cid) or {}).get("text", "")
            verified = (len(_words(GAP.sub(" ", quote))) >= MIN_QUOTE_WORDS
                        and quote_found(quote, source))
            out.append({"field": name, "citation": cid, "quote": quote, "verified": verified,
                        "hint": "" if verified else closest_sentence(quote or getattr(claim, "text", None) or claim.action, source)})
    return out


def out_of_scope(intake):
    """v4.4: SOP-001 §2 covers the two HX-Pen products only. A product field naming anything
    else is refused by code; empty, 'n/a' or 'null' (a component, material) is left to triage."""
    product = intake.get("product")
    if (isinstance(product, str) and product.strip().lower() not in ("", "n/a", "null")
            and "hx-pen" not in product.lower()):
        return (f"Product '{product}' is not covered by the site's procedures (SOP-001 §2 "
                "covers HX-Pen 1.0 mL and 2.25 mL only).")
    return None


def repeat_mismatch(draft, reported):
    """v4.4: rule E1 (SOP-002 §5.2) needs a named past deviation dated within the 12 months
    before the report with the same root-cause category. Returns an error message, or None."""
    if (draft.insufficient_evidence or not draft.severity_justification
            or "E1" not in RULE_ID.findall(draft.severity_justification.text)):
        return None
    try:
        reported = case_file._to_date(reported)
    except (ValueError, TypeError):
        return None  # no usable report date: nothing to check against
    docs, _ = load()
    named = sorted(set(draft.similar_past_deviations)
                   | set(DEV_ID.findall(draft.severity_justification.text)))
    rejected = []
    for dev_id in named:
        meta = docs.get(dev_id, {}).get("meta")
        if not meta:
            continue
        when, cause = case_file._to_date(meta["date"]), meta.get("root_cause_category")
        if 0 < (reported - when).days <= 365 and cause == draft.root_cause_category:
            return None
        rejected.append(f"{dev_id}: dated {when}, root cause {cause} -> not a repeat")
    return ("Rule E1 needs a past deviation within the 12 months before this report with the "
            f"same root cause. {'; '.join(rejected) or 'No past deviation is named.'} "
            "Remove E1 or name the repeat, then call submit_draft again.")


def prompt(version=PROMPT_VERSION):
    return (ROOT / "prompts" / f"{version}.md").read_text(encoding="utf-8")


def severity_mismatch(draft):
    """v4: the severity must be the level of a rule the justification names (EVAL-001 named
    rule M5, a major rule, and said minor). E1 allows one level up; E2 skips the check.
    Returns an error message for the model, or None."""
    if draft.insufficient_evidence or not draft.severity_justification:
        return None
    rules = set(RULE_ID.findall(draft.severity_justification.text))
    if "E2" in rules:
        return None
    named = {LEVELS.index(RULE_LEVEL[r[0]]) for r in rules if r[0] in RULE_LEVEL}
    allowed = named | ({min(i + 1, 2) for i in named} if "E1" in rules else set())
    if not named or LEVELS.index(draft.severity) in allowed:
        return None
    names = ", ".join(sorted(r for r in rules if r[0] in RULE_LEVEL))
    return (f"severity is {draft.severity!r} but the justification names rule(s) {names}, "
            "which are at another level. The severity must be the level of the highest rule "
            "that applies (raised one level for E1). Fix it and call submit_draft again.")


def check_draft(arguments, seen, version=PROMPT_VERSION, reported=None):
    """Return (draft, None) if the submitted JSON is valid and grounded, else (None, error).
    reported is the report date (E1 check)."""
    try:
        draft = InvestigationDraft.model_validate_json(arguments)
    except ValidationError as e:
        return None, f"The draft is invalid, fix it and call submit_draft again:\n{e}"
    if (not draft.insufficient_evidence and draft.severity_justification
            and not RULE_ID.search(draft.severity_justification.text)):
        return None, ("severity_justification must name the SOP-002 rule that decides the "
                      "severity (for example 'rule M1'). Fix it and call submit_draft again.")
    seen_docs = {i.split(" §")[0] for i in seen}
    grounded = seen | ({REPORT} if has_quotes(version) else set())
    ungrounded = ([c for c in draft.citations() if c not in grounded]
                  + [d for d in draft.similar_past_deviations if d not in seen_docs])
    if ungrounded:
        return None, ("These IDs were not returned by any tool in this investigation: "
                      f"{', '.join(ungrounded)}. Search for them or remove them, then call "
                      "submit_draft again.")
    if has_case_file(version) and (error := severity_mismatch(draft)):
        return None, error
    if has_code_checks(version) and (error := repeat_mismatch(draft, reported)):
        return None, error
    return draft, None


def investigate(deviation, llm=None):
    """Draft an investigation for one deviation (a dict of intake fields).
    Returns (draft or None, run metadata for the audit trail and the evaluation)."""
    llm = llm or LLM()
    version = prompt_version()
    intake = {k: deviation[k] for k in INTAKE_FIELDS if k in deviation}
    start = time.perf_counter()
    triage_meta = {}
    if version in TRIAGE:
        scope = has_code_checks(version) and out_of_scope(intake)
        if scope:  # decided by code: no LLM call
            reasons, usage, cached, ids = [scope], {}, True, ["SOP-001 §2"]
        else:
            reasons, usage, cached, ids = triage.triage(intake, llm, TRIAGE[version])
        decision = "refused (scope)" if scope else "refused" if reasons else "investigate"
        triage_meta = {"triage": decision, "cached": cached,
                       **{k: usage.get(k) or 0 for k in ("prompt_tokens", "completion_tokens")}}
        if reasons:
            meta = {"provider": llm.provider, "model": llm.model, "prompt_version": version,
                    "retrieved": ids, "steps": 0, "error": None, **triage_meta,
                    "latency_s": round(time.perf_counter() - start, 1)}
            return InvestigationDraft(insufficient_evidence=True, missing_information=reasons,
                                      confidence="low"), meta
    core = [p for cid in CORE_SECTIONS for p in get_document_section(cid)]
    report = yaml.safe_dump(intake, sort_keys=False, allow_unicode=True)
    content = (report + "\nCore rules (already retrieved):\n"
               + json.dumps(core, ensure_ascii=False))
    given = [p["id"] for p in core]
    if has_case_file(version):
        case, ids = case_file.build(intake)
        content += ("\n\nCase file (already retrieved for this deviation):\n"
                    + json.dumps(case, ensure_ascii=False))
        given += ids
    messages = [{"role": "system", "content": prompt(version)},
                {"role": "user", "content": content}]
    meta = {"provider": llm.provider, "model": llm.model, "prompt_version": version,
            "retrieved": given, "steps": 0, "prompt_tokens": 0, "completion_tokens": 0,
            "cached": True, "error": None, "sent_back": 0}  # sent_back: drafts refused by code
    if triage_meta:  # v4.2: the triage call counts in tokens and cache, not in steps
        meta.update(triage=triage_meta["triage"], cached=triage_meta["cached"],
                    prompt_tokens=triage_meta["prompt_tokens"],
                    completion_tokens=triage_meta["completion_tokens"])
    seen = set(given)
    submit = SUBMIT_DRAFT_QUOTES if has_quotes(version) else SUBMIT_DRAFT

    for step in range(1, MAX_STEPS + 1):
        last = step == MAX_STEPS
        if step == MAX_STEPS - 1:  # v2: models can't count steps, so say it before the end
            messages.append({"role": "user", "content": (
                "2 steps left: call submit_draft now. The last step is only for fixing a "
                "rejected draft.")})
        if last:
            messages.append({"role": "user", "content": "Last step: call submit_draft now."})
        tools = [submit] if last else [*SPECS, submit]
        # Last step: force submit_draft. Without it, a model that still calls a search tool
        # gets a 400 from Groq ("tool not in request.tools") and the case is lost.
        force = {"type": "function", "function": {"name": "submit_draft"}} if last else None
        message, usage, cached = llm.chat(messages, tools, prompt_version=version,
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
            draft, result = check_draft(text[text.find("{"):text.rfind("}") + 1], seen,
                                        version, intake.get("date"))
            if draft:
                meta["latency_s"] = round(time.perf_counter() - start, 1)
                return draft, meta
            meta["sent_back"] += "{" in text  # a plain-text draft that failed the checks
            messages.append({"role": "user", "content": "Answer only by calling a tool."})
        for call in calls:
            name, arguments = call["function"]["name"], call["function"]["arguments"]
            if name == "submit_draft":
                draft, result = check_draft(arguments, seen, version, intake.get("date"))
                if draft:
                    meta["latency_s"] = round(time.perf_counter() - start, 1)
                    return draft, meta
                meta["sent_back"] += 1
            else:
                result, ids = run_tool(name, arguments)
                seen.update(ids)
                meta["retrieved"] += [i for i in ids if i not in meta["retrieved"]]
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})

    meta["latency_s"] = round(time.perf_counter() - start, 1)
    meta["error"] = f"no valid draft after {MAX_STEPS} steps"
    return None, meta

