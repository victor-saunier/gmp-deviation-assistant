"""LLM-as-judge for the citation support rate (SPEC §5): does each cited passage back its claim?

    python -m eval.judge eval/results/ollama-investigation_v2               # judge every draft
    python -m eval.judge eval/results/ollama-investigation_v2 --sample 20   # spot-check sheet
    python -m eval.judge eval/results/ollama-investigation_v2 --agreement   # you vs the judge

The judge is a different model from the one that wrote the drafts (JUDGE_MODEL in .env), so
a model never grades its own work. One request per draft (split if the passages are long),
cached like every LLM call. The code check in the agent only proves a cited passage was
retrieved; the judge reads it.
"""

import argparse
import csv
import json
import os
import random
import sys
from pathlib import Path

from backend.chunks import get_section
from backend.llm import CACHE_DIR, LLM, PROVIDERS, ROOT, QuotaError
from backend.schema import REPORT

JUDGE_PROMPT = "judge_v1"
MAX_CHARS = 6000  # passage text per request: keeps it under Groq's 8K-token request limit
VERDICTS = ("supported", "partial", "unsupported")
SHEET = "spot_check.csv"


def claim_pairs(draft):
    """(claim text, citation ID) for every citation in a draft."""
    claims = [draft.get("severity_justification"), draft.get("root_cause_hypothesis"),
              *({"text": f"{c['type']} action: {c['action']}", "citations": c["citations"]}
                for c in draft.get("proposed_capa", []))]
    return [(c["text"], cid) for c in claims if c for cid in c["citations"]]


def _ask(llm, case, batch):
    report = (f"Deviation report:\n{case['description'].strip()}\n"
              f"Immediate actions: {case.get('immediate_actions', '').strip()}\n\n")
    numbered = "\n\n".join(f"Pair {n}\nClaim: {claim}\nCited passage ({cid}): {text}"
                           for n, (claim, cid, text) in enumerate(batch, 1))
    messages = [{"role": "system",
                 "content": (ROOT / "prompts" / f"{JUDGE_PROMPT}.md").read_text(encoding="utf-8")},
                {"role": "user", "content": report + numbered}]
    message, _, _ = llm.chat(messages, prompt_version=JUDGE_PROMPT)
    text = message.get("content") or ""
    try:
        verdicts = json.loads(text[text.find("{"):text.rfind("}") + 1])["verdicts"]
        by_n = {v["n"]: v for v in verdicts if v.get("verdict") in VERDICTS}
    except (ValueError, KeyError, TypeError, AttributeError):
        by_n = {}
    return [by_n.get(n, {"verdict": None, "reason": "judge gave no usable verdict"})
            for n in range(1, len(batch) + 1)]


def judge_draft(case, draft, llm):
    """One row per citation: claim, citation, verdict (None if the judge failed), reason."""
    rows, batch, size = [], [], 0
    report = f"{case['description'].strip()}\n{case.get('immediate_actions', '').strip()}"
    for claim, cid in claim_pairs(draft):
        section = {"text": report} if cid == REPORT else get_section(cid)  # v4.5: the report
        if section is None:  # the agent's grounding check makes this rare
            rows.append({"claim": claim, "citation": cid, "verdict": "unsupported",
                         "reason": "citation ID does not exist"})
            continue
        if batch and size + len(section["text"]) > MAX_CHARS:
            rows += _rows(batch, _ask(llm, case, batch))
            batch, size = [], 0
        batch.append((claim, cid, section["text"]))
        size += len(section["text"])
    if batch:
        rows += _rows(batch, _ask(llm, case, batch))
    return rows


def _rows(batch, verdicts):
    return [{"claim": claim, "citation": cid, "verdict": v["verdict"], "reason": v.get("reason")}
            for (claim, cid, _), v in zip(batch, verdicts)]


def judge_run(run_dir, llm):
    """Judge every non-abstaining draft in run_dir; writes and returns judge.json."""
    from eval.score import load_cases  # here, not at the top: score imports this module
    run_dir = Path(run_dir)
    raws = {p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((run_dir / "raw").glob("*.json"))}
    pairs = []
    for case in load_cases(set(raws)):
        draft = raws[case["id"]]["draft"]
        if draft and not draft["insufficient_evidence"]:
            for i, row in enumerate(judge_draft(case, draft, llm), 1):
                pairs.append({"id": f"{case['id']}#{i}", "case": case["id"], **row})
    result = {"judge": {"provider": llm.provider, "model": llm.model,
                        "prompt_version": JUDGE_PROMPT}, "pairs": pairs}
    (run_dir / "judge.json").write_text(json.dumps(result, indent=2, ensure_ascii=False),
                                        encoding="utf-8")
    return result


