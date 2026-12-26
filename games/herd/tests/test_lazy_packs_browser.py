"""LZ-4 in a real browser: nothing packed is fetched at boot, each part opens on demand, a failed download leaves the
game and its save alone and can be tried again, opening twice is harmless, and Desktop still gets its own views."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

PACK_FILES = ("herd_week.py", "more.js", "more-panel.js", "more-panel.css")
DESKTOP_FILES = ("herd_desk.py", "pc-desk.js", "pc-compare.js", "pc-tools.js")
SAVE = "(() => JSON.stringify(window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries})))()"
FETCHED = "performance.getEntriesByType('resource').map((e) => e.name.split('?')[0].split('/').pop())"


def _watch(page):
    seen = []
    page.context.on("request", lambda r: seen.append(r.url.split("?")[0].rsplit("/", 1)[-1]))
    return seen


def test_classic_boot_fetches_nothing_packed_or_desktop_only(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.wait_for_function("!!document.querySelector('#more-stub button')")
        fetched = page.evaluate(FETCHED)
        assert not [name for name in PACK_FILES + DESKTOP_FILES if name in fetched]
        assert page.errors == []
        browser.close()


def test_more_to_do_and_the_week_load_on_demand_once_and_leave_the_save_alone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.wait_for_function("!!document.querySelector('#more-stub button')")
        before = page.evaluate(SAVE)
        seen = _watch(page)
        page.evaluate("(() => { const b = document.querySelector('#more-stub button'); b.click(); b.click(); })()")
        page.wait_for_selector(".more-dialog", state="visible")
        assert page.locator(".more-overlay").count() == 1 and page.locator(".more-strip").count() == 1
        page.keyboard.press("Escape")
        for _ in range(3):  # open, close, open
            page.click("#ranch-week > summary")
        page.wait_for_selector("#week-box button[data-act=herd]")
        assert sorted(n for n in seen if n in PACK_FILES) == sorted(PACK_FILES)
        page.click("#week-box button[data-act=herd]")
        assert "have 1" in page.inner_text("#week-box")  # one listener only: one cow, not two
        assert page.evaluate(SAVE) == before
        assert page.errors == []
        browser.close()


def test_a_missing_pack_fails_in_words_and_can_be_tried_again(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.wait_for_function("!!document.querySelector('#more-stub button')")
        before = page.evaluate(SAVE)
        page.context.route("**/games/herd/more.js", lambda route: route.fulfill(status=404, body="no"))
        page.context.route("**/games/herd/herd_week.py", lambda route: route.fulfill(status=404, body="no"))
        page.click("#more-stub button")
        page.wait_for_selector(".noyvj-pack-failed")
        assert "404" in page.inner_text(".noyvj-pack-failed")
        page.click(".noyvj-pack-close")
        page.click("#ranch-week > summary")
        page.wait_for_selector(".noyvj-pack-failed")
        page.click(".noyvj-pack-close")
        assert page.evaluate(SAVE) == before
        page.click("#grow-herd-button")  # the game still plays
        assert page.inner_text("#herd-display") == "Herd size: 1"
        page.context.unroute("**/games/herd/more.js")
        page.context.unroute("**/games/herd/herd_week.py")
        page.click("#more-stub button")
        page.wait_for_selector(".more-dialog", state="visible")
        page.keyboard.press("Escape")
        page.click("#ranch-week > summary")  # close
        page.click("#ranch-week > summary")  # and open again
        page.wait_for_selector("#week-box button[data-act=herd]")
        assert page.errors == []
        browser.close()


def test_the_panel_loads_by_itself_when_there_is_something_of_it_to_see(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.wait_for_function("!!document.querySelector('#more-stub button')")
        page.click("#feed-invest-button")  # a gentler farm: an animal comes back
        page.wait_for_function("!!window.HerdMore && !document.querySelector('#more-stub')")
        page.wait_for_function("document.querySelector('.more-arrival').textContent.startsWith('New in your field notebook')")
        assert not page.evaluate("window.HerdMore.isOpen()")
        assert page.errors == []
        browser.close()


def test_the_desktop_page_still_gets_its_views(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function("!!window.HerdDesk && !!document.querySelector('#desk-paddocks')", timeout=90000)
        page.wait_for_function("document.querySelector('#desk-paddocks .desk-paddock-name').textContent !== ''")
        assert errors == []
        browser.close()
