"""The real page in headless Chromium: keyboard play, dragging, the save surviving a reload, hints, decorating, starting over, narrow screens and the
Desktop boot."""

import pytest

import sections
from browser_helpers import READY, open_game

playwright = pytest.importorskip("playwright.sync_api")

S1 = sections.BY_ID["s1"]


def place_answer(page, board):
    for cell, item in board["answer"].items():
        tray = page.locator('#tray [data-item="%s"]' % item)
        if tray.get_attribute("aria-pressed") != "true":
            tray.click()
        page.locator('#board [data-cell="%d"]' % cell).click()


def test_restore_a_section_reload_and_decorate(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            place_answer(page, S1)
            assert "Section restored" in page.locator("#status").inner_text()
            assert page.locator("#stat-restored").inner_text() == "1/12" and page.locator("#restored-card").is_visible()
            assert page.locator('#ship [data-section="s1"]').inner_text().count("Restored") == 1
            page.reload()
            page.wait_for_function(READY, timeout=90000)
            page.wait_for_function("document.querySelector('#stat-restored').textContent === '1/12'")
            page.locator("#decorate-button").click()
            page.locator('#ornaments [data-ornament="rock"]').click()
            hull = min(S1["hull"])
            page.locator('#board [data-cell="%d"]' % hull).click()
            assert "rock" in page.locator('#board [data-cell="%d"]' % hull).get_attribute("aria-label")
            assert page.page_errors == []
        finally:
            browser.close()


def test_keyboard_play_and_focus_stays_on_the_deck(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.locator('#board [data-cell="0"]').focus()
            page.keyboard.press("1")
            assert page.locator("#held-line").is_visible()
            page.keyboard.press("ArrowRight")
            page.keyboard.press("ArrowDown")
            assert page.evaluate("document.activeElement.getAttribute('data-cell')") == "5"
            page.keyboard.press("Home")
            page.keyboard.press("Enter")
            assert page.locator("#stat-placed").inner_text() == "1"
            assert page.evaluate("document.activeElement.getAttribute('data-cell')") == "4"
            page.keyboard.press("Delete")
            assert page.locator('#board [data-cell="4"]').get_attribute("aria-label").endswith("Floor")
            page.keyboard.press("]")
            assert page.locator("#section-title").inner_text() == sections.BY_ID["s2"]["name"]
            assert page.page_errors == []
        finally:
            browser.close()


def test_drag_from_the_tray_and_back(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            cell, item = next(iter(S1["answer"].items()))
            target = page.locator('#board [data-cell="%d"]' % cell)
            target.scroll_into_view_if_needed()
            page.locator('#tray [data-item="%s"]' % item).drag_to(target)
            assert page.locator("#stat-placed").inner_text() == "1"
            assert "filled" in target.get_attribute("class")
            target.drag_to(page.locator("#tray"))
            assert "filled" not in target.get_attribute("class") and page.locator(".drag-ghost").count() == 0
            assert page.page_errors == []
        finally:
            browser.close()


def test_hints_book_difficulty_and_start_over(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            button = page.locator("#hint-button")
            assert button.inner_text() == "Would you like a suggestion?"
            button.click()
            button.click()
            assert page.locator("#board .cell.ghosted").count() == 1
            button.click()
            page.locator("#apply-button").click()
            assert page.locator("#stat-restored").inner_text() == "1/12"
            page.locator("#book-toggle-button").click()
            page.wait_for_selector("#book-shelves .card.found")
            assert page.locator("#book-shelves .card.found").count() == 4
            page.locator('#difficulty-slot input[value="easy"]').check()
            page.locator('#ship [data-section="s3"]').click()
            page.locator('#tray [data-item="lamp"]').click()
            assert page.locator("#board .cell.helpful").count() > 0
            page.locator("#settings-toggle-button").click()
            page.locator("#reset-button").click()
            page.get_by_role("button", name="Erase it").click()
            assert page.locator("#stat-restored").inner_text() == "0/12"
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width", [320, 360])
def test_the_biggest_deck_fits_a_narrow_screen(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width=width, height=740)
        try:
            page.locator('#ship [data-section="s12"]').click()
            assert page.locator("#board .cell").count() == 49
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            size = page.locator('#board [data-cell="0"]').bounding_box()
            assert size["width"] >= (44 if width >= 360 else 38) and abs(size["width"] - size["height"]) < 2
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_desktop_boot_plays_without_scrolling_the_page(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width=1440, height=900)
        try:
            page.goto(base + "pc.html#play")
            page.wait_for_function(READY, timeout=90000)
            place_answer(page, S1)
            page.locator('#ship [data-section="s12"]').click()
            over = page.evaluate("[document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight]")
            assert over == [0, 0]
            assert page.evaluate("window.scrollY") == 0
            assert page.page_errors == []
        finally:
            browser.close()
