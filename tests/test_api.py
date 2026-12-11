"""Review app API and audit trail, with a temporary database and a scripted fake LLM:
no network, no embedding model. FastAPI's test client runs the background draft at once."""
import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend import audit, db
from backend.api import create_app
from tests.test_agent import DRAFT, READ, ScriptedLLM, call

INTAKE = {"date": "2026-02-10", "area": "packaging", "product": "HX-Pen 1.0 mL",
          "batch": "HV26B-0371", "reporter": "Packaging operator",
          "description": "3 of 20 cartons had a smeared, unreadable expiry date.",
          "immediate_actions": "Line stopped, cartons on hold."}


def good_run():
    return ScriptedLLM(READ, call("submit_draft", DRAFT, 1))


@pytest.fixture
def make(tmp_path):
    """make(llm_factory) -> (client, database path)."""
    def factory(llm_factory=good_run):
        path = str(tmp_path / "app.db")
        return TestClient(create_app(path, llm_factory=llm_factory)), path
    return factory


def drafted(client):
    dev = client.post("/api/deviations", json=INTAKE).json()
    assert client.post(f"/api/deviations/{dev['id']}/investigate").status_code == 202
    return dev["id"]


def test_full_flow_and_the_chain_verifies(make):
    client, _ = make()
    dev_id = drafted(client)
    detail = client.get(f"/api/deviations/{dev_id}").json()
    assert detail["deviation"]["status"] == "draft_ready"
    assert detail["draft"]["draft"]["severity"] == "major"
    assert detail["draft"]["run"]["prompt_version"] == "investigation_v3"
    assert "SOP-002 §5.1" in detail["passages"]  # cited passage text for the side-by-side view
    r = client.post(f"/api/deviations/{dev_id}/decision",
                    json={"reviewer": "A. Martin", "action": "approve"})
    assert r.status_code == 201
    events = [e["event"] for e in client.get("/api/audit").json()]
    assert events == ["deviation_created", "ai_draft_started", "ai_draft_created",
                      "review_decision"]
    assert client.get("/api/audit/verify").json() == {"ok": True, "checked": 4,
                                                       "broken_seq": None, "problem": None}


def test_ai_draft_entry_records_model_prompt_and_passages(make):
    client, _ = make()
    dev_id = drafted(client)
    entry = client.get("/api/audit", params={"deviation_id": dev_id}).json()[2]
    assert entry["actor"] == "AI (fake fake-model)"
    assert entry["payload"]["prompt_version"] == "investigation_v3"
    assert "SOP-002 §5.1" in entry["payload"]["retrieved"]
    assert entry["payload"]["draft"]["severity"] == "major"


def test_similar_past_deviation_is_shown_with_its_description_and_root_cause(make):
    draft = {**DRAFT, "similar_past_deviations": ["DEV-2024-013"]}
    client, _ = make(lambda: ScriptedLLM(call("get_document_section",
                                              {"citation_id": "DEV-2024-013 §4"}),
                                         call("submit_draft", draft, 1)))
    passage = client.get(f"/api/deviations/{drafted(client)}").json()["passages"]["DEV-2024-013"]
    assert "**Root cause**" in passage["text"]


@pytest.mark.parametrize("action", ["reject", "edit_approve"])
def test_reason_is_required_to_edit_or_reject(make, action):
    client, _ = make()
    dev_id = drafted(client)
    body = {"reviewer": "A. Martin", "action": action, "final": DRAFT}
    assert client.post(f"/api/deviations/{dev_id}/decision", json=body).status_code == 422
    body["reason"] = "   "  # blank is not a reason
    assert client.post(f"/api/deviations/{dev_id}/decision", json=body).status_code == 422


def test_reviewer_name_is_required(make):
    client, _ = make()
    dev_id = drafted(client)
    r = client.post(f"/api/deviations/{dev_id}/decision", json={"reviewer": " ",
                                                                "action": "approve"})
    assert r.status_code == 422


