"""Append-only audit trail, hash-chained with SHA-256.

Each entry stores the hash of the previous entry, and its own hash covers its content plus
that previous hash. Like a bound logbook where every page also copies a fingerprint of the
page before: change one old page and its fingerprint, and every link after it, stops matching.

The database triggers (backend/db.py) stop accidental edits; the chain detects deliberate
ones, for example someone who edits the database file directly.
"""

import csv
import hashlib
import io
import json

from backend.db import now

GENESIS = "0" * 64  # "previous hash" of the first entry
FIELDS = ("seq", "ts", "actor", "event", "deviation_id", "payload", "prev_hash")


def entry_hash(entry):
    """SHA-256 of the entry's content (everything except its own hash), in a fixed JSON form
    so the same content always gives the same hash."""
    content = {k: entry[k] for k in FIELDS}
    canonical = json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def append(con, actor, event, deviation_id, payload):
    """Write one audit entry. Call inside db.transaction(), so the entry is saved together
    with the change it records and no other writer can chain to the same previous entry."""
    last = con.execute("SELECT seq, hash FROM audit_log ORDER BY seq DESC LIMIT 1").fetchone()
    entry = {"seq": (last["seq"] + 1) if last else 1, "ts": now(), "actor": actor,
             "event": event, "deviation_id": deviation_id, "payload": payload,
             "prev_hash": last["hash"] if last else GENESIS}
    entry["hash"] = entry_hash(entry)
    con.execute("INSERT INTO audit_log (seq, ts, actor, event, deviation_id, payload_json, "
                "prev_hash, hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (entry["seq"], entry["ts"], actor, event, deviation_id,
                 json.dumps(payload, ensure_ascii=False), entry["prev_hash"], entry["hash"]))
    return entry


def entries(con, deviation_id=None):
    sql, args = "SELECT * FROM audit_log", ()
    if deviation_id:
        sql, args = sql + " WHERE deviation_id = ?", (deviation_id,)
    rows = con.execute(sql + " ORDER BY seq", args).fetchall()
    return [{"seq": r["seq"], "ts": r["ts"], "actor": r["actor"], "event": r["event"],
             "deviation_id": r["deviation_id"], "payload": json.loads(r["payload_json"]),
             "prev_hash": r["prev_hash"], "hash": r["hash"]} for r in rows]


def verify(con):
    """Recompute the whole chain. Returns ok, the number of entries checked, and for the
    first broken entry its sequence number and what is wrong with it."""
    expected_prev, checked = GENESIS, 0
    for i, e in enumerate(entries(con), start=1):
        problem = None
        if e["seq"] != i:
            problem = f"entry {i} is missing (next entry found is {e['seq']})"
        elif e["prev_hash"] != expected_prev:
            problem = "its link to the previous entry does not match"
        elif entry_hash(e) != e["hash"]:
            problem = "its content was changed after it was written"
        if problem:
            return {"ok": False, "checked": checked, "broken_seq": e["seq"], "problem": problem}
        expected_prev, checked = e["hash"], i
    return {"ok": True, "checked": checked, "broken_seq": None, "problem": None}


def to_csv(rows):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["seq", "ts", "actor", "event", "deviation_id", "payload", "prev_hash",
                     "hash"])
    for e in rows:
        writer.writerow([e["seq"], e["ts"], e["actor"], e["event"], e["deviation_id"] or "",
                         json.dumps(e["payload"], ensure_ascii=False), e["prev_hash"],
                         e["hash"]])
    return out.getvalue()
