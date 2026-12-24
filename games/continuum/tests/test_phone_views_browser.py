"""The phone layout's touch features in a real browser (R4-COMO-1 to 10). Skips without playwright."""

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from pointer_helpers import fits, open_page  # noqa: E402


def phone(p, base, width=360, height=740, storage=None):
    return open_page(p, base, "index.html", width, height, touch=True, storage=storage)


def test_four_tabs_fit_320px_and_show_their_own_section(base):
    with sync_playwright() as p:
        browser, page = phone(p, base, width=320, height=700)
        assert page.locator("#cx-tabbar [role=tab]").count() == 4
        for tab, section, hidden in (("research", "#research", "#log"), ("lookback", "#revisit", "#research"),
                                     ("log", "#log", "#revisit"), ("city", "#work", "#research")):
            page.click(f"#cx-tab-{tab}")
            assert page.locator(section).is_visible() and page.locator(hidden).is_hidden(), tab
            assert page.get_attribute(f"#cx-tab-{tab}", "aria-selected") == "true"
            assert fits(page), tab
        page.focus("#cx-tab-city")
        page.keyboard.press("ArrowRight")
        assert page.locator("#research").is_visible()
        page.set_viewport_size({"width": 1280, "height": 800})
        page.wait_for_timeout(300)
        assert page.locator("#cx-tabbar").is_hidden() and page.locator("#log").is_visible()
        assert page.errors == []
        browser.close()
