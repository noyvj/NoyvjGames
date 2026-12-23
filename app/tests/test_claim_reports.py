"""CH-6: Chronicle claim reports and their triage."""

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)
ADMIN = {"X-Admin-Token": "test-admin-token"}
GOOD = {"kind": "chronicle-claim-report", "set_id": "presidents-sample", "set_version": 1, "set_status": "sample-draft",
        "claim_id": "c-e-washington-oath-date", "claim_text": "Washington took the oath.", "confidence": "documented",
            "source_urls": ["https://example.org/a"], "reason": "wrong_date", "note": "  check this  "}


def test_a_report_is_stored_without_any_account_and_can_be_marked():
    token = client.post("/auth/signup", json={"username": "claim_user", "password": "pw"}).json()["bearer_token"]
    res = client.post("/claim-reports", json=GOOD, headers={"Authorization": "Bearer " + token})
    assert res.status_code == 200 and res.json()["received"] is True
    rows = client.get("/claim-reports", headers=ADMIN).json()
    row = [r for r in rows if r["id"] == res.json()["id"]][0]
    assert row["note"] == "check this" and row["game_id"] == "chronicle" and row["is_resolved"] is False
    assert not any(k in row for k in ("user_id", "username", "source_urls"))
    done = client.patch("/claim-reports/" + row["id"], json={"resolved": True}, headers=ADMIN).json()
    assert done["is_resolved"] is True and done["resolved_at"]
    fixed = client.patch("/claim-reports/%s/fixed" % row["id"], json={"fixed": True, "note": "n" * 900}, headers=ADMIN).json()
    assert fixed["is_fixed"] is True and len(fixed["fixed_note"]) == 300
    assert row["id"] not in [r["id"] for r in client.get("/claim-reports?resolved=false", headers=ADMIN).json()]


def test_bad_input_is_refused_and_reading_needs_admin():
    for patch in ({"set_id": "../x"}, {"claim_id": "<b>"}, {"reason": "spite"}, {"confidence": "sure"}, {"note": "x" * 501},
                  {"claim_text": ""}, {"claim_text": "x" * 1001}, {"set_version": -1}):
        assert client.post("/claim-reports", json=dict(GOOD, **patch)).status_code == 422, patch
    assert client.get("/claim-reports").status_code in (401, 403)
    assert client.patch("/claim-reports/nope", json={"resolved": True}).status_code in (401, 403)
    assert client.patch("/claim-reports/nope", json={"resolved": True}, headers=ADMIN).status_code == 404


def test_reports_are_rate_limited():
    statuses = [client.post("/claim-reports", json=GOOD).status_code for _ in range(32)]
    assert statuses[:30] == [200] * 30 and statuses[-1] == 429
