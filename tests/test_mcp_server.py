"""MCP server, driven through a real in-process MCP client: no network, no LLM. The search
tests need the embedding model; the others use a temporary database built by the review API."""
import hashlib
import json
import sqlite3
from pathlib import Path

import anyio
import pytest
from mcp import Client

from backend import mcp_server
from tests.test_api import drafted, make  # noqa: F401  (make is a fixture)

TOOLS = {"search_sops", "search_past_deviations", "get_deviation", "get_audit_trail"}


def call(name, arguments):
    async def go():
        async with Client(mcp_server.mcp) as client:
            return await client.call_tool(name, arguments)
    return anyio.run(go)


def log_lines(log):
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


@pytest.fixture
def env(make, tmp_path, monkeypatch):  # noqa: F811
    """A database with one drafted and approved deviation; APP_DB and MCP_LOG point to it.
    Returns (deviation ID, database path, log path)."""
    client, path = make()
    dev_id = drafted(client)
    assert client.post(f"/api/deviations/{dev_id}/decision",
                       json={"reviewer": "A. Martin", "action": "approve"}).status_code == 201
    log = tmp_path / "mcp_calls.jsonl"
    monkeypatch.setenv("APP_DB", path)
    monkeypatch.setenv("MCP_LOG", str(log))
    return dev_id, path, log


def test_only_the_four_read_only_tools_exist():
    async def go():
        async with Client(mcp_server.mcp) as client:
            return (await client.list_tools()).tools
    tools = anyio.run(go)
    assert {t.name for t in tools} == TOOLS
    assert all(t.annotations.read_only_hint and not t.annotations.destructive_hint
               for t in tools)


def test_the_database_connection_refuses_writes(env):
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        mcp_server._connect().execute("DELETE FROM deviations")


def test_get_deviation_returns_drafts_decisions_and_cited_passages(env):
    dev_id, path, log = env
    before = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    r = call("get_deviation", {"deviation_id": dev_id})
    assert not r.is_error
    out = r.structured_content
    assert out["deviation"]["id"] == dev_id
    assert len(out["drafts"]) == 1 and out["decisions"][0]["action"] == "approve"
    sop = next(p for p in out["passages"] if p["passage_id"] == "SOP-002 §5.1")
    assert sop["doc_id"] == "SOP-002" and sop["section"] == "5.1" and sop["text"]
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == before  # nothing written
    assert log_lines(log)[-1] | {"ts": None} == {
        "ts": None, "tool": "get_deviation", "arguments": {"deviation_id": dev_id},
        "n_results": 1, "ok": True, "error": None}


def test_get_audit_trail_returns_entries_and_chain_check(env):
    dev_id, _, log = env
    out = call("get_audit_trail", {"deviation_id": dev_id}).structured_content
    events = [e["event"] for e in out["entries"]]
    assert events[0] == "deviation_created" and events[-1] == "review_decision"
    assert out["chain_check"]["ok"] and out["chain_check_scope"] == "whole audit trail"
    assert all(e["hash"] for e in out["entries"])  # each entry carries its own fingerprint
    assert log_lines(log)[-1]["n_results"] == len(events)


@pytest.mark.parametrize("name, arguments, message", [
    ("search_sops", {"query": "  "}, "must not be empty"),
    ("search_sops", {"query": "x" * 501}, "too long"),
    ("search_past_deviations", {"query": "label", "k": 0}, "between 1 and 10"),
    ("search_past_deviations", {"query": "label", "k": 11}, "between 1 and 10"),
    ("get_deviation", {"deviation_id": "../app.db"}, "bad deviation ID"),
    ("get_deviation", {"deviation_id": "DEV-2026-001; DROP TABLE x"}, "bad deviation ID"),
    ("get_deviation", {"deviation_id": "DEV-2026-999"}, "not in the review database"),
    ("get_deviation", {"deviation_id": "DEV-2024-003"}, "use search_past_deviations"),
    ("get_audit_trail", {"deviation_id": "dev-2026-001"}, "bad deviation ID"),
])
def test_bad_inputs_are_rejected_with_a_clear_error_and_logged(env, name, arguments, message):
    _, _, log = env
    r = call(name, arguments)
    assert r.is_error and message in r.content[0].text
    last = log_lines(log)[-1]
    assert last["tool"] == name and arguments.items() <= last["arguments"].items()
    assert not last["ok"] and message in last["error"] and last["n_results"] == 0


def test_write_tools_do_not_exist(env):
    r = call("create_deviation", {"description": "x"})
    assert r.is_error


@pytest.mark.model
@pytest.mark.parametrize("name, kinds", [("search_sops", ("SOP-", "REG-")),
                                         ("search_past_deviations", ("DEV-",))])
def test_search_returns_sources_and_full_passage_text(env, name, kinds):
    from backend.chunks import get_section
    _, _, log = env
    out = call(name, {"query": "smeared expiry date on cartons", "k": 3}).structured_content
    assert out["n_results"] == len(out["results"]) == 3
    for hit in out["results"]:
        assert hit["doc_id"].startswith(kinds)
        assert hit["passage_id"] == f"{hit['doc_id']} §{hit['section']}"
        assert hit["text"] == get_section(hit["passage_id"])["text"]  # exact, not a snippet
    assert log_lines(log)[-1] | {"ts": None} == {
        "ts": None, "tool": name, "arguments": {"query": "smeared expiry date on cartons", "k": 3},
        "n_results": 3, "ok": True, "error": None}
