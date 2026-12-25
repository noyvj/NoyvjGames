"""QA-2: the Desktop page in a narrow window stacks into one readable column instead of crushing its columns, and the
More to do dialog's main buttons are styled like the game's."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_desktop_page_at_phone_width_is_one_readable_column(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.goto(base + "pc.html#play")
        page.wait_for_function("!!document.querySelector('#more-stub button')", timeout=90000)
        widths = page.evaluate("['status', 'region-comparison', 'pc-side'].map((id) => document.getElementById(id).clientWidth)")
        assert min(widths) > 280, widths
        assert page.evaluate("document.documentElement.scrollWidth") <= 360
        assert page.evaluate("document.documentElement.scrollHeight > window.innerHeight")
        page.click("#more-stub button")
        page.wait_for_selector(".more-dialog", state="visible")
        build = page.locator('[data-key="drone-build"]')
        assert build.get_attribute("class") == "primary"
        assert page.page_errors == []
        browser.close()
