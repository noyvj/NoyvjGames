"""R4-DRMO: the phone view (phone.js, phone.css) on the real page at 320px."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def phone(p, base, width=320):
    browser, page = open_game(p, base, width=width, height=700)
    page.wait_for_selector("#region-map")
    return browser, page


def swipe(page, selector, dx, dy=0):
    """One finger from near the left edge of `selector`, moving by (dx, dy)."""
    page.eval_on_selector(selector, "e => e.scrollIntoView({block: 'center'})")
    x, y = page.eval_on_selector(selector, "e => { const r = e.getBoundingClientRect(); return [r.x + 20, r.y + 20]; }")
    cdp = page.context.new_cdp_session(page)
    frames = (("touchStart", [(x, y)]), ("touchMove", [(x + dx / 2, y + dy / 2)]), ("touchMove", [(x + dx, y + dy)]),
              ("touchEnd", []))
    for kind, points in frames:
        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": a, "y": b} for a, b in points]})
    page.wait_for_timeout(250)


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
                                 "document.getElementById('arrivals-bar').getBoundingClientRect().bottom]")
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
        swipe(page, card + " .gauge-face:not([hidden])", -120)
        page.wait_for_timeout(100)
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


def test_a_swipe_right_on_a_card_asks_before_it_buys(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        card = "#capacity .invest-row >> nth=0"
        page.wait_for_selector("#capacity .invest-card")
        css = "#capacity .invest-card[aria-labelledby='housing-name']"
        swipe(page, css, 30, 120)  # a scroll that drifts sideways
        swipe(page, css, -130)
        assert not page.is_visible("#confirm-dialog-overlay")
        swipe(page, css, 140)
        assert "Buy 🏠 Housing for 20 funds?" in page.inner_text("#confirm-dialog-message")
        assert page.inner_text("#funds-display") == "Funds: 300", "the swipe alone spends nothing"
        page.click("#confirm-dialog-confirm")
        page.wait_for_function("document.getElementById('funds-display').textContent === 'Funds: 280'")
        page.click(card + " >> button")
        page.wait_for_function("document.getElementById('funds-display').textContent === 'Funds: 260'")
        assert no_sideways_scroll(page)
        assert page.page_errors == []
        browser.close()


def test_the_arrivals_bar_stays_at_the_top_and_shows_the_trend(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        assert page.inner_text("#arrivals-bar") == "Next round: 5 arriving \u25b6 steady"
        for _ in range(8):
            page.click("#advance-round-button")
        page.wait_for_function("document.getElementById('arrivals-bar').textContent.includes('rising')")
        page.evaluate("window.scrollTo(0, 1500)")
        page.wait_for_timeout(200)
        top, hud = page.evaluate("[document.getElementById('arrivals-bar').getBoundingClientRect().top, "
                                 "document.getElementById('mobile-hud-bar').getBoundingClientRect().bottom]")
        assert abs(top - hud) < 2
        assert no_sideways_scroll(page)
        assert page.page_errors == []
        browser.close()


def test_dusk_mode_shows_one_word_and_no_numbers(base):
    import re
    with sync_playwright() as p:
        browser, page = phone(p, base)
        page.click("#dusk-open")
        text = page.inner_text("#dusk-view")
        assert "Managing" in text and not re.search(r"\d", text), text
        assert page.evaluate("document.getElementById('dusk-view').contains(document.elementFromPoint(30, 10))")
        page.click("#dusk-view button:text-is('Next round')")
        assert page.inner_text("#round-display") == "Round 2"
        assert not re.search(r"\d", page.inner_text("#dusk-view"))
        page.keyboard.press("Escape")
        assert page.query_selector("#dusk-view") is None
        assert page.evaluate("document.activeElement.id") == "dusk-open"
        assert page.page_errors == []
        browser.close()
