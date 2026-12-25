"""F-12: with no network the feedback stays on this device (shared/offline-status.js) and is sent on reconnect."""
import pytest

QUEUE = "JSON.parse(localStorage.getItem('noyvj-outbox-v1') || '[]')"


def test_feedback_waits_on_the_device_and_is_sent_when_the_connection_returns(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    from browser_helpers import open_game
    sent = []

    def ratings(route):
        sent.append(route.request.post_data)
        route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body="{}")

    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        pill = "document.getElementById('noyvj-offline-pill')"
        assert page.evaluate(f"{pill}.hidden") is True
        page.context.set_offline(True)
        page.wait_for_function(f"!{pill}.hidden")
        assert page.evaluate(f"{pill}.textContent") == "Offline: community stats paused"
        page.evaluate("""['feedback-yes-button', 'feedback-intervention-yes-button', 'feedback-submit-button']
            .forEach((id) => document.getElementById(id).click())""")
        page.wait_for_function("document.getElementById('feedback-status').textContent.startsWith('Saved on this device')")
        assert len(page.evaluate(QUEUE)) == 1 and sent == []
        page.context.route("**/ratings", ratings)
        page.context.set_offline(False)
        page.wait_for_function(f"{pill}.hidden && !localStorage.getItem('noyvj-outbox-v1')")
        assert len(sent) == 1 and '"game_slug":"thaw"' in sent[0]
        browser.close()
