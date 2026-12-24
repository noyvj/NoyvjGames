"""The standard kit in a real browser: opening screen and tutorial, keyboard play, settings, About, start over, 320px, light theme."""

import pytest

from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

WIDTH = "document.documentElement.scrollWidth"


def test_a_case_can_be_checked_with_the_keyboard_alone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_selector("#mistake-button:not([disabled])")
        page.keyboard.press("w")
        assert page.eval_on_selector("#working-details", "e => e.open")
        page.keyboard.press("h")
        page.wait_for_selector(".noyvj-hints-item")
        page.keyboard.press("m")
        page.wait_for_selector("#kind-list button")
        page.keyboard.press("1")
        page.wait_for_selector("#result-card", state="visible")
        assert page.evaluate("document.activeElement.id") == "result-next-button"
        page.keyboard.press("n")
        page.wait_for_function("document.querySelector('#case-title').textContent === 'The Kettle Question'")
        page.keyboard.press("f")
        page.wait_for_selector("#result-card", state="visible")
        page.keyboard.press("?")
        page.wait_for_selector("text=says Mistake")
        assert page.page_errors == []
        browser.close()


def test_panels_settings_about_and_start_over(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_selector("#mistake-button:not([disabled])")
        page.click("#mistake-button")
        page.click("[data-testid='aim-kind-few']")
        page.click("#guide-toggle-button")
        page.click("#guide-few summary")
        assert page.is_visible("#guide-few svg.tiny")
        page.click("#info-page-toggle-button")
        assert page.locator("#info-page-sources li").count() >= 4
        page.click("#changelog-toggle-button")
        assert page.locator(".changelog-entry").count() >= 2
        page.click("#settings-toggle-button")
        page.click("#theme-setting-button")
        page.click("#text-size-increase-button")
        page.click("#hints-checkbox")
        assert page.is_hidden("#hints .noyvj-hints")
        page.click("#reset-button")
        page.click("text=Clear it all")
        page.wait_for_function("document.querySelector('#stat-checked').textContent === '0/36'")
        assert page.page_errors == []
        browser.close()


def test_a_320px_phone_has_no_sideways_scroll_in_either_theme(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=700)
        page.wait_for_selector("#mistake-button:not([disabled])")
        for theme in ("dark", "light"):
            page.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
            page.click("#mistake-button") if page.is_enabled("#mistake-button") else None
            for button in ("cases", "guide", "settings", "info-page"):
                page.click("#%s-toggle-button" % button)
                assert page.evaluate(WIDTH) <= 320, (theme, button)
                page.click("#%s-toggle-button" % button)
            assert page.evaluate(WIDTH) <= 320, theme
        assert page.page_errors == []
        browser.close()


def test_the_opening_screen_offers_the_tutorial_and_new_game(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.goto("about:blank")
        page.goto(base + "index.html")
        new_game = page.get_by_role("button", name="New Game")
        new_game.wait_for(timeout=90000)
        new_game.click()
        page.get_by_role("button", name="Show me how it works").click()
        page.wait_for_selector("text=Welcome to the lab")
        assert page.page_errors == []
        browser.close()


def test_an_achievement_message_appears_once_and_the_panel_counts_it(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_selector("#mistake-button:not([disabled])")
        page.click("#mistake-button")
        page.click("[data-testid='aim-kind-few']")
        page.wait_for_selector("text=Achievement unlocked: First Check.")
        page.click("#achievements-toggle-button")
        assert page.inner_text("[data-testid='aim-achievements-count']").startswith("1 of 14")
        assert page.page_errors == []
        browser.close()


def test_the_desktop_layout_plays_a_case(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1366, "height": 800}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        page.wait_for_selector("#pc-side #verdict-box")
        page.click("#mistake-button")
        page.click("[data-testid='aim-kind-few']")
        page.wait_for_selector("#pc-side #result-card", state="visible")
        page.get_by_role("button", name="Lab Wall", exact=True).click()
        page.wait_for_selector("[data-testid='aim-case-kettle']", state="visible")
        page.keyboard.press("Escape")
        page.wait_for_selector("[data-testid='aim-case-kettle']", state="hidden")
        assert page.evaluate("document.documentElement.scrollWidth") <= 1366
        assert errors == []
        browser.close()


def test_a_save_taken_by_the_widget_loads_back(base):
    """The save widget calls get_state()/load_state() on window.pyodide: take a save, start over, load it, reload."""
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_selector("#mistake-button:not([disabled])")
        page.click("#mistake-button")
        page.click("[data-testid='aim-kind-few']")
        page.wait_for_selector("#result-card", state="visible")
        saved = page.evaluate("window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries})")
        assert saved["best"] == {"square-sandwich": 3}
        page.click("#settings-toggle-button")
        page.click("#reset-button")
        page.click("text=Clear it all")
        page.wait_for_function("document.querySelector('#stat-checked').textContent === '0/36'")
        page.evaluate("s => window.pyodide.globals.get('load_state')(window.pyodide.toPy(s))", saved)
        page.wait_for_function("document.querySelector('#stat-checked').textContent === '1/36'")
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        assert page.inner_text("#stat-checked") == "1/36"
        assert page.page_errors == []
        browser.close()
