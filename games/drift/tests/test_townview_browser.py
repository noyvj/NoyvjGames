"""I-7: the Town view in a real browser (Desktop page): opening, keyboard pan and zoom, dots and reduced motion."""

import pytest
from browser_helpers import open_game  # noqa: F401  (the `base` fixture comes from conftest)

sync_api = pytest.importorskip("playwright.sync_api")


def _open(p, base, width=1280, height=800, reduced=False):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block",
                              reduced_motion="reduce" if reduced else "no-preference")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "pc.html#play")
    page.wait_for_function("!!window.pyodide && !!window.pyodide.globals.get('townview_data')", timeout=90000)
    page.evaluate("document.querySelectorAll('.tutorial-overlay, .tutorial-popover').forEach((n) => n.remove())")
    page.wait_for_function("!document.querySelector('#townview-toggle-button').hidden")
    return browser, page


def _play(page, rounds):
    for _ in range(rounds):
        page.evaluate("document.querySelector('#housing-invest-button').click();"
                      "document.querySelector('#advance-round-button').click()")


def _box(page):
    return [float(v) for v in page.get_attribute("#townview-body svg", "viewBox").split()]


def test_open_pan_zoom_and_building_steps_by_keyboard(base):
    with sync_api.sync_playwright() as p:
        browser, page = _open(p, base)
        _play(page, 4)
        page.keyboard.press("t")
        assert page.is_visible("#townview-panel") and page.locator(".townview-home").count() >= 1
        assert "home" in page.inner_text("#townview-summary")
        page.focus(".townview-stage")
        assert _box(page)[2] == 1200
        page.keyboard.press("+")
        zoomed = _box(page)
        assert zoomed[2] < 1200
        page.keyboard.press("ArrowRight")
        assert _box(page)[0] > zoomed[0]
        page.keyboard.press("0")
        assert _box(page) == [0, 0, 1200, 720]
        page.keyboard.press("]")
        assert "Reception hall" in page.inner_text("#townview-building")
        page.keyboard.press("]")
        assert "Home 1 of" in page.inner_text("#townview-building")
        page.keyboard.press("Escape")
        page.wait_for_function("document.querySelector('#townview-panel').hidden")
        assert page.page_errors == []
        browser.close()


def test_dots_travel_and_stand_still_under_reduced_motion(base):
    with sync_api.sync_playwright() as p:
        for reduced in (False, True):
            browser, page = _open(p, base, reduced=reduced)
            _play(page, 2)
            page.evaluate("document.querySelector('#townview-toggle-button').click()")
            page.wait_for_selector(".townview-dots circle", state="attached")
            moving = page.get_attribute(".townview-stage", "data-moving") == "true"
            assert moving is (not reduced)
            assert page.is_disabled("#townview-replay") is reduced
            if not reduced:
                page.wait_for_function("!document.querySelector('.townview-stage').hasAttribute('data-moving')", timeout=15000)
            assert page.evaluate("[...document.querySelectorAll('.townview-dots circle')].every((c) => +c.getAttribute('cx') > 100)")
            assert page.page_errors == []
            browser.close()


def test_the_classic_page_never_shows_it(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        assert page.is_hidden("#townview-toggle-button")
        assert page.evaluate("typeof window.DriftTownView") == "undefined"
        assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
        assert page.page_errors == []
        browser.close()
