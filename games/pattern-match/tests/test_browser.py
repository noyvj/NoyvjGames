"""The real page in a headless browser: play, hints, practice, save and reload, keyboard, a narrow screen."""

import os

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def test_play_a_tape_by_keyboard_and_it_survives_a_reload(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.locator("body").press("/")
        assert page.evaluate("document.activeElement.id") == "pattern"
        page.keyboard.type("ERN")
        page.wait_for_function("document.querySelector('#status').textContent.includes('static still caught')")
        assert page.locator("#lines li.bad").count() == 1 and page.locator("#lines mark").count() == 5
        for _ in range(3):
            page.keyboard.press("ArrowLeft")
        page.keyboard.type("T")
        page.wait_for_function("document.querySelector('#status').textContent.startsWith('Tape cleared')")
        assert page.input_value("#pattern") == "TERN" and page.inner_text("#stat-cleared") == "1/36"
        assert page.locator("#cleared-card").is_visible() and page.locator("#sky-holder .pm-star.lit").count() == 1
        page.press("#pattern", "Escape")
        page.keyboard.press("]")
        assert page.inner_text("#tape-title") == "Call Sign" and page.input_value("#pattern") == ""
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        assert page.inner_text("#stat-cleared") == "1/36" and page.inner_text("#tape-title") == "Call Sign"
        assert page.page_errors == []
        browser.close()


def test_hints_practice_panels_and_reset(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        for _ in range(3):
            page.click("#hint-button")
        assert page.inner_text("#hint-answer-code") == "TERN" and page.locator("#hint-button").is_hidden()
        page.click("#use-button")
        assert page.inner_text("#stat-cleared") == "1/36" and page.input_value("#pattern") == "TERN"
        page.click("#again-button")
        assert page.input_value("#pattern") == "" and page.locator("#hint-answer").is_hidden()
        page.click("#practice-button")
        assert "Practice Static" in page.text_content("#tape-kicker") and page.locator("#lines li").count() >= 8
        page.fill("#code-input", "nope")
        page.click("#code-button")
        assert "five letters" in page.inner_text("#toast")
        for toggle, panel in (("log-toggle-button", "log-panel"), ("toolbox-toggle-button", "toolbox-panel"),
                              ("achievements-toggle-button", "achievements-panel"), ("info-page-toggle-button", "info-page-panel"),
                              ("changelog-toggle-button", "changelog-panel"), ("settings-toggle-button", "settings-panel")):
            page.click("#" + toggle)
            assert page.locator("#" + panel).is_visible()
            page.locator("h1").click()
            page.keyboard.press("Escape")
            assert page.locator("#" + panel).is_hidden(), panel
        page.click("#settings-toggle-button")
        page.click("#reset-button")
        page.get_by_role("button", name="Erase them").click()
        page.wait_for_function("document.querySelector('#stat-cleared').textContent === '0/36'")
        assert page.page_errors == []
        browser.close()


def test_nothing_spills_sideways_at_320_pixels(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=640)
        page.click('[data-chapter="6"]')
        for _ in range(3):
            page.click("#hint-button")
        page.click("#use-button")
        page.click("#log-toggle-button")
        page.click("#toolbox-toggle-button")
        page.click("#achievements-toggle-button")
        page.locator(".legend summary").click()
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()


def test_a_nasty_pattern_is_refused_and_the_page_stays_alive(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click('[data-chapter="6"]')
        page.fill("#pattern", "(.+)+!")
        page.press("#pattern", "Enter")
        assert "too tangled" in page.inner_text("#status")
        page.fill("#pattern", "a")
        page.press("#pattern", "Enter")
        assert "still missed" in page.inner_text("#status")
        assert page.page_errors == []
        browser.close()


def test_an_achievement_toasts_once_and_the_panel_ticks_it(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.fill("#pattern", "TERN")
        page.wait_for_function("document.querySelector('#toast').textContent.includes('First Catch')")
        page.click("#achievements-toggle-button")
        assert page.locator('#achievements-list li.earned[data-achievement-id="first_catch"]').count() == 1
        assert page.locator("#achievements-list li").count() == 14
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        assert "unlocked" not in page.inner_text("#toast")
        browser.close()


def test_the_desktop_boot_plays_without_scrolling_the_page(base):
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1366, "height": 768}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        assert page.locator("#pc-stage > #receiver-panel").count() == 1
        page.fill("#pattern", "TERN")
        page.wait_for_function("document.querySelector('#status').textContent.startsWith('Tape cleared')")
        page.locator('button.pc-icon-button', has_text="🧰").click()
        assert page.locator("#toolbox-panel").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight + 1")
        page.screenshot(path=os.environ.get("PM_SHOT", os.devnull) if os.environ.get("PM_SHOT") else None)
        assert errors == []
        browser.close()


def test_keyboard_focus_stays_on_the_tape_and_chapter_buttons(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.focus("#tape-row .tape-btn:nth-child(2)")
        page.keyboard.press("Enter")
        assert page.inner_text("#tape-title") == "Call Sign"
        assert page.evaluate("document.activeElement.getAttribute('data-tape')") == "c1t2"
        page.focus('[data-chapter="3"]')
        page.keyboard.press("Enter")
        assert page.evaluate("document.activeElement.getAttribute('data-chapter')") == "3"
        browser.close()
