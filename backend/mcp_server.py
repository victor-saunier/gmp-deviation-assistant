"""Read-only MCP server: lets any MCP client (for example Claude Desktop) search the knowledge
base and read deviations, drafts, decisions and the audit trail. Nothing can be written.

Run it with `python -m backend.mcp_server` (stdio transport: the client starts this process
and talks to it over stdin/stdout, so nothing else may ever print to stdout).

Read-only twice over: only these four tools exist, and the database is opened in SQLite's
read-only mode, so even a bug could not write to it.

Every call, rejected ones included, adds one JSON line to logs/mcp_calls.jsonl (or $MCP_LOG).
That log is separate from the audit trail on purpose: the audit trail is the record of who
created, drafted and approved what, and writing reads into it would need a write lock.
"""

import functools
import json
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations

from backend import audit, db
from backend.api import _decision, _draft, _passages
from backend.hybrid import search_hybrid
from backend.llm import ROOT

MAX_K = 10
MAX_QUERY = 500  # characters
ID_RE = re.compile(r"^DEV-\d{4}-\d{3}$")
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True,
                            openWorldHint=False)

mcp = MCPServer("gmp-deviation-assistant", instructions=(
    "Read-only access to a fictional site's SOPs, regulation summaries, past deviations, "
    "review records and audit trail. Every passage comes with its source and exact text."))


def log_path():
    return Path(os.environ.get("MCP_LOG") or ROOT / "logs" / "mcp_calls.jsonl")


def _log(tool, arguments, n_results, error):
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    line = {"ts": db.now(), "tool": tool, "arguments": arguments, "n_results": n_results,
            "ok": error is None, "error": error}
    with open(path, "a", encoding="utf-8") as f:  # append mode: earlier lines are never touched
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


def logged(fn):
    """Log every call of a tool: arguments, number of results, and the error if it failed."""
    @functools.wraps(fn)
    def wrapper(**arguments):
        try:
            result = fn(**arguments)
        except ToolError as e:
            _log(fn.__name__, arguments, 0, str(e))
            raise
        _log(fn.__name__, arguments, result["n_results"], None)
        return result
    return wrapper


def _connect():
    """Open the app database read-only. A missing file is an error, never a new empty db."""
    path = Path(db.db_path()).resolve()
    if not path.exists():
        raise ToolError(f"database not found at {path}")
    con = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def _check_query(query, k):
    if not query.strip():
        raise ToolError("query must not be empty")
    if len(query) > MAX_QUERY:
        raise ToolError(f"query is too long ({len(query)} characters, max {MAX_QUERY})")
    if not 1 <= k <= MAX_K:
        raise ToolError(f"k must be between 1 and {MAX_K}, got {k}")


def _check_id(deviation_id):
    if not ID_RE.match(deviation_id):
        raise ToolError(f"bad deviation ID {deviation_id!r}: expected the form DEV-2026-001")


def _hit(chunk, score):
    return {"passage_id": chunk["id"], "doc_id": chunk["doc_id"], "section": chunk["section"],
            "title": chunk["title"], "heading": chunk["heading"], "version": chunk["version"],
            "text": chunk["text"], "score": round(score, 4)}


def _search(query, k, kinds):
    _check_query(query, k)
    hits = [_hit(c, s) for c, s in search_hybrid(query, k=k, kinds=kinds)]
    return {"results": hits, "n_results": len(hits)}


@mcp.tool(annotations=READ_ONLY)
@logged
def search_sops(query: str, k: int = 5) -> dict[str, Any]:
    """Hybrid search (keywords + meaning) over the site's SOPs and the regulation summaries.
    Returns the k best sections (k from 1 to 10), each with its source and full text."""
    return _search(query, k, {"sop", "reg"})


@mcp.tool(annotations=READ_ONLY)
@logged
def search_past_deviations(query: str, k: int = 5) -> dict[str, Any]:
    """Hybrid search over closed past deviations (description, investigation, root cause,
    CAPA). Returns the k best sections (k from 1 to 10), each with its source and full text."""
    return _search(query, k, {"dev"})


@mcp.tool(annotations=READ_ONLY)
@logged
def get_deviation(deviation_id: str) -> dict[str, Any]:
    """One deviation from the review app (ID like DEV-2026-001), with every AI draft, every
    reviewer decision, and the source and full text of every passage they cite."""
    _check_id(deviation_id)
    with closing(_connect()) as con:
        row = con.execute("SELECT * FROM deviations WHERE id = ?", (deviation_id,)).fetchone()
        if row is None:
            hint = ("; past deviations are documents, use search_past_deviations"
                    if deviation_id.startswith("DEV-2024-") else "")
            raise ToolError(f"deviation {deviation_id} is not in the review database{hint}")
        deviation = dict(row)
        drafts = [_draft(r) for r in con.execute(
            "SELECT * FROM drafts WHERE deviation_id = ? ORDER BY id", (deviation_id,))]
        decisions = [_decision(r) for r in con.execute(
            "SELECT * FROM decisions WHERE deviation_id = ? ORDER BY id", (deviation_id,))]
    cited = [d["draft"] for d in drafts] + [d["final"] for d in decisions]
    passages = [{"passage_id": pid, "doc_id": pid.partition(" §")[0],
                 "section": pid.partition(" §")[2] or None, **p}
                for pid, p in _passages(*cited, deviation=deviation).items()]
    return {"deviation": deviation, "drafts": drafts, "decisions": decisions,
            "passages": passages, "n_results": 1}


@mcp.tool(annotations=READ_ONLY)
@logged
def get_audit_trail(deviation_id: str) -> dict[str, Any]:
    """The audit trail entries of one deviation, oldest first, and whether the hash chain is
    intact. The chain check always covers the whole trail, not only this deviation."""
    _check_id(deviation_id)
    with closing(_connect()) as con:
        entries = audit.entries(con, deviation_id)
        chain = audit.verify(con)
    return {"deviation_id": deviation_id, "entries": entries, "chain_check": chain,
            "chain_check_scope": "whole audit trail", "n_results": len(entries)}


if __name__ == "__main__":
    mcp.run("stdio")
