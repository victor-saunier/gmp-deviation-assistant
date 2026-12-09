"""SQLite storage for the review app: deviations, AI drafts, reviewer decisions, audit trail.

Plain `sqlite3` with explicit SQL: one small file, nothing to install, easy to inspect.
The audit table is append-only: database triggers refuse UPDATE and DELETE on it, and each
row is hash-chained to the previous one (see backend/audit.py), so a change made behind the
triggers' back (for example by editing the file directly) is still detected.
"""

import os
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime

from backend.llm import ROOT

DEFAULT_DB = ROOT / "app.db"  # git-ignored (*.db)

SCHEMA = """
CREATE TABLE IF NOT EXISTS deviations (
    id TEXT PRIMARY KEY,                 -- DEV-2026-001, given by the app
    date TEXT NOT NULL,                  -- date of the event (intake field)
    area TEXT NOT NULL,
    product TEXT,
    batch TEXT,
    reporter TEXT NOT NULL,
    description TEXT NOT NULL,
    immediate_actions TEXT,
    status TEXT NOT NULL,                -- new, drafting, draft_ready, draft_failed,
                                         -- approved, rejected
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS drafts (     -- one row per AI run; never overwritten
    id INTEGER PRIMARY KEY,
    deviation_id TEXT NOT NULL REFERENCES deviations(id),
    created_at TEXT NOT NULL,
    draft_json TEXT,                     -- InvestigationDraft, NULL if the run failed
    meta_json TEXT NOT NULL,             -- provider, model, prompt version, passages, ...
    error TEXT
);
CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY,
    deviation_id TEXT NOT NULL REFERENCES deviations(id),
    draft_id INTEGER NOT NULL REFERENCES drafts(id),
    reviewer TEXT NOT NULL,
    action TEXT NOT NULL,                -- approve, edit_approve, reject
    reason TEXT,
    final_json TEXT,                     -- what the human approved (NULL when rejected)
    created_at TEXT NOT NULL,
    corrects_id INTEGER REFERENCES decisions(id)  -- set when this decision corrects an earlier one
);
CREATE TABLE IF NOT EXISTS audit_log (
    seq INTEGER PRIMARY KEY,             -- 1, 2, 3, ... in order of writing
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    event TEXT NOT NULL,
    deviation_id TEXT,
    payload_json TEXT NOT NULL,
    prev_hash TEXT NOT NULL,
    hash TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit_log
BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit_log
BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END;
"""


def db_path():
    return os.environ.get("APP_DB") or str(DEFAULT_DB)


@contextmanager
def connect(path):
    """A new connection each time: requests and the background drafting thread never share
    one. Autocommit mode; code that must write several rows at once opens a transaction."""
    con = sqlite3.connect(path, timeout=30, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
    finally:
        con.close()


@contextmanager
def transaction(path):
    """BEGIN IMMEDIATE takes the write lock at once, so two writers can never read the same
    last audit hash and both chain to it. Everything inside commits together or not at all."""
    with connect(path) as con:
        con.execute("BEGIN IMMEDIATE")
        try:
            yield con
        except BaseException:
            con.execute("ROLLBACK")
            raise
        con.execute("COMMIT")


def init(path):
    with connect(path) as con:
        con.execute("PRAGMA journal_mode = WAL")  # readers don't block the drafting thread
        con.executescript(SCHEMA)
        columns = {r["name"] for r in con.execute("PRAGMA table_info(decisions)")}
        if "corrects_id" not in columns:  # databases created before decision corrections
            con.execute("ALTER TABLE decisions ADD COLUMN corrects_id INTEGER "
                        "REFERENCES decisions(id)")


def now():
    """UTC time, ISO 8601 with seconds (the UI shows it in local time)."""
    return datetime.now(UTC).isoformat(timespec="seconds")
