"""CI subset: replay 5 eval cases from committed cached answers, with no network and no key.

The replay re-runs retrieval, so it also proves the search returns exactly the same passages
on Linux as on Windows (any difference changes the cache key and fails the run).
"""
import json

import pytest

from backend.llm import LLM, PROVIDERS, ROOT
from eval.run import NoNetwork, run
from eval.score import load_cases

CI_CASES = ["EVAL-001", "EVAL-004", "EVAL-006", "EVAL-013", "EVAL-028"]  # fixed before results
CI_CACHE = ROOT / "eval" / "ci_cache"
BASELINE = ROOT / "eval" / "results" / "ollama-investigation_v3" / "raw"  # current local baseline


@pytest.mark.model
def test_ci_cases_replay_to_the_committed_baseline(tmp_path, monkeypatch):
    baseline = {c: json.loads((BASELINE / f"{c}.json").read_text(encoding="utf-8"))
                for c in CI_CASES}
    provider, model = (baseline[CI_CASES[0]]["run"][k] for k in ("provider", "model"))
    monkeypatch.setenv(PROVIDERS[provider][2], model)
    monkeypatch.delenv("OLLAMA_REASONING_EFFORT", raising=False)  # the baseline ran without it
    monkeypatch.setenv("PROMPT_VERSION", "investigation_v3")  # the committed baseline is v3
    llm = LLM(provider, cache_dir=CI_CACHE, client=NoNetwork())
    assert run(load_cases(set(CI_CASES)), llm, tmp_path)
    for case in CI_CASES:
        replay = json.loads((tmp_path / "raw" / f"{case}.json").read_text(encoding="utf-8"))
        assert replay["draft"] == baseline[case]["draft"], case
        assert replay["run"]["cached"] is True