def test_edit_keeps_the_ai_proposal_next_to_the_human_decision(make):
    client, _ = make()
    dev_id = drafted(client)
    edited = {**DRAFT, "severity": "critical"}
    r = client.post(f"/api/deviations/{dev_id}/decision", json={
        "reviewer": "A. Martin", "action": "edit_approve", "final": edited,
        "reason": "Unreadable expiry date on released cartons is critical (rule C2)."})
    assert r.status_code == 201
    detail = client.get(f"/api/deviations/{dev_id}").json()
    assert detail["draft"]["draft"]["severity"] == "major"  # AI proposal unchanged
    assert detail["decision"]["final"]["severity"] == "critical"
    assert detail["decision"]["changed_fields"] == ["severity"]


def test_reviewer_can_change_citations_to_existing_sections_only(make):
    client, _ = make()
    dev_id = drafted(client)
    fixed = {**DRAFT, "root_cause_hypothesis": {"text": "Interval too long",
                                                "citations": ["SOP-003 §5.3", "SOP-009 §5.3"]}}
    bad = {**fixed, "proposed_capa": [{"type": "corrective", "action": "Reprint",
                                       "citations": ["SOP-999 §1"]}]}
    body = {"reviewer": "A. Martin", "action": "edit_approve", "reason": "Wrong source."}
    r = client.post(f"/api/deviations/{dev_id}/decision", json={**body, "final": bad})
    assert r.status_code == 422 and "SOP-999 §1" in r.json()["detail"]
    r = client.post(f"/api/deviations/{dev_id}/decision", json={**body, "final": fixed})
    assert r.status_code == 201
    detail = client.get(f"/api/deviations/{dev_id}").json()
    assert detail["decision"]["changed_fields"] == ["root_cause_hypothesis"]
    assert "SOP-009 §5.3" in detail["passages"]  # the reviewer's sources are shown too
    assert detail["draft"]["draft"]["root_cause_hypothesis"]["citations"] == ["SOP-002 §5.1"]


def test_quotes_and_report_citations_are_kept_and_shown_with_their_check(make):
    evidence = [{"citation": "SOP-002 §5.1", "quote": "Apply the table from the bottom up."}]
    quoted = {**DRAFT, "severity_justification": {**DRAFT["severity_justification"],
                                              "evidence": evidence}}
    client, _ = make(lambda: ScriptedLLM(call("submit_draft", quoted)))
    dev_id = drafted(client)
    detail = client.get(f"/api/deviations/{dev_id}").json()
    assert detail["draft"]["draft"]["severity_justification"]["evidence"] == evidence
    # not in the passage: marked unchecked, with the closest real sentence as a hint
    check = detail["quote_checks"]["SOP-002 §5.1|Apply the table from the bottom up."]
    assert check["verified"] is False and check["hint"]
    fact = {"text": "Cartons smeared", "citations": ["REPORT"],
            "evidence": [{"citation": "REPORT", "quote": INTAKE["description"]}]}
    final = {**quoted, "root_cause_hypothesis": fact}
    r = client.post(f"/api/deviations/{dev_id}/decision", json={
        "reviewer": "A. Martin", "action": "edit_approve", "final": final,
        "reason": "The fact comes from the report."})
    assert r.status_code == 201  # REPORT is not an SOP section, but it is a valid citation
    detail = client.get(f"/api/deviations/{dev_id}").json()
    assert detail["decision"]["final"]["root_cause_hypothesis"] == fact
    assert INTAKE["description"] in detail["passages"]["REPORT"]["text"]
    assert detail["quote_checks"][f"REPORT|{INTAKE['description']}"]["verified"] is True


def test_passage_index_lists_citable_sections(make):
    client, _ = make()
    ids = {p["id"] for p in client.get("/api/passages").json()}
    assert {"SOP-003 §5.3", "DEV-2024-013 §4"} <= ids


def test_reject_then_a_new_draft_can_be_started(make):
    client, _ = make()
    dev_id = drafted(client)
    client.post(f"/api/deviations/{dev_id}/decision", json={
        "reviewer": "A. Martin", "action": "reject", "reason": "Wrong root cause."})
    assert client.get(f"/api/deviations/{dev_id}").json()["deviation"]["status"] == "rejected"
    assert client.post(f"/api/deviations/{dev_id}/investigate").status_code == 202
    detail = client.get(f"/api/deviations/{dev_id}").json()
    assert detail["deviation"]["status"] == "draft_ready"
    assert detail["decision"] is None  # the new draft waits for its own review


