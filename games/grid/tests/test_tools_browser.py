"""Browser checks for the pieces the page's scripts draw: the supply chart and the Desktop tools."""
from playwright.sync_api import sync_playwright

from browser_helpers import READY, open_game

PLAY = """() => { for (let i = 0; i < 3; i++) for (const id of ['coal-build-button', 'solar-build-button', 'advance-round-button'])
  document.getElementById(id).click(); }"""


def open_desktop(p, base, width=1280, height=800):
    browser, page = open_game(p, base, width, height)
    page.goto(base + "pc.html#play")
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def test_supply_chart_draws_history_forecast_and_what_if(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        page.evaluate(PLAY)
        page.wait_for_function("document.querySelectorAll('#supplychart-graphic polyline.sc-line--forecast').length === 2")
        assert page.locator("#supplychart-graphic circle").count() == 5
        page.evaluate("() => { const s = document.getElementById('supplychart-variance'); s.value = 40;"
                      " s.dispatchEvent(new Event('input')); }")
        assert page.locator("#supplychart-graphic polygon.sc-band").count() == 1
        assert "between" in page.locator("#supplychart-whatif-verdict").inner_text()
        assert "finish a run" in page.locator("#supplychart-lastrun").inner_text()
        assert page.page_errors == []
        browser.close()


def test_the_last_run_ghost_appears_after_a_run_is_finished(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        page.evaluate("""() => { for (let i = 0; i < 8; i++) for (const id of ['solar-build-button', 'advance-round-button'])
          document.getElementById(id).click(); document.getElementById('career-toggle-button').click();
          document.getElementById('career-finish-button').click();
          const ok = document.getElementById('confirm-dialog-confirm'); if (ok) ok.click(); }""")
        page.wait_for_timeout(500)
        assert "your last run" in page.locator("#supplychart-lastrun").inner_text()
        assert page.locator(".lastrun-column").count() == 6
        assert page.page_errors == []
        browser.close()


def test_hover_card_shows_the_price_after_the_next_build(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        page.hover("#solar-row .plant-row-top")
        card = page.locator("#pc-plant-card")
        assert card.is_visible() and "Price after next build" in card.inner_text() and "learning curve" in card.inner_text()
        page.keyboard.press("Escape")
        assert not card.is_visible()
        assert page.locator("#pc-menu-panel").is_hidden()
        assert page.page_errors == []
        browser.close()


def test_right_click_menu_pins_retires_and_shows_the_weather_log(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        page.evaluate("document.getElementById('solar-build-button').click()")
        page.evaluate("document.getElementById('solar-build-button').click()")
        page.click("#solar-row .plant-name", button="right")
        menu = page.locator("#pc-plant-menu")
        assert menu.is_visible() and menu.locator("button").count() == 4
        menu.get_by_text("Pin to the plan").click()
        assert "pc-pinned" in page.locator("#solar-row").get_attribute("class")
        page.click("#solar-more-button")
        menu.get_by_text("Retire one").click()
        assert page.locator("#solar-count").inner_text() == "1"
        page.click("#coal-more-button")
        menu.get_by_text("Show in the weather log").click()
        assert "does not change its output" in page.locator("#pc-weather-plant").inner_text()
        page.keyboard.press("Escape")
        assert page.locator("#weather-log-panel").is_hidden()
        assert page.page_errors == []
        browser.close()


def test_number_keys_enter_and_backspace_play_from_the_keyboard(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        page.keyboard.press("4")
        assert "pc-selected" in page.locator("#solar-row").get_attribute("class")
        page.keyboard.press("Enter")
        page.keyboard.press("Enter")
        assert page.locator("#solar-count").inner_text() == "2"
        page.keyboard.press("Backspace")
        assert page.locator("#solar-count").inner_text() == "1"
        assert page.page_errors == []
        browser.close()


def test_function_key_bar_works_by_key_and_by_click(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        assert page.locator("#pc-fkeys .pc-fkey").count() >= 6
        page.click("#pc-fkey-f3")
        assert "Pick a plant" in page.locator(".pc-fkeys-note").inner_text()
        page.keyboard.press("1")
        page.keyboard.press("F3")
        assert page.locator("#coal-count").inner_text() == "1"
        page.click("#pc-fkey-f8")
        assert "2" in page.locator("#round-display").text_content()
        page.keyboard.press("F6")
        assert page.locator("#weather-log-panel").is_visible()
        assert page.page_errors == []
        browser.close()


def test_window_layouts_switch_and_save(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        page.keyboard.press("F1")
        assert page.locator("#weather-log-panel").is_visible()
        page.click("#coal-build-button")  # the board behind a layout stays usable
        assert page.locator("#coal-count").inner_text() == "1"
        page.keyboard.press("F2")
        assert page.locator("#weather-log-panel").is_hidden()
        assert page.locator("#summary-panel").is_visible() and page.locator("#career-panel").is_visible()
        page.click("#career-panel >> xpath=..//button[contains(@class,'pc-window-close')]")
        page.keyboard.press("Shift+F2")
        page.keyboard.press("F1")
        page.keyboard.press("F2")
        assert page.locator("#summary-panel").is_visible() and page.locator("#career-panel").is_hidden()
        assert page.page_errors == []
        browser.close()


def test_plan_table_window_sorts_and_builds_on_a_row_click(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        page.click("#pc-plan-open")
        window = page.locator("#pc-plantable-panel")
        assert window.is_visible() and window.locator("#plan-body tr").count() == 7
        page.click("#plan-sort-cost")
        assert "Gas" in window.locator("#plan-body tr").first.inner_text()
        window.locator("#plan-body tr").first.locator("th").click()
        assert page.locator("#gas-count").text_content() == "1"
        window.locator("#plan-body .plan-build[data-plant='coal']").click()
        assert page.locator("#coal-count").text_content() == "1"
        assert page.page_errors == []
        browser.close()


def test_drag_and_drop_map_builds_and_retires_and_has_click_and_key_ways(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base, 1280, 900)
        page.click("#pc-view-switch")
        assert page.locator("#plants").is_hidden()
        page.wait_for_timeout(500)
        page.locator("#pc-map-retire").scroll_into_view_if_needed()
        page.drag_and_drop(".pc-part[data-type='solar']", "#pc-map")
        page.drag_and_drop(".pc-part[data-type='solar']", "#pc-map")
        assert page.locator("#solar-count").text_content() == "2"
        assert "refunds" in (page.hover(".pc-tile[data-type='solar'] >> nth=0") or page.locator("#pc-map-status").inner_text())
        page.drag_and_drop(".pc-tile[data-type='solar'] >> nth=0", ".pc-bin")
        assert page.locator("#solar-count").text_content() == "1"
        page.focus(".pc-part[data-type='coal']")
        page.keyboard.press("Enter")  # pick the part: focus moves to the map
        page.keyboard.press("Enter")
        assert page.locator("#coal-count").text_content() == "1"
        page.click(".pc-part[data-type='coal']")  # put the part down
        page.click(".pc-tile[data-type='solar']")
        page.keyboard.press("Delete")
        page.click("#confirm-dialog-confirm")
        assert page.locator("#solar-count").text_content() == "0"
        assert page.page_errors == []
        browser.close()
