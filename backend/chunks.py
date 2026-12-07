"""Cut the indexed documents into one chunk per numbered section, each with a citation ID."""

import re
from functools import cache

from backend.corpus import load

SECTION_RE = re.compile(r"^#{2,4} (\d+(?:\.\d+)*) (.+)$", re.MULTILINE)
TITLE_RE = re.compile(r"^# \S+ (.+)$", re.MULTILINE)  # "# SOP-007 Autoinjector Assembly"


def split_sections(doc_id, meta, kind, body):
    """Yield one chunk dict per numbered section that has its own text."""
    heads = list(SECTION_RE.finditer(body))
    title = TITLE_RE.search(body).group(1).strip()  # deviations have no title in frontmatter
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(body)
        text = body[h.end():end].strip()
        if not text:  # a parent heading straight followed by its first sub-section
            continue
        section, heading = h.group(1), h.group(2).strip()
        yield {
            "id": f"{doc_id} §{section}",  # same form as REF_RE, so M3 can compare citations
            "doc_id": doc_id,
            "kind": kind,
            "title": title,
            "version": str(meta["version"]),
            "section": section,
            "heading": heading,
            "text": text,
        }


@cache
def build_chunks():
    """All chunks of the indexed corpora (SOPs, regulations, past deviations). Never eval cases."""
    docs, _ = load()
    return tuple(c for doc_id, d in docs.items() if d["kind"] != "case"
                 for c in split_sections(doc_id, d["meta"], d["kind"], d["body"]))


def get_section(citation_id):
    """Return the chunk for a citation ID like 'SOP-007 §5.3', or None if it does not exist."""
    return next((c for c in build_chunks() if c["id"] == citation_id), None)
