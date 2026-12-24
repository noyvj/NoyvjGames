"""The real page in headless Chromium: clicking the drawing, the keyboard crosshair, Look closer, the list view, the save surviving a reload, hints,
starting over and the Desktop boot."""

import pytest

import rooms
from browser_helpers import READY, open_game

playwright = pytest.importorskip("playwright.sync_api")


def click_room(page, x, y, frame="now"):
    svg = page.locator('#frames .frame[data-frame="%s"] svg' % frame)
    size = svg.bounding_box()
    svg.click(position={"x": size["width"] * x / 360, "y": size["height"] * y / 270})     # scrolls the frame into view first


def centre(anomaly):
    x, y, w, h = anomaly["rects"][0]
    return x + w / 2, y + h / 2


def test_survey_a_room_by_clicking_then_reload(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            anomaly = rooms.anomalies("r01")[0]
            click_room(page, *centre(anomaly))
            assert page.locator("#file-card").is_visible()
            wrong = "added" if anomaly["kind"] != "added" else "missing"
            page.locator('#kind-buttons [data-kind="%s"]' % wrong).click()
            assert "Not that" in page.locator("#file-answer-line").inner_text()
            page.locator('#kind-buttons [data-kind="%s"]' % anomaly["kind"]).click()
            for other in rooms.anomalies("r01")[1:]:
                click_room(page, *centre(other))
                page.locator('#kind-buttons [data-kind="%s"]' % other["kind"]).click()
            assert "Surveyed" in page.locator("#left-line").inner_text()
            assert page.locator("#stat-rooms").inner_text() == "1/24" and page.locator("#stat-entries").inner_text() == "3/105"
            page.reload()
            page.wait_for_function(READY, timeout=90000)
            page.wait_for_function("document.querySelector('#stat-entries').textContent === '3/105'")
            assert page.page_errors == []
        finally:
            browser.close()


def test_keyboard_lens_list_and_hints(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            frame = page.locator('#frames .frame[data-frame="now"]')
            frame.focus()
            page.keyboard.press("ArrowRight")
            page.keyboard.press("l")
            assert page.locator("#lens-card").is_visible()
            page.locator("#lens-close-button").click()
            assert not page.locator("#lens-card").is_visible()
            page.locator("#hint-button").click()
            assert page.locator("#hint-nudge").inner_text().startswith("Nudge:")
            page.locator("#list-view summary").click()
            page.locator('#list-last [data-key="clock"]').click()
            assert page.locator("#file-card").is_visible()
            page.keyboard.press("1")                                  # the first kind is Missing
            assert page.locator("#stat-entries").inner_text() == "1/105"
            assert page.page_errors == []
        finally:
            browser.close()


def test_flipping_frames_and_starting_over(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 390, 800)
        try:
            assert not page.locator("#figure-last").is_visible()
            page.locator("#compare-button").click()
            assert page.locator("#figure-last").is_visible() and not page.locator("#figure-now").is_visible()
            page.locator("#compare-button").click()
            click_room(page, *centre(rooms.anomalies("r01")[0]))
            page.locator('#kind-buttons [data-kind="missing"]').click()
            page.locator("#settings-toggle-button").click()
            page.locator("#reset-button").click()
            page.get_by_role("button", name="Erase it").click()
            assert page.locator("#stat-entries").inner_text() == "0/105"
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_desktop_boot_shows_both_frames_without_scrolling_the_page(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        try:
            page.goto(base + "pc.html#play")
            page.wait_for_function(READY, timeout=90000)
            assert page.locator("#figure-last").is_visible() and page.locator("#figure-now").is_visible()
            anomaly = rooms.anomalies("r01")[0]
            click_room(page, *centre(anomaly), frame="last")
            assert page.locator('#kind-buttons [data-kind="missing"]').is_visible()
            assert page.evaluate("document.documentElement.scrollHeight") <= 900
            assert page.page_errors == []
        finally:
            browser.close()
