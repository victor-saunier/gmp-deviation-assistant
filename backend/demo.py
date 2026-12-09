"""Prepare the review app for a demo, so nobody waits for the model during a call.

    python -m backend.demo                 # record DEMO-001..003 and draft them (about 3 min
                                           # the first time with the local model, instant after:
                                           # answers are cached in .llm_cache/)
    python -m backend.demo --provider groq # use another provider than LLM_PROVIDER in .env
    python -m backend.demo --fresh         # first move app.db aside (to app.db.<time>.bak)
    python -m backend.demo --tamper 3      # change audit entry #3 behind the app's back, to
                                           # show that "Verify chain" detects it

The deviations go through the same API code as the browser (FastAPI's in-process test
client), so they get the same audit entries. The drafts are then left for a person to review.
"""

import argparse
import datetime as dt
import shutil
import sys
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from backend import db
from backend.api import create_app
from backend.llm import LLM, ROOT

DEMOS = sorted((ROOT / "examples").glob("DEMO-*.yaml"))
FIELDS = ("date", "area", "product", "batch", "reporter", "description", "immediate_actions")


def seed(path, provider=None, llm_factory=None):
    client = TestClient(create_app(path, llm_factory=llm_factory or (lambda: LLM(provider))))
    for file in DEMOS:
        case = yaml.safe_load(file.read_text(encoding="utf-8"))
        intake = {k: str(case.get(k) or "").strip() for k in FIELDS}
        dev = client.post("/api/deviations", json=intake).json()
        print(f"{file.stem} -> {dev['id']}: drafting...", flush=True)
        client.post(f"/api/deviations/{dev['id']}/investigate")  # runs before it returns
        detail = client.get(f"/api/deviations/{dev['id']}").json()
        run, draft = detail["draft"]["run"], detail["draft"]["draft"]
        if draft is None:
            print(f"   failed: {detail['draft']['error']}")
        elif draft["insufficient_evidence"]:
            print(f"   abstained ({run.get('latency_s')} s)")
        else:
            print(f"   {draft['severity']} / {draft['root_cause_category']} "
                  f"({run.get('latency_s')} s{', cached' if run.get('cached') else ''})")
    print(client.get("/api/audit/verify").json())


def tamper(path, seq):
    """What someone with direct access to the database file could do: switch the triggers
    off, rewrite who did something, switch them back on. Only for demonstrating detection."""
    with db.connect(path) as con:
        row = con.execute("SELECT actor FROM audit_log WHERE seq = ?", (seq,)).fetchone()
        if row is None:
            sys.exit(f"no audit entry #{seq}")
        con.execute("DROP TRIGGER audit_no_update")
        con.execute("UPDATE audit_log SET actor = ? WHERE seq = ?",
                    (f"{row['actor']} (edited)", seq))
    db.init(path)  # puts the triggers back
    print(f"Audit entry #{seq}: actor changed from {row['actor']!r}. Now click 'Verify chain'.")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--provider", help="gemini, groq or ollama (default: LLM_PROVIDER in .env)")
    p.add_argument("--fresh", action="store_true", help="start from an empty database")
    p.add_argument("--tamper", type=int, metavar="SEQ", help="edit one audit entry, then stop")
    args = p.parse_args(argv)
    path = db.db_path()
    if args.tamper:
        return tamper(path, args.tamper)
    if args.fresh and Path(path).exists():
        stamp = dt.datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
        for suffix in ("", "-wal", "-shm"):
            if Path(path + suffix).exists():
                shutil.move(path + suffix, f"{path}.{stamp}.bak{suffix}")
        print(f"Previous database kept as {path}.{stamp}.bak")
    seed(path, args.provider)


if __name__ == "__main__":
    main()
