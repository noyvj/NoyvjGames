"""QA-2 regressions that only show in a browser: a damaged cached view, and panels left open while something is found."""
from playwright.sync_api import sync_playwright

from browser_helpers import READY, base, open_game  # noqa: F401  (base is the server fixture)

SOLVE_FIRST = """() => {
  window.pyodide.runPython(`
import puzzle as pz
cset = SETS['presidents-sample']
sec = cset.section_ids[0]
handle_dict({'action': 'start', 'section': sec, 'round': 0})
for i, e in enumerate(pz.make_puzzle(cset, sec, 0).answer):
    handle_dict({'action': 'place', 'event': e, 'slot': i})
handle_dict({'action': 'check'})
`);
  window.ChronicleApp.act({ action: "boot" });
}"""


def test_a_damaged_cached_view_does_not_stop_the_game(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("localStorage.setItem('chronicle:lastview', '{\"puzzle\":{},\"set\":{}}')")
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_selector("#tray .card")
        assert page.page_errors == []
        browser.close()


def test_an_open_archive_and_info_page_follow_new_finds(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#archive-toggle-button")
        page.click("#info-page-toggle-button")
        meter = page.locator("#archive-body .meter-text")
        assert ": 0 of" in meter.inner_text()
        assert "Nothing found yet" in page.locator("#info-dynamic").inner_text()
        page.evaluate(SOLVE_FIRST)
        assert ": 0 of" not in meter.inner_text()
        assert "Nothing found yet" not in page.locator("#info-dynamic").inner_text()
        # a detail that was open stays open through the refresh
        page.locator("#archive-body .tile.found").first.click()
        page.evaluate("window.ChronicleApp.act({action: 'reset'})")
        assert page.locator("#archive-body .arch-detail").count() == 1
        assert page.page_errors == []
        browser.close()


def _status_says(page, words):
    page.wait_for_function("words => document.querySelector('#engine-status').textContent.indexOf(words) >= 0",
                           arg=words, timeout=90000)


def test_a_missing_set_file_is_left_out_or_named_not_written_as_an_error_page(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.route("**/presidents-sample/decisions.json", lambda route: route.fulfill(status=404, body="no"))
        page.reload()
        _status_says(page, "the set has no decisions.json")          # optional: skipped, the set check explains
        page.route("**/presidents-sample/claims.json", lambda route: route.fulfill(status=404, body="no"))
        page.reload()
        _status_says(page, "could not load")                          # needed: the loader says so
        browser.close()
