"""The log, the replay clip, hints, a decoy sign-off, settings, difficulty, the tutorial and a reload, in a real page."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")

KEYS = {"U": "ArrowUp", "D": "ArrowDown", "L": "ArrowLeft", "R": "ArrowRight", "G": "g"}


def press(page, moves):
    page.locator("#room-panel").focus()
    for move in moves:
        page.keyboard.press(KEYS[move])


def test_hints_play_the_answer_and_the_log_replays_it(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board svg")
            page.locator('[data-room="r04"]').click()
            for _ in range(3):
                page.get_by_test_id("glitch-hunter-hint").click()
            assert page.locator("#hint-answer").is_visible() and page.locator("#board .gh-hint").count() == 2
            page.get_by_test_id("glitch-hunter-play").click()
            assert page.locator("#stat-found").inner_text() == "1/56"
            assert page.locator("#hint-clip svg").count() == 1
            page.locator("#log-toggle-button").click()
            page.locator("#log-chapters .log-page.found button", has_text="Watch it").click()
            assert page.locator("#log-chapters .clip svg").count() == 1
            assert page.locator("#log-chapters .log-page").count() == 56
            assert page.page_errors == []
        finally:
            browser.close()


def test_a_decoy_is_signed_off_and_survives_a_reload(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board svg")
            page.locator('[data-room="r09"]').click()
            route = page.evaluate("window.pyodide.runPython(\"rooms.BY_ID['r09'].data['exit_route']\")")
            press(page, route)
            page.get_by_test_id("glitch-hunter-signoff").click()
            assert page.locator("#stat-decoys").inner_text() == "1/3"
            page.reload()
            page.wait_for_function("document.querySelector('#stat-decoys').textContent === '1/3'", timeout=90000)
            assert "Room 9." in page.locator("#room-title").inner_text()
            assert page.page_errors == []
        finally:
            browser.close()


def test_settings_difficulty_about_and_the_tutorial(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board svg")
            page.get_by_role("radio", name="Easy").check()
            assert page.locator("#rules-list .rule-mark").count() == 1
            page.locator("#settings-toggle-button").click()
            page.locator("#autoplay-checkbox").uncheck()
            page.locator("#reduced-motion-checkbox").check()
            page.locator("#text-size-increase-button").click()
            assert page.evaluate("localStorage.getItem('glitch-hunter-text-scale')") == "1.1"
            assert page.evaluate("localStorage.getItem('glitch-hunter-reduced-motion')") == "true"
            page.locator("#info-page-toggle-button").click()
            assert page.locator("#info-page-sources li").count() == 3
            page.locator("#changelog-toggle-button").click()
            assert page.locator("#changelog-entries article").count() >= 1
            page.locator("#achievements-toggle-button").click()
            assert page.locator("#achievements-list li").count() == 14
            page.locator("#tutorial-restart-button").click()
            assert page.get_by_text("Night shift").first.is_visible()
            page.keyboard.press("Escape")
            page.get_by_test_id("tutorial-overlay").wait_for(state="hidden")
            assert page.page_errors == []
        finally:
            browser.close()
