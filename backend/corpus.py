"""Load the data corpora (SOPs, regulations, past deviations, eval and held-out cases)."""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SOPS = ROOT / "data" / "sops"
REGS = ROOT / "data" / "regulations"
DEVS = ROOT / "data" / "deviations_history"
INDEXED = (SOPS, REGS, DEVS)  # the only folders retrieval will ever index
CASES = ROOT / "eval" / "cases"
HELDOUT = ROOT / "eval" / "heldout"  # final check set: run once at the end, never tuned on

REF_RE = re.compile(
    r"\b(SOP-\d{3}|DEV-\d{4}-\d{3}|REG-[A-Z0-9]+(?:-[A-Z0-9]+)*)(?: §(\d+(?:\.\d+)*))?"
)
HEADING_RE = re.compile(r"^#{2,4} (\d+(?:\.\d+)*)\s", re.MULTILINE)
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.DOTALL)


def parse_markdown(path):
    """Return (frontmatter dict, body str). Raises ValueError if no frontmatter."""
    m = FRONTMATTER_RE.match(path.read_text(encoding="utf-8"))
    if not m:
        raise ValueError("missing YAML frontmatter")
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def load():
    """Load every corpus. Returns (docs, errors); docs maps id -> record."""
    docs, errors = {}, []
    sources = [(SOPS, "sop", "*.md"), (REGS, "reg", "*.md"), (DEVS, "dev", "*.md"),
               (CASES, "case", "*.yaml"), (HELDOUT, "case", "*.yaml")]
    for folder, kind, pattern in sources:
        for path in sorted(folder.glob(pattern)):
            rel = path.relative_to(ROOT).as_posix()
            try:
                if kind == "case":
                    meta, body = yaml.safe_load(path.read_text(encoding="utf-8")) or {}, ""
                else:
                    meta, body = parse_markdown(path)
            except (ValueError, yaml.YAMLError) as e:
                errors.append(f"{rel}: cannot parse ({e})")
                continue
            doc_id = meta.get("id")
            if doc_id != path.stem:
                errors.append(f"{rel}: id {doc_id!r} does not match file name")
            if doc_id in docs:
                errors.append(f"{rel}: duplicate id {doc_id}")
            docs[doc_id] = {"kind": kind, "path": rel, "meta": meta, "body": body,
                            "sections": set(HEADING_RE.findall(body))}
    return docs, errors
