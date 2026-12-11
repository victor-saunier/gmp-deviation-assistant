"""HTTP API for the review app (FastAPI). Start it with:

    python -m uvicorn backend.api:create_app --factory --port 8000

Flow: a deviation is created -> the AI drafts an investigation in the background ->
a named reviewer approves, edits then approves, or rejects it (with a reason). Every step
is written to the hash-chained audit trail in the same transaction as the change itself.
The AI draft is never overwritten: the human decision is stored next to it.
"""

import datetime as dt
import json
import logging
from typing import Literal

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field, field_validator

from backend import audit, db
from backend.agent import investigate, quote_checks, report_text
from backend.chunks import build_chunks, get_section
from backend.llm import LLM, ROOT
from backend.schema import REPORT, InvestigationDraft

log = logging.getLogger(__name__)
RESULTS_DIR = ROOT / "eval" / "results"
CAN_DRAFT = ("new", "draft_failed", "rejected")  # statuses where a (new) AI draft may start


class DeviationIn(BaseModel):
    """Intake fields. The ID is given by the app."""
    date: dt.date
    area: str = Field(min_length=1)
    product: str = ""
    batch: str = ""
    reporter: str = Field(min_length=1)
    description: str = Field(min_length=10)
    immediate_actions: str = ""

    @field_validator("area", "reporter", "description", mode="before")
    @classmethod
    def strip(cls, v):
        return v.strip() if isinstance(v, str) else v


class DecisionIn(BaseModel):
    reviewer: str = Field(min_length=1, description="Typed name; there is no login")
    action: Literal["approve", "edit_approve", "reject"]
    reason: str = ""
    final: InvestigationDraft | None = Field(
        default=None, description="The edited draft; only for edit_approve")
    corrects: int | None = Field(
        default=None, description="ID of the recorded decision this one corrects. A recorded "
        "decision is never changed: a correction is a new decision, with a reason, that "
        "supersedes it; both stay in the record and the audit trail.")

    @field_validator("reviewer", "reason", mode="before")
    @classmethod
    def strip(cls, v):
        return v.strip() if isinstance(v, str) else v


def _deviation(row):
    return dict(row)


def _draft(row):
    if row is None:
        return None
    return {"id": row["id"], "created_at": row["created_at"], "error": row["error"],
            "draft": json.loads(row["draft_json"]) if row["draft_json"] else None,
            "run": json.loads(row["meta_json"])}


def _decision(row):
    if row is None:
        return None
    d = dict(row)
    d["final"] = json.loads(d.pop("final_json")) if d.get("final_json") else None
    return d


def _changed_fields(ai, final):
    """Top-level draft fields the reviewer changed: shown as "AI proposed / Human decided"."""
    return [k for k in final if ai.get(k) != final.get(k)]


def _quote_checks(deviation, *drafts):
    """v4.5: for each quote in the drafts, whether code found it in the cited passage, keyed
    'citation|quote' so the page can look it up under the quote it shows."""
    out = {}
    for d in drafts:
        if d:
            for c in quote_checks(InvestigationDraft.model_validate(d), report_text(deviation)):
                if c["quote"]:
                    out[f"{c['citation']}|{c['quote']}"] = {"verified": c["verified"],
                                                            "hint": c["hint"]}
    return out


def _passages(*drafts, deviation=None):
    """Full text of every passage cited in the given drafts, for the side-by-side view.
    v4.5's REPORT citation shows the deviation report itself."""
    ids = []
    for d in drafts:
        if d:
            ids += InvestigationDraft.model_validate(d).citations()
    out = {}
    for cid in dict.fromkeys(ids):
        if cid == REPORT and deviation:
            out[cid] = {"title": "Deviation report", "heading": deviation.get("id") or "",
                        "version": "", "text": (f"{deviation.get('description') or ''}\n\n"
                                                  "**Immediate actions**\n"
                                                  f"{deviation.get('immediate_actions') or ''}")}
            continue
        chunk = get_section(cid)
        if chunk:
            out[cid] = {k: chunk[k] for k in ("title", "heading", "version", "text")}
    for d in drafts:  # a similar past deviation is cited by its ID alone: show what happened
        for dev_id in (d or {}).get("similar_past_deviations", []):
            parts = [get_section(f"{dev_id} §{n}") for n in (1, 4)]  # Description, Root cause
            if dev_id not in out and all(parts):
                out[dev_id] = {"title": parts[0]["title"], "heading": "Description and root cause",
                               "version": parts[0]["version"],
                               "text": "\n\n".join(f"**{p['heading']}**\n{p['text']}" for p in parts)}
    return out