def test_no_second_decision_and_no_draft_while_approved(make):
    client, _ = make()
    dev_id = drafted(client)
    approve = {"reviewer": "A. Martin", "action": "approve"}
    assert client.post(f"/api/deviations/{dev_id}/decision", json=approve).status_code == 201
    assert client.post(f"/api/deviations/{dev_id}/decision", json=approve).status_code == 409
    assert client.post(f"/api/deviations/{dev_id}/investigate").status_code == 409


def test_a_recorded_decision_is_corrected_by_a_new_one_never_changed(make):
    client, _ = make()
    dev_id = drafted(client)
    first = client.post(f"/api/deviations/{dev_id}/decision", json={
        "reviewer": "A. Martin", "action": "edit_approve", "reason": "Wrong category.",
        "final": {**DRAFT, "root_cause_category": "Environment"}}).json()
    fix = {"reviewer": "A. Martin", "action": "edit_approve", "corrects": first["id"],
           "final": {**DRAFT, "root_cause_category": "Man"}}
    url = f"/api/deviations/{dev_id}/decision"
    assert client.post(url, json=fix).status_code == 422  # a correction needs a reason
    assert client.post(url, json={**fix, "corrects": first["id"] + 5,
                                  "reason": "x"}).status_code == 409
    r = client.post(url, json={**fix, "reason": "Typo: Man, not Environment."})
    assert r.status_code == 201
    detail = client.get(f"/api/deviations/{dev_id}").json()
    assert detail["decision"]["final"]["root_cause_category"] == "Man"
    assert detail["decision"]["corrects_id"] == first["id"]
    assert [d["id"] for d in detail["decision"]["history"]] == [first["id"]]
    assert detail["decision"]["history"][0]["final"]["root_cause_category"] == "Environment"
    events = [e["event"] for e in detail["audit"]]
    assert events[-2:] == ["review_decision", "decision_corrected"]
    assert client.get("/api/audit/verify").json()["ok"]


def test_old_database_gets_the_correction_column(tmp_path):
    path = str(tmp_path / "old.db")
    with db.connect(path) as con:
        con.executescript(db.SCHEMA.replace(
            ",\n    corrects_id INTEGER REFERENCES decisions(id)", ""))
    db.init(path)
    with db.connect(path) as con:
        assert "corrects_id" in {r["name"] for r in con.execute("PRAGMA table_info(decisions)")}


def test_failed_ai_run_is_recorded_and_can_be_retried(make):
    def broken():
        raise RuntimeError("Ollama is not running")
    client, _ = make(llm_factory=broken)
    dev_id = drafted(client)
    detail = client.get(f"/api/deviations/{dev_id}").json()
    assert detail["deviation"]["status"] == "draft_failed"
    assert "Ollama is not running" in detail["draft"]["error"]
    assert detail["audit"][-1]["event"] == "ai_draft_failed"
    assert client.post(f"/api/deviations/{dev_id}/investigate").status_code == 202


def test_missing_intake_fields_are_refused(make):
    client, _ = make()
    assert client.post("/api/deviations", json={**INTAKE, "reporter": ""}).status_code == 422
    assert client.post("/api/deviations", json={**INTAKE, "date": "soon"}).status_code == 422


def test_list_shows_ai_proposal_and_decision(make):
    client, _ = make()
    dev_id = drafted(client)
    client.post(f"/api/deviations/{dev_id}/decision", json={
        "reviewer": "A. Martin", "action": "reject", "reason": "Wrong root cause."})
    [row] = client.get("/api/deviations").json()
    assert (row["id"], row["ai_severity"], row["decision"]) == (dev_id, "major", "reject")
    assert dev_id.startswith("DEV-") and dev_id.endswith("-001")


