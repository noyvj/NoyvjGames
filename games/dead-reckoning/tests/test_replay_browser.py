"""FY-D4: the run recorder and the read-only Replay panel in a real browser (Classic page, 360px phone, Desktop boot)."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

READY_VIEW = "document.querySelector('#chart-holder svg') !== null && !document.querySelector('#add-leg-button').disabled"


def _sail_two_legs(page):
    page.wait_for_function(READY_VIEW)
    page.click("#add-leg-button")
    page.click("#add-leg-button")
    page.click("#sail-button")
    page.wait_for_selector("#result-panel", state="visible")


def test_a_sailed_run_is_recorded_coded_and_watched_read_only(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        _sail_two_legs(page)
        page.click("#replay-toggle-button")
        assert page.is_visible("#replay-panel")
        assert page.is_enabled("#replay-this-button") and page.is_enabled("#replay-make-button")
        assert page.evaluate("JSON.parse(localStorage.getItem('dead-reckoning:last-run')).inputs.length") == 3
        saved_before = page.evaluate("localStorage.getItem('dead-reckoning:state')")
        page.click("#replay-make-button")
        code = page.input_value("#replay-code")
        assert code.startswith("REPLAY-DEADRECKONIN-")
        page.click("#replay-load-button")
        page.wait_for_selector("#replay-stage", state="visible")
        page.wait_for_function("document.querySelector('#replay-scrub').max === '3'")
        page.click("#replay-play-button")                 # pause if it started by itself, then walk to the end by hand
        for _ in range(4):
            if page.is_enabled("#replay-next-button"):
                page.click("#replay-next-button")
        assert "stars" in page.inner_text("#replay-reveal")
        assert page.locator("#replay-chart svg").count() == 1
        assert page.inner_text("#replay-plan").count("Steer") == 2
        # read-only: the save and the plan on the page are untouched, and nothing was sent to the engine from the panel
        assert page.evaluate("localStorage.getItem('dead-reckoning:state')") == saved_before
        assert page.locator("#legs-list > li.leg").count() == 2
        assert page.page_errors == []
        browser.close()


def test_the_last_sailed_run_survives_a_reload_and_a_bad_stored_slot_is_ignored(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        _sail_two_legs(page)
        page.reload()
        page.wait_for_function(READY_VIEW)
        page.click("#replay-toggle-button")
        assert page.is_enabled("#replay-last-button")
        browser.close()
        browser, page = open_game(p, base)                      # a fresh profile: nothing sailed yet, then a junk slot
        page.evaluate("localStorage.setItem('dead-reckoning:last-run', '{\"v\":1,\"junk\":true}')")
        page.reload()
        page.wait_for_function(READY_VIEW)
        page.click("#replay-toggle-button")
        assert page.is_disabled("#replay-last-button")
        assert page.page_errors == []
        browser.close()


def test_a_bad_or_foreign_code_is_refused_with_a_sentence(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function(READY_VIEW)
        page.click("#replay-toggle-button")
        page.fill("#replay-code", "not a code")
        page.click("#replay-load-button")
        assert page.inner_text("#replay-status").strip() != ""
        assert page.is_hidden("#replay-stage")
        assert page.page_errors == []
        browser.close()


def test_a_resumed_two_ship_or_par_run_explains_why_it_cannot_be_coded(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function(READY_VIEW)
        page.click("#add-leg-button")
        page.click("#sail-button")
        page.wait_for_selector("#result-panel", state="visible")
        page.click("#par-button")
        page.click("#use-par-button")
        page.click("#replay-toggle-button")
        assert "par plan" in page.inner_text("#replay-status")
        assert page.is_disabled("#replay-make-button") and page.is_disabled("#replay-this-button")
        assert page.page_errors == []
        browser.close()


def test_the_panel_fits_a_360_phone_and_has_labelled_44px_controls(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        _sail_two_legs(page)
        page.click("#replay-toggle-button")
        page.click("#replay-make-button")
        page.click("#replay-load-button")
        page.wait_for_selector("#replay-stage", state="visible")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        for selector in ("#replay-this-button", "#replay-load-button", "#replay-play-button", "#replay-next-button", "#replay-scrub"):
            box = page.locator(selector).bounding_box()
            assert box["height"] >= 44, selector
        assert page.get_attribute("#replay-code", "aria-label") == "Replay code"
        assert page.get_attribute("#replay-scrub", "aria-label") == "Replay step"
        assert page.page_errors == []
        browser.close()


def test_the_desktop_boot_opens_the_replay_window(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, service_workers="block")
        page = ctx.new_page()
        page.page_errors = []
        page.on("pageerror", lambda error: page.page_errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function(READY_VIEW, timeout=90000)
        assert page.evaluate("document.getElementById('replay-panel') !== null")
        page.evaluate("document.getElementById('replay-toggle-button').click()")
        page.wait_for_selector("#replay-panel", state="visible")
        assert page.page_errors == []
        browser.close()
