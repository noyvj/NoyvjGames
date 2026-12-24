"""F-12 (Herd first): the offline pill and the feedback outbox from shared/offline-status.js, in the real page."""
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
        browser, page = open_game(p, base, 360, 740)
        pill = "document.getElementById('noyvj-offline-pill')"
        assert page.evaluate(f"{pill}.hidden") is True
        page.context.set_offline(True)
        page.wait_for_function(f"!{pill}.hidden")
        assert page.evaluate(f"{pill}.textContent") == "Offline: community stats paused"
        page.evaluate("""['feedback-yes-button', 'feedback-decoupling-tax-button', 'feedback-submit-button']
            .forEach((id) => document.getElementById(id).click())""")
        page.wait_for_function("document.getElementById('feedback-status').textContent.startsWith('Saved on this device')")
        assert len(page.evaluate(QUEUE)) == 1 and sent == []
        page.context.route("**/ratings", ratings)
        page.context.set_offline(False)
        page.wait_for_function(f"{pill}.hidden && !localStorage.getItem('noyvj-outbox-v1')")
        assert len(sent) == 1 and '"game_slug":"herd"' in sent[0]
        assert page.errors == []
        browser.close()


def test_only_the_ratings_address_is_ever_kept(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    from browser_helpers import open_game
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.context.set_offline(True)
        refused = page.evaluate("""window.NoyvjOffline.submit('https://example.invalid/x', {a: 1})
            .then(() => 'kept', () => 'refused')""")
        assert refused == "refused" and page.evaluate(QUEUE) == []
        browser.close()


def test_the_pyodide_files_the_page_used_are_kept_for_offline_starts(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    from browser_helpers import open_game
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        kept = page.evaluate("window.NoyvjOffline.keepRuntime()")
        assert kept >= 3   # pyodide.js, the wasm and the standard library
        names = page.evaluate("caches.open('runtime-cdn-cache-v1').then((c) => c.keys()).then((k) => k.map((r) => r.url))")
        assert any(name.endswith("pyodide.asm.wasm") for name in names)
        assert page.errors == []
        browser.close()
