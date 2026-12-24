"""The real page in a headless browser: the board, preview, keys, panels, reset, a narrow screen and a late wood."""

import json

import pytest

import solver
import wood
import woods
from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def late_save():
    """Four chapters cleared, standing in a wood of the fifth."""
    best = {w["id"]: solver.solve(wood.Wood(w)) for w in woods.ALL[:32]}
    return json.dumps({"best": best, "current": "c5w7", "schema": 1})


def load(page, text):
    page.evaluate("s => localStorage.setItem('fog-rescue:state', s)", text)
    page.reload()
    page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)


def test_step_back_restore_check_panels_and_reset(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#check-button")
        assert "at the fewest" in page.inner_text("#status")
        page.click('#board-lamps .lamp.reach')
        assert "1 step backs" not in page.inner_text("#tally")
        page.click("#back-button")
        assert "1 step backs" in page.inner_text("#tally")
        page.click('#board-lamps .lamp.reach')
        page.keyboard.press("r")
        assert "Lanterns lit: 0" in page.inner_text("#wood-line")
        page.keyboard.press("]")
        assert page.inner_text("#wood-title").lower() == woods.ALL[1]["name"].lower()
        for toggle, panel in (("found-toggle-button", "found-panel"), ("cast-toggle-button", "cast-panel"),
                              ("achievements-toggle-button", "achievements-panel"), ("info-page-toggle-button", "info-page-panel"),
                              ("changelog-toggle-button", "changelog-panel"), ("settings-toggle-button", "settings-panel")):
            page.click("#" + toggle)
            assert page.locator("#" + panel).is_visible()
            page.locator("h1").click()
            page.keyboard.press("Escape")
            assert page.locator("#" + panel).is_hidden(), panel
        assert page.locator("#found-cards .card").count() == 40 and page.locator("#cast-people li").count() == 12
        page.click("#settings-toggle-button")
        page.click("#fog-checkbox")
        assert page.evaluate("getComputedStyle(document.querySelector('.fog')).display") == "none"
        page.click("#glow-checkbox")
        assert page.evaluate("getComputedStyle(document.querySelector('.glow')).display") == "none"
        page.click("#reset-button")
        page.get_by_role("button", name="Erase them").click()
        assert page.locator("#stat-cleared").inner_text() == "0/40"
        assert page.page_errors == []
        browser.close()


def test_the_difficulty_choice_changes_the_preview(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click('[data-wood="c1w3"]')
        lamp = page.locator("#board-lamps .lamp.reach").first
        lamp.hover()
        assert "would move" in page.inner_text("#preview") or "Nobody" in page.inner_text("#preview")
        page.locator('#difficulty-slot [data-level="easy"]').click()
        page.mouse.move(0, 0)
        lamp.hover()
        assert "Would walk" in page.inner_text("#preview") and page.locator("#board-ghosts .ghost").count() >= 1
        page.locator('#difficulty-slot [data-level="hard"]').click()
        page.mouse.move(0, 0)
        lamp.hover()
        assert page.inner_text("#preview").strip() == ""
        assert page.page_errors == []
        browser.close()


def test_nothing_spills_sideways_and_lanterns_stay_big_at_360_pixels(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width=360, height=740)
        load(page, late_save())
        assert page.inner_text("#wood-title").lower() == woods.BY_ID["c5w7"]["name"].lower()
        for lamp in page.locator("#board-lamps .lamp").all():
            box = lamp.bounding_box()
            assert box["width"] >= 44 and box["height"] >= 44, box
        for _ in range(3):
            page.click("#hint-button")
        page.click("#route-button")
        assert page.locator("#home-card").is_visible()
        page.click("#found-toggle-button")
        page.click("#cast-toggle-button")
        page.click("#achievements-toggle-button")
        assert page.evaluate("document.documentElement.scrollWidth") <= 360
        assert page.page_errors == []
        browser.close()


def test_an_achievement_toasts_once_and_the_panel_ticks_it(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        for _ in range(3):
            page.click("#hint-button")
        page.click("#route-button")
        page.wait_for_function("document.querySelector('#toast').textContent.includes('First Light')")
        page.click("#achievements-toggle-button")
        assert page.locator('#achievements-list li.earned[data-achievement-id="first_light"]').count() == 1
        assert page.locator("#achievements-list li").count() == 14
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        assert "unlocked" not in page.inner_text("#toast")
        assert page.page_errors == []
        browser.close()


def test_the_desktop_boot_shows_a_late_wood_without_scrolling_the_page(base):
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        load(page, late_save())
        assert page.locator("#pc-stage > #wood-panel").count() == 1
        board = page.locator("#board").bounding_box()
        assert board["y"] + board["height"] <= 900
        for _ in range(3):
            page.click("#hint-button")
        page.click("#route-button")
        assert page.locator("#home-card").is_visible()
        page.locator("button.pc-icon-button", has_text="📖").click()
        assert page.locator("#cast-panel").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight + 1")
        assert errors == []
        browser.close()
