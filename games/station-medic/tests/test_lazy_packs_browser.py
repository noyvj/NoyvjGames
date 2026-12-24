"""LZ-5 in a real browser: later chapters are not fetched at boot, opening one fetches it once, and a saved shift in a later
chapter comes back after a reload. `pip install playwright && playwright install chromium`."""

import re

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

from browser_helpers import open_game  # noqa: E402


def _chapter_files(seen):
    return sorted(re.search(r"cases_\d\.py", url).group(0) for url in seen if re.search(r"cases_\d\.py", url))


@pytest.mark.parametrize("page_name", ["index.html", "pc.html"])
def test_a_chapter_loads_when_first_opened_and_a_saved_shift_returns(base, page_name):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        seen = []
        page.on("request", lambda r: seen.append(r.url))
        page.goto(base + page_name + "#play")
        page.reload()
        ready = "document.querySelector('#engine-status').textContent === ''"
        page.wait_for_function(ready, timeout=90000)
        assert set(_chapter_files(seen)) == {"cases_1.py"}
        page.evaluate("document.querySelector('[data-testid=\"station-medic-shift-5-2\"]').click()")
        page.wait_for_function("window.stationMedicView().shift.id === '5-2'")
        assert _chapter_files(seen).count("cases_5.py") == 1 and "cases_4.py" not in _chapter_files(seen)
        del seen[:]
        page.reload()
        page.wait_for_function(ready, timeout=90000)
        page.wait_for_function("window.stationMedicView && window.stationMedicView() && window.stationMedicView().shift.id === '5-2'")
        assert set(_chapter_files(seen)) == {"cases_1.py", "cases_5.py"}
        # the save widget's path: load_state with a shift whose chapter is not on the page
        page.evaluate("window.pyodide.globals.get('load_state')(window.pyodide.toPy({cur: '7-1'}))")
        page.wait_for_function("window.stationMedicView().shift.id === '7-1'")
        assert not page.page_errors, page.page_errors
        browser.close()
