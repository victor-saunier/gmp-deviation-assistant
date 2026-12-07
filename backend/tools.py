"""The four tools the agent may call, as Python functions and as tool specs for the LLM."""

import json

from backend.chunks import get_section
from backend.hybrid import search_hybrid

K = 5  # passages per search
SNIPPET = 300  # chars per search hit; Groq's free tier refuses requests over 8K tokens


def _passage(chunk, limit=None):
    passage = {k: chunk[k] for k in ("id", "title", "heading", "text")}
    if limit and len(passage["text"]) > limit:
        passage["text"] = passage["text"][:limit] + " [...] (get_document_section for the rest)"
    return passage


def _search(kind):
    def search(query):
        return [_passage(c, SNIPPET) for c, _ in search_hybrid(query, k=K, kinds={kind})]
    return search


def get_document_section(citation_id):
    chunk = get_section(citation_id)
    return [_passage(chunk)] if chunk else []


FUNCTIONS = {
    "search_sops": _search("sop"),
    "search_past_deviations": _search("dev"),
    "search_regulations": _search("reg"),
    "get_document_section": get_document_section,
}

_QUERY = {"type": "object", "required": ["query"],
          "properties": {"query": {"type": "string", "description": "What to look for"}}}
SPECS = [
    {"type": "function", "function": {"name": name, "description": desc, "parameters": params}}
    for name, desc, params in [
        ("search_sops", "Search the site's SOPs. Returns the 5 best sections as snippets.", _QUERY),
        ("search_past_deviations", ("Search closed past deviations (investigation, root cause, "
         "CAPA). Returns the 5 best sections as snippets."), _QUERY),
        ("search_regulations", ("Search regulation summaries (EU GMP, ISO 13485, 21 CFR 820). "
         "Returns the 5 best sections as snippets."), _QUERY),
        ("get_document_section", "Read one section in full by its citation ID.",
         {"type": "object", "required": ["citation_id"],
          "properties": {"citation_id": {"type": "string",
                                         "description": "For example 'SOP-007 §5.3'"}}}),
    ]
]


def run_tool(name, arguments):
    """Run a tool call from the LLM (arguments = JSON string). Returns (result text for the
    LLM, citation IDs it returned). Bad calls become an error message the LLM can read."""
    if name not in FUNCTIONS:
        return json.dumps({"error": f"unknown tool {name!r}"}), []
    try:
        passages = FUNCTIONS[name](**json.loads(arguments or "{}"))
    except (TypeError, json.JSONDecodeError) as e:
        return json.dumps({"error": f"bad arguments for {name}: {e}"}), []
    if not passages:
        return json.dumps({"error": "nothing found"}), []
    return json.dumps(passages, ensure_ascii=False), [p["id"] for p in passages]
