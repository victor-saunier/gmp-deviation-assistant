"""Demo preparation: seeds the demo deviations through the API, and the tamper command is
caught by the chain check. Fake LLM, temporary database."""
from fastapi.testclient import TestClient

from backend.api import create_app
from backend.demo import DEMOS, seed, tamper
from tests.test_api import good_run


def test_seed_then_tamper_is_detected(tmp_path, capsys):
    path = str(tmp_path / "app.db")
    seed(path, llm_factory=good_run)
    client = TestClient(create_app(path, llm_factory=good_run))
    rows = client.get("/api/deviations").json()
    assert len(rows) == len(DEMOS) == 3
    assert {r["status"] for r in rows} == {"draft_ready"}  # left for a person to review
    assert client.get("/api/audit/verify").json()["ok"]
    tamper(path, 3)
    result = client.get("/api/audit/verify").json()
    assert (result["ok"], result["broken_seq"]) == (False, 3)
