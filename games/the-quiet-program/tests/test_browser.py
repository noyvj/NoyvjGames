"""The real page: keys and buttons, the suggestion ladder, the panels, Quiet Hours and endings, a narrow phone and the Desktop boot."""

import pytest
from browser_helpers import READY, open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_keys_suggestion_panels_and_endings(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.locator("h1").click()
            page.keyboard.press("1")
            assert page.locator("#pending-list li").count() == 1
            page.keyboard.press("x")
            assert page.locator("#pending-list li.empty").count() == 1
            page.evaluate("window.QuietProgramApp.go({action: 'evening', id: 'c5e6'})")
            for _ in range(3):
                page.get_by_test_id("qp-hint").click()
            assert page.locator("#advice button.suggested").count() >= 1
            page.get_by_test_id("qp-route").click()
            assert "Delivered" in page.inner_text("#result-card")
            page.click("#map-toggle-button")
            assert "1 of 14 stations lit" in page.inner_text("#map-panel")
            page.click("#archive-toggle-button")
            assert "1 of 40" in page.inner_text("#archive-panel")
            page.click("#quiet-toggle-button")
            page.get_by_test_id("qp-hour-1").click()
            for _ in range(5):
                page.get_by_test_id("qp-hour-next").click()
            assert "2 of 40" in page.inner_text("#archive-panel")
            page.get_by_test_id("qp-ending-archived").click()
            assert "quiet drive" in page.inner_text("#endings-list")
            page.click("#info-page-toggle-button")
            assert page.locator("#info-page-sources a").count() == 3 and "invented" in page.inner_text("#info-page-panel")
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width,height", [(360, 740), (320, 640)])
def test_a_phone_never_scrolls_sideways(base, width, height):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        try:
            for eid in ("c1e1", "c5e6"):
                page.evaluate("window.QuietProgramApp.go({action: 'evening', id: '%s'})" % eid)
                assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_desktop_boot_plays(base):
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.get_by_test_id("qp-say-s-A-hm-sd").click()
        page.get_by_test_id("qp-send").click()
        assert "Beat 2 of 3" in page.inner_text("#beat-line")
        assert page.evaluate("document.documentElement.scrollHeight - document.documentElement.clientHeight") <= 1
        assert errors == []
        browser.close()
