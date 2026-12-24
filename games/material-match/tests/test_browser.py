"""The real page in a headless browser: a brief is finished, the save comes back after a reload, and it fits a phone."""

from browser_helpers import READY, open_game

playwright_sync = __import__("pytest").importorskip("playwright.sync_api")


def put(page, material):
    page.click('[data-testid="material-match-put-%s"]' % material)


def test_a_brief_is_finished_saved_and_still_there_after_a_reload(base):
    with playwright_sync.sync_playwright() as p:
        browser, page = open_game(p, base)
        put(page, "aluminium")
        page.click("#check-button")
        assert "Not yet" in page.inner_text("#verdict-title")
        put(page, "steel")
        page.click("#check-button")
        assert "Cleared" in page.inner_text("#verdict-title")
        assert page.inner_text("#stat-cleared") == "1"
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        assert page.inner_text("#stat-cleared") == "1" and "Steel" in page.inner_text("#tray-text")
        page.click("#book-toggle-button")
        assert "1 of 30" in page.inner_text("#book-summary")
        assert page.page_errors == []
        browser.close()


def test_a_two_part_brief_can_be_done_from_the_keyboard(base):
    with playwright_sync.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click('[data-brief="t8"]')
        for material in ("stainless", "rubber"):
            page.focus('[data-testid="material-match-put-%s"]' % material)
            page.keyboard.press("Enter")
        page.focus("#check-button")
        page.keyboard.press("Enter")
        assert "Cleared" in page.inner_text("#verdict-title")
        assert page.evaluate("document.activeElement.id") == "verdict"
        assert page.page_errors == []
        browser.close()


def test_the_hint_ladder_greys_the_shelf_and_the_answer_clears(base):
    with playwright_sync.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#hint-button")
        page.click("#hint-button")
        assert page.locator(".card.greyed").count() > 10
        page.click("#hint-button")
        page.get_by_role("button", name="Show the answer").last.click()
        page.click("#use-answer-button")
        page.click("#check-button")
        assert "Cleared" in page.inner_text("#verdict-title")
        assert page.page_errors == []
        browser.close()


def test_a_320_pixel_phone_has_no_sideways_scroll_on_any_panel(base):
    with playwright_sync.sync_playwright() as p:
        browser, page = open_game(p, base, 320, 640)
        for button in ("book", "changelog", "settings", "info-page"):
            page.click("#%s-toggle-button" % button)
            assert page.evaluate("document.documentElement.scrollWidth") <= 320, button
        page.click("#hint-button")
        page.click('[data-testid="material-match-note-0"]')
        put(page, "steel")
        page.click("#check-button")
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()


def test_an_achievement_is_announced_once(base):
    with playwright_sync.sync_playwright() as p:
        browser, page = open_game(p, base)
        put(page, "steel")
        page.click("#check-button")
        assert "First Part" in page.inner_text("#toast")
        page.click("#achievements-toggle-button")
        assert "1 of 14 earned" in page.inner_text("#achievements-count")
        page.click("#check-button")
        assert "unlocked" not in page.inner_text("#toast")
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        assert page.inner_text("#toast").strip() == "" and "(1/14)" in page.inner_text("#achievements-toggle-button")
        assert page.page_errors == []
        browser.close()


def test_the_desktop_layout_plays_with_the_same_save_and_opens_windows(base):
    with playwright_sync.sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 720)
        put(page, "steel")
        page.click("#check-button")
        page.goto(base + "pc.html#play")
        page.wait_for_function(READY, timeout=90000)
        assert page.inner_text("#stat-cleared") == "1"
        page.get_by_role("button", name="Materials Book").first.click()
        assert page.is_visible("#book-list")
        page.keyboard.press("Escape")
        assert not page.is_visible("#book-list")
        assert page.evaluate("document.documentElement.scrollHeight") <= 720
        assert page.page_errors == []
        browser.close()
