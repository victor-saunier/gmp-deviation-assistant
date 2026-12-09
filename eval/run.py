"""Run the agent on the held-out eval cases and score the drafts.

    python -m eval.run [--provider groq] [--cases EVAL-001 EVAL-004] [--out DIR]

Each case's draft and run metadata go to <out>/raw/EVAL-xxx.json as soon as it finishes.
A case that already has a raw file is skipped, so after the free daily quota runs out, the
same command the next day carries on where it stopped. Delete a raw file to redo that case.
The agent never sees a case's `expected` labels (it keeps only the intake fields).
"""

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import openai

from backend.agent import investigate, prompt_version
from backend.llm import CACHE_DIR, LLM, PROVIDERS, QuotaError
from eval.score import ROOT, load_cases, markdown, write_report


class NoNetwork:
    """--offline (CI): every LLM answer must come from the cache. A miss stops the run, so a
    replay never calls an API and never passes on answers it does not have."""

    def __init__(self):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **request):
        raise RuntimeError("cache miss in --offline mode: the committed answers do not match "
                           "this run (prompt, tools or retrieved passages changed)")


def run(cases, llm, out):
    """Draft every case not done yet. Returns False if the quota ran out before the end."""
    raw_dir = Path(out) / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    for case in cases:
        path = raw_dir / f"{case['id']}.json"
        if path.exists():
            continue
        try:
            draft, meta = investigate(case, llm)
        except QuotaError as e:
            print(f"{case['id']}: stopped, {e}")
            return False
        except openai.APIError as e:  # e.g. 413 request too large: recorded, never dropped
            draft, meta = None, {"provider": llm.provider, "model": llm.model, "error": str(e)}
        path.write_text(json.dumps({"case": case["id"],
                                    "draft": draft.model_dump() if draft else None,
                                    "run": meta}, indent=2, ensure_ascii=False, default=str),
                        encoding="utf-8")
        print(f"{case['id']}: {'draft' if draft else 'FAILED'} ({meta.get('error') or 'ok'})")
    return True


def main(argv=None):
    p = argparse.ArgumentParser(description="Run the evaluation on the held-out cases.")
    p.add_argument("--provider", choices=PROVIDERS, help="overrides LLM_PROVIDER in .env")
    p.add_argument("--cases", nargs="*", help="case IDs (default: all 30)")
    p.add_argument("--out", type=Path,
                   help="run folder (default: eval/results/<provider>-<prompt version>)")
    p.add_argument("--cache-dir", type=Path, default=CACHE_DIR, help="LLM answer cache")
    p.add_argument("--offline", action="store_true",
                   help="replay from the cache only; a cache miss is an error (CI)")
    args = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    llm = LLM(args.provider, cache_dir=args.cache_dir,
              client=NoNetwork() if args.offline else None)
    out = args.out or ROOT / "eval" / "results" / f"{llm.provider}-{prompt_version()}"
    cases = load_cases(set(args.cases or []))
    if not run(cases, llm, out):
        print(f"Quota used up. Run the same command later to continue ({out}).")
        return 2
    print(markdown(write_report(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
