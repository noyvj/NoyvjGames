"""R4-DRMO: the phone view (phone.js, phone.css) on the real page at 320px."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def phone(p, base, width=320):
    browser, page = open_game(p, base, width=width, height=700)
    page.wait_for_selector("#region-map")
    return browser, page


def no_sideways_scroll(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def test_a_tap_on_a_building_opens_a_sheet_that_invests(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        assert page.is_hidden("#region-visual")
        assert page.is_hidden("#region-sheet")
        page.click("#region-map [data-key='housing']")
        assert page.get_attribute("#region-sheet", "data-size") == "peek"
        assert "Invest: Housing (20)" in page.inner_text(".region-sheet-invest")
        page.click(".region-sheet-invest")
        page.wait_for_function("document.querySelector('.region-sheet-count').textContent.startsWith('10 built')")
        assert page.inner_text("#funds-display") == "Funds: 280"
        page.focus(".region-sheet-handle")
        page.keyboard.press("ArrowUp")
        assert page.get_attribute("#region-sheet", "data-size") == "full"
        assert "Total capacity: 10" in page.inner_text(".region-sheet-more")
        page.keyboard.press("Escape")
        assert page.is_hidden("#region-sheet")
        assert page.evaluate("document.activeElement.getAttribute('data-key')") == "housing"
        page.click("#region-map [data-key='sponsorship']")
        assert "Fund (60)" in page.inner_text(".region-sheet-invest")
        assert no_sideways_scroll(page)
        assert page.page_errors == []
        browser.close()


def test_a_wide_window_has_no_phone_view(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=1000, height=800)
        page.wait_for_timeout(800)
        assert page.query_selector("#region-map") is None and page.is_visible("#region-visual")
        page.set_viewport_size({"width": 360, "height": 700})
        page.wait_for_selector("#region-map")
        page.set_viewport_size({"width": 1000, "height": 800})
        page.wait_for_selector("#region-map", state="detached")
        assert page.page_errors == []
        browser.close()


def test_the_investment_groups_fold_show_a_total_and_stay_in_view(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        header = "#capacity .invest-group-header >> nth=0"
        assert "one of each: 65 funds" in page.inner_text(header)
        page.evaluate("document.getElementById('services-invest-button').scrollIntoView({block: 'start'})")
        page.wait_for_timeout(200)
        top, hud = page.evaluate("[document.querySelector('.invest-group-header').getBoundingClientRect().top, "
                                 "document.getElementById('mobile-hud-bar').getBoundingClientRect().bottom]")
        assert abs(top - hud) < 20, (top, hud)
        page.click(header)
        assert page.is_hidden("#housing-invest-button")
        page.reload()
        page.wait_for_selector("#region-map")
        assert page.is_hidden("#housing-invest-button") and page.is_visible("#policy-sponsorship-button")
        page.focus(header)
        page.keyboard.press("Enter")
        assert page.is_visible("#housing-invest-button")
        assert no_sideways_scroll(page)
        assert page.page_errors == []
        browser.close()


def test_a_gauge_turns_by_button_or_swipe_to_a_graph_and_an_explanation(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        card = ".wellbeing-gauge--service"
        turn = card + " .gauge-turn"
        page.click(turn)
        assert "No rounds played yet" in page.inner_text(card)
        for _ in range(3):
            page.click("#advance-round-button")
        page.wait_for_function("document.querySelectorAll('.wellbeing-gauge--service .gauge-bar').length === 3")
        page.click(turn)
        assert "arrivals outrun the capacity" in page.inner_text(card)
        page.click(turn)
        assert page.is_visible("#service-quality-display")
        page.eval_on_selector(card, "e => e.scrollIntoView({block: 'center'})")
        x, y = page.eval_on_selector(card, "e => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + 30]; }")
        cdp = page.context.new_cdp_session(page)
        for kind, points in (("touchStart", [(x + 60, y)]), ("touchMove", [(x - 40, y)]), ("touchEnd", [])):
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": a, "y": b} for a, b in points]})
        page.wait_for_timeout(200)
        assert page.is_visible(card + " .gauge-face--graph")
        assert no_sideways_scroll(page)
        assert page.page_errors == []
        browser.close()


def test_the_text_size_picker_previews_and_is_remembered(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        page.click("#settings-toggle-button")
        size = "parseFloat(getComputedStyle(document.querySelector('.text-picker-preview')).fontSize)"
        normal = page.evaluate(size)
        page.click(".text-picker button:text-is('Large')")
        assert page.evaluate(size) > normal * 1.2
        assert no_sideways_scroll(page)
        page.reload()
        page.wait_for_selector("#region-map")
        page.click("#settings-toggle-button")
        assert page.get_attribute(".text-picker button:text-is('Large')", "aria-pressed") == "true"
        page.click("#text-size-decrease-button")
        assert page.get_attribute(".text-picker button:text-is('Large')", "aria-pressed") == "false"
        assert 1.1 < float(page.evaluate("localStorage.getItem('drift-text-scale')")) < 1.2
        assert page.page_errors == []
        browser.close()
