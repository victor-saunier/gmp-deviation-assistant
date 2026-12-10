import pytest


@pytest.fixture(autouse=True)
def agent_v3(monkeypatch):
    """Agent tests script the v3 loop (no triage call, no case file) unless a test sets its own
    PROMPT_VERSION; the app default is v4.4."""
    monkeypatch.setenv("PROMPT_VERSION", "investigation_v3")
