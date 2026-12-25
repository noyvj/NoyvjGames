"""QA-1: the community comparison must come back after its one-minute cache goes stale (community-compare.js)."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

ANSWER = '{"suppressed": false, "percentile": 20, "count": 30}'


def test_a_stale_answer_is_fetched_again_not_lost(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        calls = []

        def answer(route):
            calls.append(route.request.url)
            route.fulfill(status=200, content_type="application/json", body=ANSWER,
                          headers={"Access-Control-Allow-Origin": "*"})

        # registered after open_game's blanket block, so this route wins
        page.context.route("**/stats/games/thaw/percentile**", answer)
        page.wait_for_function("document.querySelector('#output-invest-button').textContent !== 'Loading...'")
        page.evaluate("""() => {
            const el = document.createElement('p'); el.id = 'community-compare-display'; el.textContent = 'fallback';
            document.body.appendChild(el);
            document.querySelectorAll('#community-compare-panel #community-compare-display').forEach(n => n.remove());
            window.thawCompare(1.0);
        }""")
        read = "document.getElementById('community-compare-display').textContent"
        page.wait_for_function(read + ".indexOf('30 other saved regions') >= 0")
        page.evaluate("""() => {
            const later = Date.now() + 120000; Date.now = () => later;
            document.getElementById('community-compare-display').textContent = 'fallback';
            window.thawCompare(1.0);
        }""")
        page.wait_for_function(read + ".indexOf('30 other saved regions') >= 0", timeout=5000)
        assert len(calls) == 2
        assert page.page_errors == []
        browser.close()
