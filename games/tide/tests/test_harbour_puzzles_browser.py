"""R4-PI-2, 10, 22, 24, 25: the five new panels in the real page, by keyboard, at phone and desktop widths."""

import pytest
from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")

PANELS = (("life", "rescue"), ("puzzles", "mystery"), ("puzzles", "charts"), ("shelves", "wreck"), ("shelves", "boatyard"))


@pytest.mark.parametrize("width", [320, 1280])
def test_the_new_panels_open_fit_and_answer_to_the_keyboard(base, width):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        for group in ("puzzles", "shelves"):  # LZ-4: opening a group is what fetches its packs
            page.click(f"#harbour-group-{group} > summary")
            page.wait_for_function(f"document.querySelector('#harbour-group-{group}').dataset.loaded === 'true'", timeout=60000)
        page.wait_for_function("document.querySelector('#hb-boatyard-body .hb-row')", timeout=60000)
        page.evaluate("() => { const py = window.pyodide.globals; const s = py.get('runstate').state;"
                      " s.set_storm_mode(true); s.season = 5; py.get('render')(); }")
        for group, panel in PANELS:
            if not page.evaluate(f"document.getElementById('harbour-group-{group}').open"):
                page.click(f"#harbour-group-{group} > summary")
            page.click(f"#hb-{panel} > summary")
        for button in ("#hb-rescue-open-0\\.s", "#hb-mystery-guess-plankton", "#hb-charts-pick-8",
                       "#hb-wreck-survey-9", "#hb-boatyard-fit-mast\\.1"):
            page.focus(button)
            page.keyboard.press("Enter")
        page.click("#hb-charts-check")
        assert "Exactly there" in page.inner_text("#hb-charts-body")
        assert "Solved" in page.inner_text("#hb-mystery-body")
        assert "The Long Lamp" in page.inner_text("#hb-wreck-body")
        assert "Fitted: 1 of 4" in page.inner_text("#hb-boatyard-body")
        for _group, panel in PANELS:
            box = page.evaluate(f"(() => {{ const e = document.getElementById('hb-{panel}');"
                                " return [e.scrollWidth, e.clientWidth]; })()")
            assert box[0] <= box[1] + 1, (panel, box)
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        assert not page.page_errors
        browser.close()
