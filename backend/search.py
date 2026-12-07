"""Command-line search over SOPs, regulations and past deviations.

    python -m backend.search "activation force too low" [--k 5] [--kind sop] [--mode bm25]
"""

import argparse
import sys

from backend.bm25 import search_bm25
from backend.dense import search_dense
from backend.hybrid import search_hybrid

MODES = {"hybrid": search_hybrid, "bm25": search_bm25, "dense": search_dense}


def main(argv=None):
    p = argparse.ArgumentParser(description="Search SOPs, regulations and past deviations.")
    p.add_argument("query")
    p.add_argument("--k", type=int, default=5, help="number of passages (default 5)")
    p.add_argument("--kind", action="append", choices=["sop", "reg", "dev"],
                   help="limit to one corpus; repeat for several")
    p.add_argument("--mode", choices=MODES, default="hybrid",
                   help="hybrid (default), bm25 (keywords only) or dense (meaning only)")
    args = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")  # Windows console: allow '§'

    hits = MODES[args.mode](args.query, k=args.k, kinds=set(args.kind) if args.kind else None)
    if not hits:
        print("No passage matches.")
    for rank, (c, score) in enumerate(hits, 1):
        snippet = " ".join(c["text"].split())[:160]
        print(f"{rank}. [{c['id']}] {c['title']} — {c['heading']}  (score {score:.4f})")
        print(f"   {snippet}...\n")


if __name__ == "__main__":
    main()
