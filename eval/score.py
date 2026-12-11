"""Score an evaluation run: compare each raw draft with the case's hidden `expected` labels.

    python -m eval.score eval/results/ollama-investigation_v2

Rules (fixed before any result was seen, see eval/README.md):
- severity and 6M accuracy: over the answerable cases; a false abstention or a failed run
  counts as wrong;
- abstention correctness: over the cases that should abstain; a failed run counts as wrong;
- required-document recall: over the answerable cases, at document level (an abstain draft
  has no claims, so it cites nothing);
- similar-deviation recall: optional extra, over the cases that list expected_similar.
"""

import datetime
import json
import statistics
import sys
from pathlib import Path

import yaml

from backend.agent import quote_checks, report_text
from backend.schema import InvestigationDraft
from eval.judge import agreement, support_summary

ROOT = Path(__file__).resolve().parents[1]
CASES_DIR = ROOT / "eval" / "cases"
PRACTICE_DIR = ROOT / "examples" / "practice"  # development set, for trying changes
HELDOUT_DIR = ROOT / "eval" / "heldout"  # final check set, run once at the end


def load_cases(ids=None):
    """Eval cases (all 30 by default). Practice and held-out cases only when asked for by ID."""
    paths = sorted(CASES_DIR.glob("EVAL-*.yaml")) + (
        sorted(PRACTICE_DIR.glob("*.yaml")) + sorted(HELDOUT_DIR.glob("*.yaml")) if ids else [])
    cases = [yaml.safe_load(p.read_text(encoding="utf-8")) for p in paths]
    return [c for c in cases if not ids or c["id"] in ids]


def cited_docs(draft):
    """Document IDs cited anywhere in the draft: 'SOP-002 §5.1' -> 'SOP-002'."""
    claims = [draft.get("severity_justification"), draft.get("root_cause_hypothesis"),
              *draft.get("proposed_capa", [])]
    return {cid.split(" §")[0] for c in claims if c for cid in c["citations"]}


def score_case(expected, draft):
    """One case -> its row of results. draft is a dict, or None when the run failed."""
    abstained = bool(draft and draft["insufficient_evidence"])
    row = {"failed": draft is None, "abstained": abstained,
           "severity": draft and draft.get("severity"),
           "root_cause_category": draft and draft.get("root_cause_category")}
    if expected["should_abstain"]:
        row["abstain_ok"] = abstained
        return row
    answered = draft is not None and not abstained
    row["false_abstention"] = abstained
    row["severity_ok"] = answered and draft["severity"] == expected["severity"]
    row["cause_ok"] = answered and draft["root_cause_category"] == expected["root_cause_category"]
    required = set(expected["required_docs"])
    row["doc_recall"] = len(required & cited_docs(draft)) / len(required) if answered else 0.0
    if expected.get("expected_similar"):
        wanted = set(expected["expected_similar"])
        found = set(draft["similar_past_deviations"]) if answered else set()
        row["similar_recall"] = len(wanted & found) / len(wanted)
    return row


def _share(rows, key):
    hits = sum(bool(r[key]) for r in rows)
    return {"hits": hits, "n": len(rows), "rate": round(hits / len(rows), 3) if rows else None}


def _mean(rows, key):
    values = [r[key] for r in rows if r.get(key) is not None]
    return round(statistics.mean(values), 3) if values else None


def summarise(rows):
    answerable = [r for r in rows if "severity_ok" in r]
    abstain = [r for r in rows if "abstain_ok" in r]
    live = [r for r in rows if r.get("latency_s") is not None and not r.get("cached")]
    return {
        "cases": len(rows),
        "failed_runs": [r["id"] for r in rows if r["failed"]],
        "severity_accuracy": _share(answerable, "severity_ok"),
        "root_cause_accuracy": _share(answerable, "cause_ok"),
        "false_abstentions": _share(answerable, "false_abstention"),
        "abstention_correct": _share(abstain, "abstain_ok"),
        "required_doc_recall": _mean(answerable, "doc_recall"),
        "similar_recall": _mean(answerable, "similar_recall"),
        "latency_s_median": round(statistics.median(r["latency_s"] for r in live), 1)
        if live else None,
        "prompt_tokens_mean": _mean(rows, "prompt_tokens"),
        "completion_tokens_mean": _mean(rows, "completion_tokens"),
        "quotes_verified": {"hits": sum(r.get("quotes_verified", 0) for r in rows),
                            "n": sum(r.get("quotes", 0) for r in rows)},
    }


def _quote_counts(case, draft):
    """v4.5: how many citations carry a quote that code found in the cited passage."""
    if not draft:
        return {}
    checks = quote_checks(InvestigationDraft.model_validate(draft), report_text(case))
    if not any(c["quote"] for c in checks):  # versions before v4.5 write no quotes
        return {}
    return {"quotes": len(checks), "quotes_verified": sum(c["verified"] for c in checks)}


