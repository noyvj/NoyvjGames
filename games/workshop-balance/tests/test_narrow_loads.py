"""On a phone every post's load fits inside the post, however long the number."""

import pytest
from browser_helpers import open_game


@pytest.mark.parametrize("file", ["index.html", "pc.html"])
def test_no_load_spills_out_of_its_post(base, file):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            page.goto(base + file + "#play")
            page.wait_for_selector("#board button", timeout=90000)
            skip = page.get_by_test_id("tutorial-skip")
            if skip.count() and skip.is_visible():
                skip.click()
            for button in page.locator("#level-chapters [data-level]").all():
                button.click()
                # the widest reading a post can show: a decimal load over a two-figure limit, inside a prop's thick border
                spilled = page.evaluate("""() => [...document.querySelectorAll('.plan button.post')].filter(b => {
                    const t = b.querySelector('.tiny'), was = t.textContent; t.textContent = '11.8/13';
                    const over = t.getBoundingClientRect().width > b.clientWidth + 0.5; t.textContent = was; return over; }).length""")
                assert spilled == 0, button.get_attribute("data-level")
            assert page.page_errors == []
        finally:
            browser.close()
