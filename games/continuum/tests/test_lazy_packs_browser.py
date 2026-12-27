"""LZ-4 in a real browser: no pack is fetched at boot, each arrives on its first use, a failed download leaves the
game alone and can be tried again, and pressing twice fetches once."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import open_game  # noqa: E402

PACK_FILES = ("info_content.py", "timelapse.py", "continuum_timelapse.py", "lantern.py", "continuum_lantern.py", "lantern.js")
FETCHED = "performance.getEntriesByType('resource').map((e) => e.name.split('/').pop())"


def _watch(page):
    seen = []
    page.context.on("request", lambda r: seen.append(r.url.split("?")[0].rsplit("/", 1)[-1]))
    return seen


def test_packs_arrive_on_first_use_and_only_once(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        fetched = page.evaluate(FETCHED)
        assert not [name for name in PACK_FILES + ("lazy-packs.js", "modules.json") if name in fetched]
        seen = _watch(page)
        page.evaluate("(() => { const b = document.getElementById('timelapse-toggle-button'); b.click(); b.click(); })()")
        page.wait_for_selector("#timelapse-panel", state="visible")
        assert [n for n in seen if n.endswith("timelapse.py")] == ["timelapse.py", "continuum_timelapse.py"]
        page.click("#timelapse-toggle-button")
        page.wait_for_selector("#timelapse-panel", state="hidden")
        page.click("#timelapse-toggle-button")
        page.wait_for_selector("#timelapse-panel", state="visible")

        page.click("#lantern-toggle-button")
        page.wait_for_selector("#lantern-walk", state="visible")
        page.keyboard.press("Escape")
        page.wait_for_selector("#lantern-walk", state="hidden")
        page.click("#lantern-toggle-button")
        page.wait_for_selector("#lantern-walk", state="visible")
        assert page.locator("#lantern-walk").count() == 1
        page.keyboard.press("Escape")

        page.click("#real-world-note summary")
        page.wait_for_function("document.getElementById('real-world-text').innerText.startsWith('In the real world')")
        assert page.is_visible("#real-world-source")
        page.click("#info-page-toggle-button")
        page.wait_for_function("document.querySelectorAll('#info-page-sources li').length > 0")
        for name in PACK_FILES:
            assert seen.count(name) == 1, name
        assert page.errors == []
        browser.close()


def test_a_pack_that_cannot_be_fetched_leaves_the_game_alone_and_can_be_retried(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.context.route("**/timelapse.py", lambda route: route.abort())
        page.context.route("**/info_content.py", lambda route: route.abort())
        page.evaluate("document.getElementById('timelapse-toggle-button').click()")
        page.wait_for_selector(".noyvj-pack-close")
        page.click(".noyvj-pack-close")
        page.wait_for_function("!document.getElementById('timelapse-toggle-button').hasAttribute('aria-busy')")
        assert page.is_hidden("#timelapse-panel")

        page.evaluate("document.getElementById('info-page-toggle-button').click()")
        page.wait_for_selector(".noyvj-pack-close")
        page.click(".noyvj-pack-close")
        page.wait_for_function("document.getElementById('info-page-framing').innerText.includes('could not be loaded')")

        page.evaluate("document.getElementById('speed-1x-button').click()")
        page.wait_for_function("document.getElementById('season-display').innerText !== 'Season 1'", timeout=60000)

        page.context.unroute("**/timelapse.py")
        page.context.unroute("**/info_content.py")
        page.evaluate("document.getElementById('timelapse-toggle-button').click()")
        page.wait_for_selector("#timelapse-panel", state="attached")
        page.wait_for_function("!document.getElementById('timelapse-panel').hidden")
        page.evaluate("(() => { const b = document.getElementById('info-page-toggle-button'); b.click(); b.click(); })()")
        page.wait_for_function("document.querySelectorAll('#info-page-sources li').length > 0")
        assert page.errors == []
        browser.close()