def test_audit_log_refuses_update_and_delete(make):
    client, path = make()
    drafted(client)
    with db.connect(path) as con:
        for sql in ("UPDATE audit_log SET actor = 'someone else' WHERE seq = 1",
                    "DELETE FROM audit_log WHERE seq = 1"):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                con.execute(sql)


def tamper(path, sql):
    """What someone with direct access to the database file could do: drop the triggers,
    change history, put the triggers back."""
    with db.connect(path) as con:
        con.execute("DROP TRIGGER audit_no_update")
        con.execute("DROP TRIGGER audit_no_delete")
        con.execute(sql)
    db.init(path)


def test_tampering_with_an_old_entry_is_detected(make):
    client, path = make()
    dev_id = drafted(client)
    client.post(f"/api/deviations/{dev_id}/decision",
                json={"reviewer": "A. Martin", "action": "approve"})
    with db.connect(path) as con:
        payload = json.loads(con.execute(
            "SELECT payload_json FROM audit_log WHERE seq = 3").fetchone()[0])
    payload["draft"]["severity"] = "minor"  # rewrite what the AI proposed
    tamper(path, "UPDATE audit_log SET payload_json = '"
           + json.dumps(payload).replace("'", "''") + "' WHERE seq = 3")
    result = client.get("/api/audit/verify").json()
    assert result == {"ok": False, "checked": 2, "broken_seq": 3,
                      "problem": "its content was changed after it was written"}


def test_tampering_even_with_a_recomputed_hash_breaks_the_next_link(make):
    client, path = make()
    dev_id = drafted(client)
    client.post(f"/api/deviations/{dev_id}/decision",
                json={"reviewer": "A. Martin", "action": "approve"})
    with db.connect(path) as con:
        entry = audit.entries(con)[0]
    entry["actor"] = "someone else"
    tamper(path, f"UPDATE audit_log SET actor = 'someone else', hash = '{audit.entry_hash(entry)}'"
           " WHERE seq = 1")
    result = client.get("/api/audit/verify").json()
    assert (result["ok"], result["broken_seq"]) == (False, 2)
    assert result["problem"] == "its link to the previous entry does not match"


def test_deleted_entry_is_detected(make):
    client, path = make()
    drafted(client)
    tamper(path, "DELETE FROM audit_log WHERE seq = 2")
    result = client.get("/api/audit/verify").json()
    assert (result["ok"], result["broken_seq"]) == (False, 3)


def test_export_csv_and_json(make):
    client, _ = make()
    drafted(client)
    csv_text = client.get("/api/audit/export", params={"format": "csv"}).text
    assert csv_text.splitlines()[0] == "seq,ts,actor,event,deviation_id,payload,prev_hash,hash"
    assert len(json.loads(client.get("/api/audit/export").text)) == 3


def test_eval_results_lists_the_committed_runs(make):
    client, _ = make()
    runs = {r["folder"]: r for r in client.get("/api/eval/results").json()}
    assert runs["ollama-investigation_v3"]["run"]["prompt_version"] == "investigation_v3"
    assert runs["ollama-investigation_v3"]["summary"]["severity_accuracy"]["hits"] == 15
    fresh = runs["heldout/ollama-investigation_v4_5"]["summary"]
    assert fresh["cases"] == 10 and fresh["quotes_verified"]["n"] > 0
    assert not any(f.startswith("practice/") for f in runs)  # practice runs stay off the page


def test_built_ui_is_served_for_app_pages_but_not_for_unknown_api_calls(tmp_path, monkeypatch):
    from backend import api
    dist = tmp_path / "frontend" / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>app</html>")
    (dist / "assets" / "app.js").write_text("js")
    monkeypatch.setattr(api, "ROOT", tmp_path)
    client = TestClient(api.create_app(db_path=str(tmp_path / "app.db")))
    assert client.get("/deviations/DEV-2026-001").text == "<html>app</html>"
    assert client.get("/assets/app.js").text == "js"
    assert client.get("/../pyproject.toml").text == "<html>app</html>"
    assert client.get("/api/nope").status_code == 404
    assert client.get("/api/deviations").status_code == 200
