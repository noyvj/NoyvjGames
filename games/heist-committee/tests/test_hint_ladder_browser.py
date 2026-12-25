"""QI-54: the hint ladder on the plan screen at 320px."""
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_ladder_gives_all_three_rungs_and_fits(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=800)
        page.wait_for_function("window.HC && window.HC.view", timeout=90000)
        page.click("[data-testid=heist-take-pigeon_museum]")
        page.click("[data-testid=heist-to-recruit]")
        ids = page.eval_on_selector_all("[data-testid^=heist-hire-]", "els=>els.map(e=>e.dataset.testid.replace('heist-hire-',''))")
        for i in ids[:5]:
            page.click("[data-testid=heist-hire-%s]" % i)
        page.click("[data-testid=heist-confirm-crew]")
        ask = page.locator("#hint-slot .noyvj-hints-ask")
        ask.wait_for(state="visible")
        ask.scroll_into_view_if_needed()
        ask.click()
        ask.click()
        ask.click()
        page.click("#hint-slot .noyvj-hints-yes")
        assert page.locator("#hint-slot .noyvj-hints-item").count() == 3
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()
