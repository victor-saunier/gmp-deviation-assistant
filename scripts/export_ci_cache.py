"""Copy the cached LLM answers of the CI cases from .llm_cache/ to the committed eval/ci_cache/.

    python scripts/export_ci_cache.py

Run it after the baseline has drafted those cases. CI replays them with `--offline`.
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests.test_ci_replay import BASELINE, CI_CACHE, CI_CASES

run = json.loads((BASELINE / f"{CI_CASES[0]}.json").read_text(encoding="utf-8"))["run"]
CI_CACHE.mkdir(exist_ok=True)
copied = 0
for path in (ROOT / ".llm_cache").glob("*.json"):
    request = json.loads(path.read_text(encoding="utf-8"))["request"]
    if (request["model"], request["prompt_version"]) != (run["model"], run["prompt_version"]):
        continue
    messages = request["messages"]
    first_user = next((m.get("content") or "" for m in messages if m["role"] == "user"), "")
    if any(first_user.startswith(f"id: {case}\n") for case in CI_CASES):
        shutil.copy(path, CI_CACHE / path.name)
        copied += 1
print(f"{copied} cached answers copied to {CI_CACHE}")
