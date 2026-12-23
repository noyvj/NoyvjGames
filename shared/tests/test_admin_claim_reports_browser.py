"""admin.html's Claim reports panel (planning/TODO.md CH-6): lists Chronicle claim reports, escapes them and
marks them done or fixed. The backend is answered by the test."""

import json

SIGNED_IN = "localStorage.setItem('hub_bearer_token','tok-owner');"
ROW = {"id": "c1", "game_id": "chronicle", "set_id": "presidents-sample", "set_version": 1, "claim_id": "c-e-oath",
       "claim_text": "An oath <b>was</b> taken", "confidence": "documented", "reason": "wrong_date", "note": "<img src=x>",
       "created_at": "2026-12-24T10:00:00Z", "is_resolved": False, "resolved_at": None, "is_fixed": False,
       "fixed_note": None, "fixed_at": None}


def open_admin(harness, rows):
    h = harness(init_scripts=[SIGNED_IN])
    h.api_responses[("GET", "/users/me")] = (200, {"username": "noyvj"})
    if rows is not None:
        h.api_responses[("GET", "/claim-reports")] = (200, rows)
    h.goto("/admin.html")
    return h


def test_claims_are_listed_escaped_and_can_be_marked(harness):
    h = open_admin(harness, [ROW])
    h.page.wait_for_function("document.querySelector('#claims-table tbody').textContent.includes('oath')")
    text = h.page.inner_text("#claims-table tbody")
    assert "An oath <b>was</b> taken" in text and "The date looks wrong" in text and "<img src=x>" in text
    assert h.page.query_selector("#claims-table b, #claims-table img") is None
    h.api_responses[("PATCH", "/claim-reports/c1/fixed")] = (200, dict(ROW, is_fixed=True))
    h.page.click("#claims-table input[type=checkbox]")
    h.page.wait_for_function("document.querySelector('#claims-table input[type=checkbox]').checked")
    h.api_responses[("PATCH", "/claim-reports/c1")] = (200, dict(ROW, is_fixed=True, is_resolved=True))
    h.page.click("#claims-table button")
    h.page.wait_for_function("document.querySelector('#claims-table .empty-row') !== null")
    patches = [(c[1], json.loads(c[2])) for c in h.api_calls if c[0] == "PATCH"]
    assert patches == [("/claim-reports/c1/fixed", {"fixed": True}), ("/claim-reports/c1", {"resolved": True})]
    assert h.errors == []


def test_an_older_server_shows_a_plain_message(harness):
    h = open_admin(harness, None)
    h.page.wait_for_function("document.getElementById('claims-status').textContent.includes('not available yet')")
    assert h.errors == []
