"""Validate the data corpora and print summary tables for review.

Usage:  .venv\\Scripts\\python scripts\\check_data.py
Exit code 1 if any check fails. tests/test_data.py runs the same validate().
"""

import re
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SOPS = ROOT / "data" / "sops"
REGS = ROOT / "data" / "regulations"
DEVS = ROOT / "data" / "deviations_history"
INDEXED = (SOPS, REGS, DEVS)  # the only folders retrieval will ever index
CASES = ROOT / "eval" / "cases"

SEVERITIES = ("minor", "major", "critical")
CAUSES = ("Man", "Machine", "Method", "Material", "Measurement", "Environment")
AREAS = (
    "incoming_inspection", "assembly", "functional_testing", "packaging",
    "line_clearance", "environmental_monitoring", "calibration", "documentation",
)
SOP_AREAS = AREAS + ("quality_system",)
BANNED = (
    "novartis", "sandoz", "roche", "genentech", "sanofi", "pfizer", "novo nordisk",
    "eli lilly", "amgen", "ypsomed", "becton dickinson", "astrazeneca", "merck",
)
REQUIRED = {
    "sop": {"id", "title", "version", "effective_date", "area", "fictional"},
    "reg": {"id", "title", "version", "source_url", "fictional"},
    "dev": {"id", "date", "area", "product", "batch", "severity", "root_cause_category",
            "related_sops", "reporter", "status", "version", "fictional"},
    "case": {"id", "date", "area", "product", "batch", "description", "immediate_actions",
             "reporter", "expected", "fictional"},
    "expected": {"severity", "root_cause_category", "should_abstain", "abstain_reason",
                 "required_docs", "expected_similar", "rationale"},
}
DEV_SECTIONS = ["1", "2", "3", "4", "5", "6"]
LEAK_NGRAM = 12  # an eval description may not share this many consecutive words with history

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
               (CASES, "case", "*.yaml")]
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


def check_ref(docs, ref_doc, ref_sec, where, errors):
    target = docs.get(ref_doc)
    if target is None or target["kind"] == "case":
        errors.append(f"{where}: reference to unknown document {ref_doc}")
    elif ref_sec and ref_sec not in target["sections"]:
        errors.append(f"{where}: {ref_doc} has no section §{ref_sec}")


