"""Command line: draft an investigation for one deviation report (YAML intake fields).

    python -m backend.draft examples/DEMO-001.yaml [--provider groq]

Prints the validated InvestigationDraft and the run metadata as JSON. Any field outside the
intake fields (such as an eval case's `expected` labels) is dropped before the LLM sees it.
"""

import argparse
import json
import sys
from pathlib import Path

import yaml

from backend.agent import investigate
from backend.llm import LLM, PROVIDERS


def main(argv=None):
    p = argparse.ArgumentParser(description="Draft a deviation investigation.")
    p.add_argument("deviation", type=Path, help="YAML file with the intake fields")
    p.add_argument("--provider", choices=PROVIDERS, help="overrides LLM_PROVIDER in .env")
    args = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")  # Windows console: allow '§'

    deviation = yaml.safe_load(args.deviation.read_text(encoding="utf-8"))
    draft, run = investigate(deviation, LLM(args.provider))
    print(json.dumps({"deviation": deviation.get("id"),
                      "draft": draft.model_dump() if draft else None, "run": run},
                     indent=2, ensure_ascii=False, default=str))
    return 0 if draft else 1


if __name__ == "__main__":
    sys.exit(main())
