"""R4-LHPC-1: the lamp, clockwork and trouble spots on the picture work by mouse and keyboard."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_desktop(p, base, width=1280, height=800):
    browser, page = open_game(p, base, width, height)
    page.goto(base + "pc.html#play")
    page.wait_for_function("document.getElementById('engine-status').textContent === ''", timeout=90000)
    page.wait_for_selector("#pc-hot-lamp")
    if page.is_visible("#content-note-ok"):
        page.click("#content-note-ok")
    return browser, page


def test_the_spots_plan_in_the_evening_and_act_at_night(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        assert "plan tonight" in page.get_attribute("#pc-hot-lamp", "aria-label")
        assert page.get_attribute("#pc-hot-trouble", "display") == "none"
        page.focus("#pc-hot-clockwork")
        page.keyboard.press("Enter")
        assert page.evaluate("document.activeElement.id") == "task-wind"
        page.click("#light-lamp-button")
        page.wait_for_function("window.lighthouseApi.view().phase === 'night'")
        page.focus("#pc-hot-lamp")
        page.keyboard.press(" ")
        page.wait_for_selector("#pc-lamp-menu", state="visible")
        page.keyboard.press("Escape")
        page.wait_for_selector("#pc-lamp-menu", state="hidden")
        assert not page.is_visible("#pc-menu-panel")
        page.click("#pc-hot-lamp .pc-hot-ring")
        page.click("#pc-lamp-menu button:has-text('Storm')")
        page.wait_for_function("window.lighthouseApi.view().beam.level === 'storm'")
        assert page.is_hidden("#pc-lamp-menu") and page.page_errors == []
        browser.close()


def test_the_storm_scope_toggles_moves_docks_and_is_remembered(base):
    where = "[document.getElementById('pc-scope').offsetLeft, document.getElementById('pc-scope').offsetTop]"
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        assert page.is_hidden("#pc-scope")
        page.keyboard.press("o")
        page.wait_for_selector("#pc-scope", state="visible")
        start = page.evaluate(where)
        page.focus("#pc-scope")
        page.keyboard.press("Shift+ArrowLeft")
        assert page.evaluate(where) == [start[0] - 50, start[1]]
        page.mouse.move(start[0] - 50 + 95, start[1] + 60)
        page.mouse.down()
        page.mouse.move(400, 400, steps=4)
        page.mouse.up()
        moved = page.evaluate(where)
        assert moved != [start[0] - 50, start[1]]
        page.reload()
        page.wait_for_function("document.getElementById('engine-status').textContent === ''", timeout=90000)
        page.wait_for_selector("#pc-scope", state="visible")
        if page.is_visible("#opening-screen"):
            page.click("#opening-screen button >> nth=0")
        assert page.evaluate(where) == moved
        page.click(".pc-scope-dock")
        assert page.evaluate(where) != moved
        assert "Tonight" in page.inner_text(".pc-scope-weather")
        page.focus("#pc-scope")
        page.keyboard.press("Escape")
        assert page.is_hidden("#pc-scope") and not page.is_visible("#pc-menu-panel") and page.page_errors == []
        browser.close()


def test_c_cycles_the_three_camera_views(base):
    box = "document.getElementById('scene').getAttribute('viewBox')"
    drift = "getComputedStyle(document.getElementById('scene')).animationName"
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        assert page.evaluate(box) == "0 0 900 420" and page.evaluate(drift) == "none"
        page.keyboard.press("c")
        assert "gallery" in page.inner_text("#pc-camera-button") and page.evaluate(box) != "0 0 900 420"
        assert page.get_attribute("#pc-cam-gallery", "display") == "inline" and page.evaluate(drift) == "pc-drift"
        page.keyboard.press("c")
        assert "lantern room" in page.inner_text("#pc-camera-button")
        assert page.get_attribute("#pc-hot-lamp", "display") is None
        assert page.get_attribute("#pc-hot-clockwork", "display") == "none"
        page.emulate_media(reduced_motion="reduce")
        page.evaluate("document.documentElement.setAttribute('data-reduced-motion', 'true')")
        assert page.evaluate(drift) == "none"
        page.click("#pc-camera-button")
        assert "the sea" in page.inner_text("#pc-camera-button") and page.evaluate(box) == "0 0 900 420"
        assert page.get_attribute("#pc-hot-clockwork", "display") is None and page.page_errors == []
        browser.close()


def test_cinema_framing_and_grain_are_chosen_in_settings_and_remembered(base):
    ratio = "(() => { const r = document.getElementById('scene').getBoundingClientRect(); return r.width / r.height; })()"
    grain = "getComputedStyle(document.querySelector('.pc-grain')).display"
    with sync_playwright() as p:
        browser, page = open_desktop(p, base, 1600, 1000)
        page.evaluate("document.getElementById('settings-toggle-button').click()")
        assert page.is_checked("#pc-cinema input[value='off']") and page.evaluate(grain) == "none"
        page.check("#pc-cinema input[value='16:9']")
        assert abs(page.evaluate(ratio) - 16 / 9) < 0.05
        page.check("#pc-cinema input[value='21:9']")
        assert abs(page.evaluate(ratio) - 21 / 9) < 0.08
        page.check("#pc-cinema-grain")
        assert page.evaluate(grain) == "block"
        page.set_viewport_size({"width": 1280, "height": 800})       # a short window keeps the shape too
        assert abs(page.evaluate(ratio) - 21 / 9) < 0.08
        page.uncheck("#effects-checkbox")
        assert page.evaluate(grain) == "none"
        page.reload()
        page.wait_for_selector("#pc-cinema", state="attached", timeout=90000)
        assert page.get_attribute("html", "data-cinema") == "21:9" and page.page_errors == []
        browser.close()