def check_refs_in_text(docs, text, where, errors):
    for ref_doc, ref_sec in REF_RE.findall(text or ""):
        check_ref(docs, ref_doc, ref_sec, where, errors)


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def ngrams(tokens, n):
    return {tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def validate():
    """Return a list of error strings; empty means all checks pass."""
    docs, errors = load()

    for d in docs.values():
        meta, where, kind = d["meta"], d["path"], d["kind"]
        missing = REQUIRED[kind] - meta.keys()
        if missing:
            errors.append(f"{where}: missing keys {sorted(missing)}")
            continue
        if meta["fictional"] is not True:
            errors.append(f"{where}: 'fictional: true' is required")
        if kind != "case" and "(fictional)" not in d["body"]:
            errors.append(f"{where}: body must contain the '(fictional)' banner")
        if kind != "case":
            check_refs_in_text(docs, d["body"], where, errors)

        if kind == "sop" and meta["area"] not in SOP_AREAS:
            errors.append(f"{where}: area {meta['area']!r} not in {SOP_AREAS}")

        if kind == "dev":
            if meta["area"] not in AREAS:
                errors.append(f"{where}: area {meta['area']!r} not in {AREAS}")
            if meta["severity"] not in SEVERITIES:
                errors.append(f"{where}: severity {meta['severity']!r} not in {SEVERITIES}")
            if meta["root_cause_category"] not in CAUSES:
                errors.append(f"{where}: root_cause_category not in {CAUSES}")
            if meta["status"] != "closed":
                errors.append(f"{where}: past deviations must have status 'closed'")
            for ref in meta["related_sops"] or []:
                check_refs_in_text(docs, ref, where, errors)
            top = sorted(s for s in d["sections"] if "." not in s)
            if top != DEV_SECTIONS:
                errors.append(f"{where}: sections must be exactly 1-6, found {top}")

        if kind == "case":
            if meta["area"] not in AREAS:
                errors.append(f"{where}: area {meta['area']!r} not in {AREAS}")
            exp = meta["expected"] or {}
            missing = REQUIRED["expected"] - exp.keys()
            if missing:
                errors.append(f"{where}: expected block missing {sorted(missing)}")
                continue
            if exp["should_abstain"]:
                if exp["root_cause_category"] is not None or not exp["abstain_reason"]:
                    errors.append(f"{where}: abstain case needs null root cause + abstain_reason")
                if exp["severity"] not in (None, *SEVERITIES):
                    errors.append(f"{where}: severity must be null or {SEVERITIES}")
            else:
                if exp["severity"] not in SEVERITIES:
                    errors.append(f"{where}: severity {exp['severity']!r} not in {SEVERITIES}")
                if exp["root_cause_category"] not in CAUSES:
                    errors.append(f"{where}: root_cause_category not in {CAUSES}")
            for ref in exp["required_docs"] or []:
                check_refs_in_text(docs, ref, where, errors)
            for dev_id in exp["expected_similar"] or []:
                if docs.get(dev_id, {}).get("kind") != "dev":
                    errors.append(f"{where}: expected_similar {dev_id} is not a past deviation")
            check_refs_in_text(docs, exp["rationale"], where, errors)

    # Banned real-company names, anywhere in data/ or eval/
    for folder in (ROOT / "data", ROOT / "eval"):
        for path in folder.rglob("*"):
            if path.is_file() and path.suffix in (".md", ".yaml", ".yml", ".json"):
                text = path.read_text(encoding="utf-8").lower()
                for name in BANNED:
                    if re.search(rf"\b{re.escape(name)}\b", text):
                        errors.append(f"{path.relative_to(ROOT).as_posix()}: banned name {name!r}")

    # Leakage guard: eval cases must never reach the indexed folders
    for folder in INDEXED:
        for path in folder.rglob("*"):
            if path.is_file() and ("EVAL-" in path.name
                                   or "EVAL-" in path.read_text(encoding="utf-8")):
                errors.append(f"{path.relative_to(ROOT).as_posix()}: eval case leaked into index")
    history = {i: ngrams(words(d["body"]), LEAK_NGRAM)
               for i, d in docs.items() if d["kind"] == "dev"}
    for d in docs.values():
        if d["kind"] != "case":
            continue
        grams = ngrams(words(d["meta"].get("description", "")), LEAK_NGRAM)
        for dev_id, dev_grams in history.items():
            if grams & dev_grams:
                errors.append(f"{d['path']}: description copies text from {dev_id}")
    return errors


def print_table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("|" + "---|" * len(headers))
    for row in rows:
        print("| " + " | ".join(str(c) for c in row) + " |")
    print()


def print_counts(title, pairs):
    """pairs = [(severity, cause)]; prints a severity x cause matrix."""
    counts = Counter(pairs)
    sevs = [*SEVERITIES, None] if any(s is None for s, _ in pairs) else list(SEVERITIES)
    causes = [*CAUSES, None] if any(c is None for _, c in pairs) else list(CAUSES)
    print(f"### {title} (n={len(pairs)})")
    rows = [[s or "-", *(counts[(s, c)] for c in causes),
             sum(counts[(s, c)] for c in causes)] for s in sevs]
    rows.append(["total", *(sum(counts[(s, c)] for s in sevs) for c in causes), len(pairs)])
    print_table(["severity", *(c or "abstain" for c in causes), "total"], rows)


def summary():
    docs, _ = load()
    by_kind = {k: [d for d in docs.values() if d["kind"] == k]
               for k in ("sop", "reg", "dev", "case")}

    print(f"## SOPs and regulations ({len(by_kind['sop'])} SOPs, {len(by_kind['reg'])} regs)")
    print_table(["id", "title", "version", "sections"],
                [[d["meta"].get("id"), d["meta"].get("title"), d["meta"].get("version"),
                  len(d["sections"])] for d in by_kind["sop"] + by_kind["reg"]])

    print(f"## Past deviations ({len(by_kind['dev'])})")
    devs = by_kind["dev"]
    print_table(["id", "date", "area", "severity", "6M", "related_sops"],
                [[m.get("id"), m.get("date"), m.get("area"), m.get("severity"),
                  m.get("root_cause_category"), ", ".join(m.get("related_sops") or [])]
                 for m in (d["meta"] for d in devs)])
    if devs:
        print_counts("Past deviations: severity x 6M",
                     [(d["meta"].get("severity"), d["meta"].get("root_cause_category"))
                      for d in devs])

    print(f"## Eval cases ({len(by_kind['case'])})")
    cases = [(d["meta"], d["meta"].get("expected") or {}) for d in by_kind["case"]]
    print_table(["id", "area", "severity", "6M", "abstain", "required_docs", "similar"],
                [[m.get("id"), m.get("area"), e.get("severity"), e.get("root_cause_category"),
                  e.get("should_abstain"), ", ".join(e.get("required_docs") or []),
                  ", ".join(e.get("expected_similar") or [])] for m, e in cases])
    if cases:
        print_counts("Eval cases: severity x 6M",
                     [(e.get("severity"), e.get("root_cause_category")) for _, e in cases])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows console: allow '§'
    summary()
    errs = validate()
    print(f"## Checks: {'PASS' if not errs else f'{len(errs)} error(s)'}")
    for err in errs:
        print(f"- {err}")
    sys.exit(1 if errs else 0)