def score_run(run_dir):
    """Score every raw result in run_dir; returns {"summary", "cases", "run"}."""
    run_dir = Path(run_dir)
    raws = {p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((run_dir / "raw").glob("*.json"))}
    rows = []
    for case in load_cases(set(raws)):
        raw = raws[case["id"]]
        run = raw["run"]
        rows.append({"id": case["id"], **score_case(case["expected"], raw["draft"]),
                     "expected_severity": case["expected"]["severity"],
                     "expected_cause": case["expected"]["root_cause_category"],
                     **{k: run.get(k) for k in ("steps", "latency_s", "prompt_tokens",
                                                "completion_tokens", "cached", "error")},
                     **_quote_counts(case, raw["draft"])})
    first = next(iter(raws.values()))["run"]
    summary = summarise(rows)
    if (run_dir / "judge.json").exists():
        judged = json.loads((run_dir / "judge.json").read_text(encoding="utf-8"))
        summary["judge"] = judged["judge"]
        summary["citation_support"] = support_summary(judged["pairs"])
        summary["spot_check"] = agreement(run_dir)
    return {"run": {k: first.get(k) for k in ("provider", "model", "prompt_version")},
            "scored_on": str(datetime.datetime.now().astimezone().date()), "summary": summary, "cases": rows}


def _pct(share):
    return f"{share['hits']}/{share['n']} ({share['rate']:.0%})" if share["n"] else "n/a"


def _support_lines(s):
    if "citation_support" not in s:
        return ["| Citation support rate | not judged yet (`python -m eval.judge`) |"]
    c, j, spot = s["citation_support"], s["judge"], s["spot_check"]
    rate = f"{c['supported']}/{c['n']} ({c['rate']:.0%})" if c["n"] else "n/a"
    lines = [f"| Citation support rate (judge: `{j['model']}`, `{j['prompt_version']}`) | "
             + f"{rate}; partial {c['partial']}, unsupported {c['unsupported']} |"]
    if d := c.get("documents_only"):
        lines.append("| Citation support, documents only (without REPORT) | "
                     + (f"{d['supported']}/{d['n']} ({d['rate']:.0%})" if d["n"] else "n/a") + " |")
    if spot:
        lines.append(f"| Judge vs spot-check sheet | {spot['agree']}/{spot['n']} agree |")
    return lines


def _quote_line(s):
    q = s.get("quotes_verified") or {}
    return [(f"| Quotes found in the cited passage (code check) | {q['hits']}/{q['n']} "
             f"({q['hits'] / q['n']:.0%}) |")] if q.get("n") else []


def noise_note(s):
    """One case's weight in points, from the number of answerable cases actually scored."""
    n = s["severity_accuracy"]["n"]
    if not n:
        return f"{s['cases']} cases."
    return (f"{s['cases']} cases. Severity and root cause are scored on {n} answerable cases: "
            f"one case moves them by {100 / n:.1f} points, so small gaps are noise.")


def markdown(result):
    s, r = result["summary"], result["run"]
    lines = [f"# Evaluation: {r['provider']} `{r['model']}`, prompt `{r['prompt_version']}`", "",
             "| Metric | Result |", "|---|---|",
             f"| Severity accuracy | {_pct(s['severity_accuracy'])} |",
             f"| Root-cause (6M) accuracy | {_pct(s['root_cause_accuracy'])} |",
             f"| Abstention correct (should abstain) | {_pct(s['abstention_correct'])} |",
             f"| False abstentions (answerable) | {_pct(s['false_abstentions'])} |",
             f"| Required-document recall | {s['required_doc_recall']} |",
             f"| Similar-deviation recall (extra) | {s['similar_recall']} |",
             f"| Failed runs (no draft) | {len(s['failed_runs'])} {s['failed_runs'] or ''} |",
             f"| Median latency, live runs (s) | {s['latency_s_median']} |",
             f"| Mean tokens per draft (prompt / completion) | {s['prompt_tokens_mean']} / "
             + f"{s['completion_tokens_mean']} |",
             *_support_lines(s), *_quote_line(s),
             "", noise_note(s), "",
             "| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |",
             "|---|---|---|---|---|---|---|---|"]
    mark = {True: "✓", False: "✗", None: ""}
    for c in result["cases"]:
        expected = ("abstain" if "abstain_ok" in c
                    else f"{c['expected_severity']} / {c['expected_cause']}")
        got = ("failed" if c["failed"] else "abstain" if c["abstained"]
               else f"{c['severity']} / {c['root_cause_category']}")
        sev = mark[c.get("severity_ok", c.get("abstain_ok"))]
        docs = f"{c['doc_recall']:.0%}" if "doc_recall" in c else ""
        lines.append(f"| {c['id']} | {expected} | {got} | {sev} | {mark[c.get('cause_ok')]} | "
                     f"{docs} | {c['steps']} | {c['error'] or ''} |")
    return "\n".join(lines) + "\n"


def write_report(run_dir):
    run_dir = Path(run_dir)
    result = score_run(run_dir)
    (run_dir / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False),
                                          encoding="utf-8")
    (run_dir / "results.md").write_text(markdown(result), encoding="utf-8")
    return result


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(markdown(write_report(sys.argv[1])))
