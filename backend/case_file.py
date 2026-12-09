"""v4 case file: before the model starts, code reads what an investigation of this deviation
needs, so the model gets it up front instead of spending steps (or never searching at all).

- the process SOP for the deviation's area (each SOP's frontmatter names its area), its
  procedure sections that best match the report;
- the closest past deviations dated before the report, with their severity, root cause and
  whether they fall in the 12 months before the report (rule E1, repeats).
"""

from datetime import date

from backend.bm25 import search_bm25
from backend.chunks import build_chunks
from backend.corpus import load
from backend.dense import search_dense
from backend.hybrid import rrf

SOP_SECTIONS = 3  # procedure sections of the area's SOP
PAST_DEVIATIONS = 3
SECTION_CHARS = 1400  # caps keep the first request well inside qwen3:8b's 12k context
DEV_CHARS = 500
DEV_PARTS = ("1", "4")  # a past deviation's description and root cause
RULE_SOPS = {"SOP-001", "SOP-002", "SOP-003"}  # already given as core rules
AREA_SOP = {"documentation": "SOP-005"}  # quality-system SOP that governs a process area


def _ranked(query, kind):
    """All chunks of one corpus, best match first (BM25 and dense fused, like search_hybrid
    but read deep enough to rank every section of one document)."""
    rankings = [[c for c, _ in search(query, k=1000, kinds={kind})]
                for search in (search_bm25, search_dense)]
    return [c for c, _ in rrf(rankings)]


def _clip(text, limit):
    return text if len(text) <= limit else text[:limit] + " [...]"


def _to_date(value):
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def area_sop(area):
    """The SOP whose frontmatter area matches the deviation's area, or None."""
    if area in AREA_SOP:
        return AREA_SOP[area]
    docs, _ = load()
    return next((i for i, d in docs.items()
                 if d["kind"] == "sop" and d["meta"].get("area") == area), None)


def process_sections(deviation, query):
    """The best-matching procedure (§5.x) sections of the area's SOP. If the area has no SOP of
    its own, the best procedure sections of any SOP other than the core rule SOPs."""
    sop = area_sop(deviation.get("area"))
    hits = [c for c in _ranked(query, "sop") if c["section"].startswith("5.")
            and (c["doc_id"] == sop if sop else c["doc_id"] not in RULE_SOPS)]
    return [{"id": c["id"], "title": c["title"], "heading": c["heading"],
             "text": _clip(c["text"], SECTION_CHARS)} for c in hits[:SOP_SECTIONS]]


def past_deviations(deviation, query):
    """The closest past deviations dated before the report (a later one could not be known)."""
    docs, _ = load()
    try:
        reported = _to_date(deviation["date"])
    except (KeyError, ValueError, TypeError):
        reported = None
    chosen = []
    for c in _ranked(query, "dev"):
        meta = docs[c["doc_id"]]["meta"]
        when = _to_date(meta["date"])
        if c["doc_id"] in chosen or (reported and when >= reported):
            continue
        chosen.append(c["doc_id"])
        if len(chosen) == PAST_DEVIATIONS:
            break
    sections = {c["id"]: c for c in build_chunks()}
    out = []
    for doc_id in chosen:
        meta = docs[doc_id]["meta"]
        when = _to_date(meta["date"])
        parts = [sections[f"{doc_id} §{s}"] for s in DEV_PARTS if f"{doc_id} §{s}" in sections]
        out.append({
            "id": doc_id, "title": parts[0]["title"] if parts else "", "date": str(when),
            "within_12_months_before_report": bool(reported and (reported - when).days <= 365),
            "severity": meta.get("severity"), "root_cause_category": meta.get("root_cause_category"),
            "sections": [{"id": p["id"], "heading": p["heading"],
                          "text": _clip(p["text"], DEV_CHARS)} for p in parts],
        })
    return out


def build(deviation):
    """Return (case file dict for the first message, citation IDs it contains)."""
    query = " ".join(str(deviation.get(k) or "") for k in ("description", "immediate_actions"))
    sops = process_sections(deviation, query)
    devs = past_deviations(deviation, query)
    ids = [s["id"] for s in sops] + [p["id"] for d in devs for p in d["sections"]]
    return {"process_sop_sections": sops, "past_deviations": devs}, ids
