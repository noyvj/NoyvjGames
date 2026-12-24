"""Browser checks for the phone layout (320px wide, touch)."""
from playwright.sync_api import sync_playwright

from browser_helpers import READY, open_game


def open_phone(p, base):
    browser, page = open_game(p, base, 320, 640)
    return browser, page


def click(page, element_id):
    page.evaluate("id => document.getElementById(id).click()", element_id)


def no_sideways_scroll(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def test_top_strip_shows_round_funds_and_gap_and_turns_bold_when_short(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        strip = page.locator("#m-strip")
        assert strip.is_visible() and "Round 1" in strip.inner_text() and "Short 100" in strip.inner_text()
        assert "m-strip--short" in strip.get_attribute("class")
        assert page.locator("#mobile-hud-bar").count() == 0
        for _ in range(5):
            click(page, "coal-build-button")
        assert "Next round short 10" in strip.inner_text() or "Spare" in strip.inner_text()
        assert "m-strip--short" not in strip.get_attribute("class")
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


def test_emissions_line_fills_as_emissions_grow(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        line = page.locator("#m-emissions")
        assert line.get_attribute("aria-valuenow") == "0"
        for element_id in ["coal-build-button", "coal-build-button", "advance-round-button"]:
            click(page, element_id)
        assert int(line.get_attribute("aria-valuenow")) > 0
        assert page.locator(".m-emissions-fill").bounding_box()["width"] > 0
        assert line.bounding_box()["y"] == 0 and page.page_errors == []
        browser.close()


def test_warning_chip_opens_a_sheet_of_fixes(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.click("#m-strip-gap")
        sheet = page.locator("#m-sheet")
        assert sheet.is_visible() and "needs 100 more supply" in sheet.inner_text()
        sheet.locator("[data-fix='coal-build-button']").click()
        assert page.locator("#coal-count").inner_text() == "1"
        assert "needs 80 more supply" in sheet.inner_text()
        page.keyboard.press("Escape")
        assert not sheet.is_visible()
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


SWIPE = """([type, dx, dy]) => { const card = document.getElementById(type + '-row'); card.scrollIntoView({block: 'center'});
  const box = card.getBoundingClientRect(); const x = box.left + 40, y = box.top + 12;
  const fire = (name, px, py) => card.dispatchEvent(new PointerEvent(name, {bubbles: true, pointerId: 7, isPrimary: true,
    pointerType: 'touch', clientX: px, clientY: py}));
  fire('pointerdown', x, y); for (let i = 1; i <= 5; i++) fire('pointermove', x + dx * i / 5, y + dy * i / 5);
  fire('pointerup', x + dx, y + dy); }"""


def test_cards_show_the_price_change_and_swipe_builds_only_when_turned_on(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        assert "after this build 76 (▼4)" in page.locator("#m-price-solar").inner_text()
        page.evaluate(SWIPE, ["coal", 140, 0])
        assert page.locator("#coal-count").inner_text() == "0"
        page.click("#m-swipe-toggle")
        page.evaluate(SWIPE, ["coal", 140, 0])
        assert page.locator("#coal-count").inner_text() == "1"
        page.evaluate(SWIPE, ["coal", -140, 0])  # leftwards never builds
        page.evaluate(SWIPE, ["coal", 60, 0])  # too short
        page.evaluate(SWIPE, ["coal", 100, 140])  # a scroll
        assert page.locator("#coal-count").inner_text() == "1"
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


def test_card_density_setting_changes_the_cards_and_is_remembered(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        height = lambda: page.locator("#coal-row").bounding_box()["height"]
        normal = height()
        click(page, "settings-toggle-button")
        page.select_option("#pref-card-density", "compact")
        compact = height()
        page.select_option("#pref-card-density", "roomy")
        assert compact < normal < height()
        assert page.locator("#coal-build-button").bounding_box()["height"] >= 44
        assert page.evaluate("localStorage.getItem('grid-card-density')") == "roomy"
        click(page, "settings-reset-button")
        assert page.locator("#pref-card-density").input_value() == "normal"
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


def test_installed_app_home_card_shows_the_last_grid_before_the_game(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        assert page.locator("#m-home").count() == 0
        for element_id in ["coal-build-button", "advance-round-button"]:
            click(page, element_id)
        page.goto(base + "index.html?homecard=1#play")
        card = page.locator("#m-home")
        card.wait_for()
        text = card.inner_text()
        assert "Round 2" in text and "Next best build" in text and "Emissions 60" in text
        page.click("#m-home-open")
        assert card.count() == 0
        page.wait_for_function(READY, timeout=90000)
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


def test_weather_log_is_a_row_of_cards_one_per_round(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        for _ in range(3):
            click(page, "advance-round-button")
        click(page, "weather-log-toggle-button")
        cards = page.locator(".m-weather-card")
        assert cards.count() == 3 and "Round 3" in cards.first.inner_text()
        page.click("#m-weather-older")
        page.wait_for_function("document.querySelector('.m-weather-track').scrollLeft > 0")
        click(page, "weather-log-toggle-button")
        assert page.locator("#m-weather").is_hidden()
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


HOLD = """id => { const e = document.getElementById(id); const b = e.getBoundingClientRect();
  e.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, isPrimary: true, pointerType: 'touch',
    clientX: b.left + 5, clientY: b.top + 5})); }"""


def test_long_press_on_a_gauge_explains_it_with_recent_values(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        for element_id in ["coal-build-button"] + ["advance-round-button"] * 6:
            click(page, element_id)
        page.wait_for_timeout(300)
        page.evaluate(HOLD, "emissions-display")
        sheet = page.locator("#m-sheet")
        sheet.wait_for(state="visible", timeout=3000)
        assert "coal and gas" in sheet.inner_text() and sheet.locator(".m-gauge-values li").count() == 5
        page.keyboard.press("Escape")
        page.click("#m-gauge-help")
        sheet.locator("[data-gauge='funds']").click()
        assert "Money for building" in sheet.inner_text()
        page.click("#m-sheet-close")
        page.evaluate("document.getElementById('funds-display').focus()")
        page.keyboard.press("Enter")
        assert sheet.is_visible()
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


def test_dragging_along_the_chart_reads_each_round(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        for element_id in ["coal-build-button"] + ["advance-round-button"] * 4:
            click(page, element_id)
        page.locator("#supplychart-graphic").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        drag = """share => { const g = document.getElementById('supplychart-graphic'); const b = g.getBoundingClientRect();
          for (const name of ['pointerdown', 'pointermove']) g.dispatchEvent(new PointerEvent(name, {bubbles: true,
            pointerId: 3, isPrimary: true, pointerType: 'touch', clientX: b.left + b.width * share, clientY: b.top + 60})); }"""
        page.evaluate(drag, 0.0)
        bubble = page.locator("#m-chart-bubble")
        assert bubble.is_visible() and "Round 1:" in bubble.inner_text()
        page.evaluate(drag, 1.0)
        assert "forecast" in bubble.inner_text()
        page.focus("#supplychart-graphic")
        page.keyboard.press("ArrowLeft")
        assert "Round 5 (forecast)" in bubble.inner_text()
        assert page.locator("#m-chart-bubble").bounding_box()["width"] <= 320
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()
