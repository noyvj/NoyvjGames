"""Browser tests: the real page builds a circuit with the keyboard and the mouse, saves it and finds it again after a reload."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

WIRES = (("0a", "1a"), ("1b", "2a"), ("2b", "0b"))


def add(page, *kinds):
    for kind in kinds:
        page.click('[data-testid="circuit-playground-add-%s"]' % kind)


def test_solve_a_job_with_the_keyboard_then_reload(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#jobs-toggle-button")
        page.click('[data-testid="circuit-playground-job-s2"]')
        add(page, "battery", "switch", "lamp")
        for a, b in WIRES:
            page.focus('[data-t="%s"]' % a)
            page.keyboard.press("Enter")
            page.focus('[data-t="%s"]' % b)
            page.keyboard.press("Enter")
        page.focus('.cp-part[data-slot="1"]')
        page.keyboard.press("Enter")
        assert "closed (on)" in page.inner_text("#card-body")
        assert "Lamp 1: bright, 9.00 V across, 30 mA" in page.text_content("#readings-list")
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        assert "Lamp 1: bright" in page.text_content("#readings-list")
        assert page.inner_text("#stat-built") == "1" and page.inner_text("#stat-jobs") == "1/30"
        assert page.is_visible("#job-done") and "On and off" in page.text_content("#job-heading")
        assert page.page_errors == []
        browser.close()


def test_drag_to_wire_move_and_fit_a_phone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        add(page, "battery", "lamp")
        page.drag_and_drop('[data-t="0a"]', '[data-t="1a"]')
        assert "1 wire." in page.inner_text("#board-count")
        page.dispatch_event('[data-w="0a-1a"]', "click")
        assert "0 wires." in page.inner_text("#board-count")
        page.click('.cp-part[data-slot="1"]')
        page.click('[data-testid="circuit-playground-move"]')
        page.click('.cp-slot[data-slot="4"]')
        assert page.query_selector('.cp-part[data-slot="4"]')
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()


def test_a_job_finished_with_the_hint_ladder_and_the_wall_fills(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 760)
        page.click("#jobs-toggle-button")
        page.click('[data-testid="circuit-playground-job-s4"]')
        assert "Tame the LED" in page.text_content("#job-heading")
        for _ in range(3):
            page.click('[data-testid="circuit-playground-hint"]')
        assert page.query_selector("#hint-ghost svg") and page.inner_text("#hint-lines")
        page.click('[data-testid="circuit-playground-place-answer"]')
        page.click('[role="dialog"] button:has-text("Place it"), [role="alertdialog"] button:has-text("Place it")')
        page.wait_for_selector("#job-done", state="visible")
        assert page.inner_text("#stat-jobs") == "1/30"
        page.click("#wall-toggle-button")
        assert "LED with a resistor" in page.inner_text("#wall-discoveries")
        assert page.evaluate("document.documentElement.scrollWidth") <= 360
        assert page.page_errors == []
        browser.close()


def test_a_push_button_is_held_with_a_finger_or_toggled_from_the_keyboard(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        add(page, "battery", "button", "lamp")
        for a, b in WIRES:
            page.click('[data-t="%s"]' % a)
            page.click('[data-t="%s"]' % b)
        box = page.locator('.cp-part[data-slot="1"] .cp-hitbox').bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] * 0.75)
        page.mouse.down()
        page.wait_for_function("document.querySelector('#readings-list').textContent.includes('Lamp 1: bright')")
        page.mouse.up()
        page.wait_for_function("document.querySelector('#readings-list').textContent.includes('Lamp 1: dark')")
        page.focus('.cp-part[data-slot="1"]')
        page.keyboard.press("Enter")
        assert "Lamp 1: bright" in page.text_content("#readings-list")
        page.keyboard.press("Enter")
        assert "Lamp 1: dark" in page.text_content("#readings-list")
        assert page.page_errors == []
        browser.close()


def test_the_standard_kit_opens_and_closes(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        for name in ("jobs", "wall", "changelog", "settings", "info-page"):
            page.click("#%s-toggle-button" % name)
            assert page.is_visible("#%s-panel" % name)
            assert page.evaluate("document.documentElement.scrollWidth") <= 320, name
            page.click("#%s-toggle-button" % name)
        assert "read 2026-12-24" in page.text_content("#info-page-sources")
        page.click("#settings-toggle-button")
        page.click("#theme-setting-button")
        page.click("#volts-checkbox")
        page.click("#settings-heading")                 # shortcuts rest while a checkbox has the focus
        page.keyboard.press("Escape")
        assert not page.is_visible("#settings-panel")
        page.click("#tutorial-restart-button")
        assert page.is_visible("text=Welcome to Lowfield Station")
        assert page.page_errors == []
        browser.close()


def test_the_opening_screen_comes_first_and_new_game_offers_the_bench(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(service_workers="block")
        context.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "index.html")
        page.click('button:has-text("New Game")')
        assert errors == []
        browser.close()


def test_an_achievement_unlocks_with_a_toast_and_shows_in_the_panel(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        add(page, "battery", "lamp")
        for a, b in (("0a", "1a"), ("1b", "0b")):
            page.click('[data-t="%s"]' % a)
            page.click('[data-t="%s"]' % b)
        assert "Achievement unlocked: First Glow." in page.text_content("#toast")
        page.click("#achievements-toggle-button")
        assert page.inner_text("#achievements-toggle-button") == "Achievements (1/14)"
        assert "Earned" in page.inner_text('[data-achievement-id="first_glow"]')
        assert page.page_errors == []
        browser.close()


def test_the_desktop_layout_builds_a_circuit_without_the_page_scrolling(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1366, "height": 768}, service_workers="block")
        context.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "pc.html#play")
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        add(page, "battery", "lamp")
        for a, b in (("0a", "1a"), ("1b", "0b")):
            page.click('[data-t="%s"]' % a)
            page.click('[data-t="%s"]' % b)
        assert "Lamp 1: bright" in page.text_content("#readings-list")
        page.click('#pc-topbar button:has-text("📋")')         # the Jobs icon opens the list as a window
        page.click('[data-testid="circuit-playground-job-s1"]')
        assert not page.is_visible("#jobs-panel") and page.is_visible("#job-done")
        assert page.evaluate("document.documentElement.scrollHeight") <= 770
        assert errors == []
        browser.close()
