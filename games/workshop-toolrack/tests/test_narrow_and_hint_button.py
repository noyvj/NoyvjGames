"""A narrow Desktop page keeps the rack full size, and the suggestion button says why it is off on a solved rack."""

import pytest
from browser_helpers import open_game


def ready(page):
    page.wait_for_selector("#board button", timeout=90000)
    skip = page.get_by_test_id("tutorial-skip")
    if skip.count() and skip.is_visible():
        skip.click()


def test_the_rack_is_as_big_on_a_narrow_desktop_page_as_on_the_classic_one(base):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            sizes = []
            for file in ("index.html", "pc.html"):
                page.goto(base + file + "#play")
                ready(page)
                page.locator("#level-chapters [data-level]").last.click()
                sizes.append(page.locator("#board button.cell").first.bounding_box()["width"])
            assert sizes[1] >= sizes[0] - 3, sizes
        finally:
            browser.close()


def test_a_solved_rack_does_not_claim_every_suggestion_was_given(base):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            ready(page)
            page.locator("#hint-button").click()
            # solve it by the engine's own answer, then draw it, keeping the one suggestion that was asked for
            page.evaluate("""() => { window.pyodide.runPython('w = workshop; w.work[w.current] = w.rules.answer(w.level, w.work_of(w.current))');
                window.workshopRefresh(); }""")
            button = page.locator("#hint-button")
            assert button.is_disabled()
            assert button.inner_text() == "Solved, nothing to suggest"
            assert page.page_errors == []
        finally:
            browser.close()