def _eval_runs():
    runs = []
    # the 30 eval cases, then the 10 fresh held-out cases (folder "heldout/<run>")
    for path in sorted(RESULTS_DIR.glob("*/results.json")) + sorted(
            RESULTS_DIR.glob("heldout/*/results.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        summary = data["summary"]
        spot = summary.get("spot_check")
        if spot:  # the page needs the totals, not the list of disagreements
            summary["spot_check"] = {k: spot[k] for k in ("agree", "n", "rate")}
        runs.append({"folder": path.parent.relative_to(RESULTS_DIR).as_posix(), "run": data["run"],
                     "scored_on": data.get("scored_on"), "summary": summary})
    return runs


def create_app(db_path=None, llm_factory=LLM):
    """db_path and llm_factory are replaceable so tests use a temporary database and a fake
    LLM (no network, no model)."""
    path = db_path or db.db_path()
    db.init(path)
    _recover_interrupted(path)
    app = FastAPI(title="GMP Deviation Assistant (fictional site)", version="0.4.0")

    def get_row(con, deviation_id):
        row = con.execute("SELECT * FROM deviations WHERE id = ?", (deviation_id,)).fetchone()
        if row is None:
            raise HTTPException(404, f"deviation {deviation_id} not found")
        return row

    def latest(con, table, deviation_id):
        return con.execute(f"SELECT * FROM {table} WHERE deviation_id = ? ORDER BY id DESC "
                           "LIMIT 1", (deviation_id,)).fetchone()

    @app.get("/api/health")
    def health():
        return {"ok": True}

    @app.post("/api/deviations", status_code=201)
    def create_deviation(body: DeviationIn):
        intake = body.model_dump(mode="json")
        with db.transaction(path) as con:
            prefix = f"DEV-{dt.datetime.now().astimezone().date().year}-"
            n = con.execute("SELECT COUNT(*) FROM deviations WHERE id LIKE ?",
                            (prefix + "%",)).fetchone()[0]
            deviation_id = f"{prefix}{n + 1:03d}"
            con.execute("INSERT INTO deviations (id, date, area, product, batch, reporter, "
                        "description, immediate_actions, status, created_at) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'new', ?)",
                        (deviation_id, intake["date"], intake["area"], intake["product"],
                         intake["batch"], intake["reporter"], intake["description"],
                         intake["immediate_actions"], db.now()))
            audit.append(con, intake["reporter"], "deviation_created", deviation_id, intake)
            return _deviation(get_row(con, deviation_id))

    @app.get("/api/deviations")
    def list_deviations():
        with db.connect(path) as con:
            out = []
            for row in con.execute("SELECT * FROM deviations ORDER BY created_at DESC, id DESC"):
                d = _deviation(row)
                draft = _draft(latest(con, "drafts", row["id"]))
                decision = _decision(latest(con, "decisions", row["id"]))
                ai = (draft or {}).get("draft") or {}
                d["ai_severity"] = ai.get("severity")
                d["ai_root_cause"] = ai.get("root_cause_category")
                d["ai_abstained"] = ai.get("insufficient_evidence")
                d["decision"] = decision["action"] if decision else None
                d["reviewer"] = decision["reviewer"] if decision else None
                out.append(d)
            return out

    @app.get("/api/deviations/{deviation_id}")
    def get_deviation(deviation_id: str):
        with db.connect(path) as con:
            d = _deviation(get_row(con, deviation_id))
            draft = _draft(latest(con, "drafts", deviation_id))
            decision = _decision(latest(con, "decisions", deviation_id))
            if decision and draft and decision["draft_id"] != draft["id"]:
                decision = None  # a newer AI draft is waiting for review
            if decision:  # earlier decisions this one corrected, newest first
                decision["history"] = [_decision(r) for r in con.execute(
                    "SELECT * FROM decisions WHERE draft_id = ? AND id < ? ORDER BY id DESC",
                    (decision["draft_id"], decision["id"]))]
            ai = (draft or {}).get("draft")
            final = (decision or {}).get("final")
            if decision and ai and final:
                decision["changed_fields"] = _changed_fields(ai, final)
            return {"deviation": d, "draft": draft, "decision": decision,
                    "passages": _passages(ai, final, deviation=d),
                    "quote_checks": _quote_checks(d, ai, final),
                    "audit": audit.entries(con, deviation_id)}

    def run_investigation(deviation_id, intake):
        """Runs after the response is sent (about 1 minute with the local model)."""
        try:
            draft, meta = investigate(intake, llm=llm_factory())
        except Exception as e:  # any failure must be recorded, not lost
            log.exception("investigation of %s failed", deviation_id)
            draft, meta = None, {"error": f"{type(e).__name__}: {e}"}
        error = meta.get("error")
        draft_json = draft.model_dump(mode="json") if draft else None
        actor = (f"AI ({meta['provider']} {meta['model']})" if "model" in meta else "AI")
        with db.transaction(path) as con:
            cur = con.execute("INSERT INTO drafts (deviation_id, created_at, draft_json, "
                              "meta_json, error) VALUES (?, ?, ?, ?, ?)",
                              (deviation_id, db.now(),
                               json.dumps(draft_json, ensure_ascii=False) if draft else None,
                               json.dumps(meta, ensure_ascii=False), error))
            status = "draft_ready" if draft else "draft_failed"
            con.execute("UPDATE deviations SET status = ? WHERE id = ?", (status, deviation_id))
            audit.append(con, actor, "ai_draft_created" if draft else "ai_draft_failed",
                         deviation_id, {"draft_id": cur.lastrowid, **meta, "draft": draft_json})

    @app.post("/api/deviations/{deviation_id}/investigate", status_code=202)
    def start_investigation(deviation_id: str, background: BackgroundTasks):
        with db.transaction(path) as con:
            row = get_row(con, deviation_id)
            if row["status"] not in CAN_DRAFT:
                raise HTTPException(409, f"cannot start a draft while status is {row['status']}")
            con.execute("UPDATE deviations SET status = 'drafting' WHERE id = ?",
                        (deviation_id,))
            audit.append(con, "app", "ai_draft_started", deviation_id, {})
            intake = {k: row[k] for k in ("id", "date", "area", "product", "batch", "reporter",
                                          "description", "immediate_actions")}
        background.add_task(run_investigation, deviation_id, intake)
        return {"id": deviation_id, "status": "drafting"}

    @app.post("/api/deviations/{deviation_id}/decision", status_code=201)
    def decide(deviation_id: str, body: DecisionIn):
        if body.action in ("edit_approve", "reject") and not body.reason:
            raise HTTPException(422, "a reason is required to edit or reject a draft")
        if body.corrects and not body.reason:
            raise HTTPException(422, "a reason is required to correct a decision")
        if body.action == "edit_approve" and body.final is None:
            raise HTTPException(422, "edit_approve needs the edited draft in 'final'")
        if body.final:  # the reviewer may change citations, but only to sections that exist
            unknown = [c for c in body.final.citations()
                       if c != REPORT and get_section(c) is None]
            unknown += [d for d in body.final.similar_past_deviations
                        if get_section(f"{d} §1") is None]
            if unknown:
                raise HTTPException(422, f"unknown citation IDs: {', '.join(unknown)}")
        with db.transaction(path) as con:
            row = get_row(con, deviation_id)
            draft = _draft(latest(con, "drafts", deviation_id))
            previous = _decision(latest(con, "decisions", deviation_id))
            if body.corrects:
                if (row["status"] not in ("approved", "rejected") or not previous
                        or previous["id"] != body.corrects or previous["draft_id"] != draft["id"]):
                    raise HTTPException(409, "only the latest decision on the current draft "
                                        "can be corrected")
            elif row["status"] != "draft_ready":
                raise HTTPException(409, f"nothing to review: status is {row['status']}")
            ai = draft["draft"]
            final = {"approve": ai, "reject": None,
                     "edit_approve": body.final.model_dump(mode="json") if body.final else None
                     }[body.action]
            cur = con.execute("INSERT INTO decisions (deviation_id, draft_id, reviewer, action, "
                              "reason, final_json, created_at, corrects_id) "
                              "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                              (deviation_id, draft["id"], body.reviewer, body.action,
                               body.reason or None,
                               json.dumps(final, ensure_ascii=False) if final else None,
                               db.now(), body.corrects))
            status = "rejected" if body.action == "reject" else "approved"
            con.execute("UPDATE deviations SET status = ? WHERE id = ?", (status, deviation_id))
            payload = {"decision_id": cur.lastrowid, "draft_id": draft["id"],
                       "action": body.action, "reason": body.reason or None,
                       "changed_fields": _changed_fields(ai, final) if final else None,
                       "final": final}
            if body.corrects:
                payload["corrects_decision_id"] = body.corrects
                payload["previous_action"] = previous["action"]
            audit.append(con, body.reviewer,
                         "decision_corrected" if body.corrects else "review_decision",
                         deviation_id, payload)
            return _decision(con.execute("SELECT * FROM decisions WHERE id = ?",
                                         (cur.lastrowid,)).fetchone())

    @app.get("/api/passages")
    def passage_index():
        """Every citable section (ID, document title, heading), for the reviewer's citation
        picker."""
        return [{"id": c["id"], "title": c["title"], "heading": c["heading"]}
                for c in build_chunks()]

    @app.get("/api/audit")
    def audit_trail(deviation_id: str | None = None):
        with db.connect(path) as con:
            return audit.entries(con, deviation_id)

    @app.get("/api/audit/verify")
    def audit_verify():
        with db.connect(path) as con:
            return audit.verify(con)

    @app.get("/api/audit/export")
    def audit_export(format: Literal["csv", "json"] = Query("json")):
        with db.connect(path) as con:
            rows = audit.entries(con)
        stamp = dt.datetime.now().astimezone().date().isoformat()
        if format == "csv":
            return PlainTextResponse(audit.to_csv(rows), media_type="text/csv", headers={
                "Content-Disposition": f'attachment; filename="audit-trail-{stamp}.csv"'})
        return PlainTextResponse(json.dumps(rows, ensure_ascii=False, indent=2),
                                 media_type="application/json", headers={
                "Content-Disposition": f'attachment; filename="audit-trail-{stamp}.json"'})

    @app.get("/api/eval/results")
    def eval_results():
        return _eval_runs()

    ui = ROOT / "frontend" / "dist"  # built UI, present in the Docker image
    if ui.is_dir():
        @app.get("/{page:path}", include_in_schema=False)
        def frontend(page: str):
            if page.startswith("api/"):
                raise HTTPException(404, "Not found")
            # a real file (script, icon) or, for any app page such as /deviations/X, index.html
            file = (ui / page).resolve()
            if page and file.is_file() and file.is_relative_to(ui.resolve()):
                return FileResponse(file)
            return FileResponse(ui / "index.html")

    return app


def _recover_interrupted(path):
    """A draft still 'drafting' when the server starts was cut off by a restart: record it as
    failed so the reviewer can start it again."""
    with db.transaction(path) as con:
        for row in con.execute("SELECT id FROM deviations WHERE status = 'drafting'").fetchall():
            con.execute("UPDATE deviations SET status = 'draft_failed' WHERE id = ?", (row["id"],))
            audit.append(con, "app", "ai_draft_failed", row["id"],
                         {"error": "interrupted by a server restart"})
