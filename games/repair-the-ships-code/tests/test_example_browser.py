"""Example browser test: copy this file for a new browser test of the page.

It opens the real page (the shared helper starts a server and waits for the Python engine), repairs the first system by typing, runs the tests and checks
that the ship shows it online and the page threw no script errors."""
import os

import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

FIXED = "def fuel_left(full, used):\n    return full - used"
SHOT = os.environ.get("SHIP_CODE_SHOT")


def test_the_first_system_can_be_repaired_by_typing(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.text_content("#level-title") == "Fuel gauge"
        page.click("#run-button")
        assert "Fail" in page.inner_text("#test-list")
        page.fill("#code", FIXED)
        page.click("#run-button")
        page.wait_for_selector("#level-online", state="visible")
        assert page.inner_text("#stat-fixed").startswith("1/")
        assert page.get_attribute('#ship-map [data-id="n1"]', "class").count("fixed") == 1
        assert page.page_errors == []
        browser.close()


def test_the_first_system_can_be_repaired_by_tapping_on_a_narrow_screen(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=700)
        assert page.is_visible("#tap-editor") and not page.is_visible("#type-editor")
        page.click('#tap-lines button.word:text-is("+")')
        page.click('#tap-options button:text-is("-")')
        page.click("#run-button")
        page.wait_for_selector("#level-online", state="visible")
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()


def test_the_hint_ladder_apply_and_bestiary(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        for _ in range(3):
            page.click("#hint-button")
        assert "return full - used" in page.text_content("#hint-answer")
        page.click("#apply-button")
        page.click("#run-button")
        page.wait_for_selector("#level-online", state="visible")
        page.click("#bestiary-toggle-button")
        assert "Wrong operator" in page.text_content("#bestiary-list")
        page.click("#next-button")
        assert page.text_content("#level-title") == "Air planner"
        assert page.page_errors == []
        browser.close()


def test_every_system_can_be_repaired_in_the_page(base):
    """All 36 in the real Python inside the browser: paste each reference repair and press Run."""
    import levels
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        for lv in levels.ALL:
            page.click('#ship-map [data-id="%s"]' % lv["id"])
            page.fill("#code", lv["fix"])
            page.click("#run-button")
            assert "online" in page.text_content("#run-message"), (lv["id"], page.text_content("#run-message"))
        assert page.is_visible("#ship-done") and page.text_content("#ship-percent") == "100% online"
        page.reload()
        page.wait_for_function("window.pyodide && document.querySelector('#engine-status').textContent === ''", timeout=90000)
        page.wait_for_function("document.querySelector('#ship-percent').textContent === '100% online'", timeout=10000)
        assert page.page_errors == []
        browser.close()


def test_the_panels_the_tutorial_and_the_keyboard_work(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        for name in ("achievements", "changelog", "settings", "info-page", "bestiary"):
            page.click("#%s-toggle-button" % name)
            assert page.is_visible("#%s-panel" % name)
            page.click("#%s-toggle-button" % name)
        assert page.text_content("#info-page-framing") and "Ariane" in page.text_content("#info-page-sources")
        page.click("#tutorial-restart-button")
        assert page.is_visible("text=The Wren needs you")
        page.keyboard.press("Escape")
        page.click("#code")
        page.keyboard.press("Control+Enter")
        assert "tests pass" in page.text_content("#run-message")
        page.focus('#ship-map [data-id="n1"]')
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")
        assert page.text_content("#level-title") == "Airlock sensor"
        assert page.page_errors == []
        browser.close()


def test_the_desktop_boot_repairs_a_system(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function("window.pyodide && document.querySelector('#engine-status').textContent === ''", timeout=90000)
        page.fill("#code", FIXED)
        page.click("#run-button")
        page.wait_for_selector("#level-online", state="visible")
        assert page.evaluate("document.documentElement.scrollHeight") <= 800
        page.click(".pc-icon-button >> text=🐞")
        assert page.is_visible("#bestiary-panel")
        assert errors == []
        page.screenshot(path=SHOT) if SHOT else None
        browser.close()


def test_new_game_on_the_opening_screen_starts_the_tutorial(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 760}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "index.html")
        page.wait_for_function("window.pyodide && document.querySelector('#engine-status').textContent === ''", timeout=90000)
        page.click("text=New Game")
        page.click("text=Show me how it works")
        page.wait_for_selector("text=The Wren needs you", timeout=10000)
        assert errors == []
        browser.close()


def test_typing_in_the_editor_is_never_taken_by_a_shortcut(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.fill("#code", "")
        page.click("#code")
        page.keyboard.type("def fuel_left(full, used):")
        page.keyboard.press("Enter")
        page.keyboard.type("return full - used  # ? , . < > [ ]")
        assert page.input_value("#code") == "def fuel_left(full, used):\n    return full - used  # ? , . < > [ ]"
        page.keyboard.press("Control+Enter")
        page.wait_for_selector("#level-online", state="visible")
        assert page.page_errors == []
        browser.close()


def test_line_rewrites_fit_320_pixels_and_work_from_the_keyboard(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=700)
        for lid in ("s5", "w6", "c3"):
            page.click('#ship-map [data-id="%s"]' % lid)
            page.focus("#tap-lines .line-button")
            page.keyboard.press("Enter")
            assert page.is_visible("#tap-options")
            assert page.evaluate("document.documentElement.scrollWidth") <= 320, lid
            page.keyboard.press("Escape")
            assert not page.is_visible("#tap-options")
            assert page.evaluate("document.activeElement.classList.contains('line-button')")
        assert page.page_errors == []
        browser.close()