def support_summary(pairs, split=True):
    judged = [p for p in pairs if p["verdict"]]
    counts = {v: sum(p["verdict"] == v for p in judged) for v in VERDICTS}
    out = {**counts, "n": len(judged), "judge_failed": len(pairs) - len(judged),
           "rate": round(counts["supported"] / len(judged), 3) if judged else None}
    if split and any(p["citation"] == REPORT for p in pairs):
        # v4.5: facts quoted from the report are easy to support; the rate on documents alone
        # is the one to compare with earlier versions
        out["documents_only"] = support_summary([p for p in pairs if p["citation"] != REPORT],
                                                split=False)
    return out


def write_sheet(run_dir, n, seed=0):
    """A blind sheet of n random pairs for the manual spot-check (no judge verdicts in it)."""
    pairs = [p for p in json.loads((Path(run_dir) / "judge.json").read_text(encoding="utf-8"))
             ["pairs"] if p["citation"] != REPORT]  # the sheet checks document passages
    sample = sorted(random.Random(seed).sample(pairs, min(n, len(pairs))), key=lambda p: p["id"])
    path = Path(run_dir) / SHEET
    with path.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: Excel shows '§'
        w = csv.writer(f, delimiter=";")  # ";": Excel with French/Swiss settings splits on it
        w.writerow(["id", "claim", "citation", "passage", "your_verdict"])
        for p in sample:
            w.writerow([p["id"], p["claim"], p["citation"], get_section(p["citation"])["text"], ""])
    return path


def agreement(run_dir):
    """Compare the filled-in sheet with the judge. None until the sheet has verdicts."""
    run_dir = Path(run_dir)
    if not (run_dir / SHEET).exists() or not (run_dir / "judge.json").exists():
        return None
    judge = {p["id"]: p["verdict"] for p in
             json.loads((run_dir / "judge.json").read_text(encoding="utf-8"))["pairs"]}
    with (run_dir / SHEET).open(encoding="utf-8-sig") as f:
        human = {r["id"]: r["your_verdict"].strip().lower()
                 for r in csv.DictReader(f, delimiter=";")
                 if r["your_verdict"].strip().lower() in VERDICTS}
    if not human:
        return None
    same = [i for i in human if judge.get(i) == human[i]]
    return {"agree": len(same), "n": len(human), "rate": round(len(same) / len(human), 3),
            "disagreements": [{"id": i, "you": human[i], "judge": judge.get(i)}
                              for i in human if i not in same]}


def main(argv=None):
    p = argparse.ArgumentParser(description="Judge whether cited passages support claims.")
    p.add_argument("run_dir", type=Path)
    p.add_argument("--provider", choices=PROVIDERS, help="overrides LLM_PROVIDER in .env")
    p.add_argument("--sample", type=int, help="write a blind spot-check sheet of N pairs")
    p.add_argument("--agreement", action="store_true", help="compare the sheet with the judge")
    args = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if args.sample:
        print(f"Fill in the your_verdict column ({', '.join(VERDICTS)}): "
              f"{write_sheet(args.run_dir, args.sample)}")
        return 0
    if args.agreement:
        print(json.dumps(agreement(args.run_dir), indent=2, ensure_ascii=False))
        return 0

    llm = LLM(args.provider, cache_dir=CACHE_DIR)
    llm.model = os.getenv("JUDGE_MODEL")
    if not llm.model:
        raise SystemExit("Set JUDGE_MODEL in .env (a different model from the one judged).")
    first = next((args.run_dir / "raw").glob("*.json"))
    if json.loads(first.read_text(encoding="utf-8"))["run"].get("model") == llm.model:
        raise SystemExit("JUDGE_MODEL is the model that wrote the drafts: pick another one.")
    try:
        result = judge_run(args.run_dir, llm)
    except QuotaError as e:
        print(f"Stopped: {e}\nRun the same command later; judged drafts come from the cache.")
        return 2
    print(json.dumps(support_summary(result["pairs"]), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
