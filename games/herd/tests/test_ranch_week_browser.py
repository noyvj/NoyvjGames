"""GF-6 in the real page: a week score that could not be posted is sent when the connection returns."""
import pytest


def test_an_unsent_week_score_is_posted_on_reconnect(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    from browser_helpers import open_game
    sent, net = [], {"off": False}

    def scores(route):
        if net["off"]:
            return route.abort("internetdisconnected")
        if route.request.method == "POST":
            sent.append(route.request.post_data_json)
        headers = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"}
        route.fulfill(status=200, content_type="application/json", headers=headers, body='{"accepted": true}')

    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.context.route("**/scores", scores)  # never the real backend
        page.evaluate("localStorage.setItem('hub_bearer_token', 't'); localStorage.setItem('lb-optin:herd:ranch_week', 'true')")
        net["off"] = True
        page.context.set_offline(True)
        page.evaluate("window.herdWeekReport(420, 'Lean start', Date.now() + 100000)")
        page.wait_for_function("!!localStorage.getItem('herd-week-unsent-v1')")
        net["off"] = False
        page.context.set_offline(False)
        page.wait_for_function("!localStorage.getItem('herd-week-unsent-v1')")
        assert [(s["board"], s["score"]) for s in sent] == [("ranch_week", 420)]
        assert page.errors == []
        browser.close()
