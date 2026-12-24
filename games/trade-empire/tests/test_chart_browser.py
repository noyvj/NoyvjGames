"""The interactive chart and the ship-order sheets in a real browser (R4-TEPC and R4-TEMO)."""
import contextlib

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import READY, open_game  # noqa: E402


@contextlib.contextmanager
def desktop(base, width=1280, height=800):
    """The Desktop page (pc.html), ready to play."""
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_context(viewport={"width": width, "height": height}).new_page()
        page.errors = []
        page.on("pageerror", lambda error: page.errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_function("!!TradeUI.snap")
        yield page
        browser.close()


def node(page, colony):
    """Screen position of a colony on the chart."""
    page.locator("#map-canvas").scroll_into_view_if_needed()
    page.wait_for_function("id => !!TradeChart.view.layout.nodes[id]", arg=colony)
    return page.evaluate("id => TradeChart.toClient(TradeChart.view.layout.nodes[id])", colony)


def drag(page, start, end):
    page.mouse.move(*start)
    page.mouse.down()
    page.mouse.move(*end, steps=8)
    page.mouse.up()


def state(page, expression):
    return page.evaluate("() => { const s = window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries});"
                         " return " + expression + "; }")


def test_dragging_between_colonies_offers_a_route_and_only_the_button_sends(base):
    with desktop(base) as page:
        drag(page, node(page, "aurum"), node(page, "ferrum"))
        sheet = page.locator("#te-sheet:not([hidden])")
        assert "Aurum Station to Ferrum Forge" in sheet.inner_text()
        assert state(page, "s.ships['1'].location") == "aurum"
        sheet.locator("button", has_text="Send Ship 1 now").click()
        assert state(page, "s.ships['1'].destination") == "ferrum"
        page.keyboard.press("Escape")
        assert page.locator("#te-sheet:not([hidden])").count() == 0
        assert page.errors == []


def test_the_wheel_zooms_dragging_space_pans_and_full_window_covers_it(base):
    with desktop(base) as page:
        page.locator("#map-canvas").hover()
        page.mouse.wheel(0, -600)
        page.wait_for_function("TradeChart.view.zoom > 1.5")
        before = page.evaluate("TradeChart.view.midX")
        box = page.locator("#map-canvas").bounding_box()
        drag(page, (box["x"] + 20, box["y"] + 20), (box["x"] + 140, box["y"] + 20))
        page.wait_for_function("x => TradeChart.view.midX < x", arg=before)
        page.keyboard.press("f")
        page.wait_for_function("document.querySelector('#map-canvas').getBoundingClientRect().width > 1200")
        page.keyboard.press("Escape")
        page.wait_for_function("document.querySelector('#map-canvas').getBoundingClientRect().width < 1000")
        assert page.errors == []


def test_colony_buttons_set_up_a_route_with_the_keyboard_and_the_line_is_kept(base):
    with desktop(base) as page:
        page.focus("#te-colonies [data-colony=verdant]")
        page.keyboard.press("Enter")
        page.focus("#te-colonies [data-colony=aurum]")
        page.keyboard.press("Enter")
        page.locator("#te-sheet button", has_text="Keep this route").click()
        assert page.evaluate("JSON.parse(localStorage['te-lanes'])") == [["verdant", "aurum"]]
        assert page.errors == []


def test_hovering_or_focusing_a_colony_shows_its_needs_stockpile_and_ships(base):
    with desktop(base) as page:
        page.mouse.move(*node(page, "aurum"))
        card = page.locator("#te-card:not([hidden])")
        text = card.inner_text()
        assert "Aurum Station" in text and "Needs: Grain " in text and "Stockpile:" in text and "Ship 1 (docked here)" in text
        page.mouse.move(5, 5)
        assert page.locator("#te-card:not([hidden])").count() == 0
        page.focus("#te-colonies [data-colony=cryo]")
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Tab")
        assert "Cryo" in card.inner_text()
        assert page.errors == []


def test_right_clicking_a_ship_offers_send_priority_rename_and_history(base):
    with desktop(base) as page:
        page.click("#ship-1-label", button="right")
        menu = page.locator("#te-menu:not([hidden])")
        assert all(word in menu.inner_text() for word in ("Send to colony", "Priority: normal", "Rename", "history"))
        menu.locator("button", has_text="Priority").click()
        menu.locator("button", has_text="high priority").click()
        assert page.evaluate("JSON.parse(localStorage['te-priority'])") == {"1": "high"}
        page.click("#ship-1-panel .te-orders-button")
        menu.locator("button", has_text="Rename").click()
        page.fill("#te-sheet input[name=name]", "Old Faithful")
        page.press("#te-sheet input[name=name]", "Enter")
        page.wait_for_function("document.querySelector('#ship-1-label').textContent.includes('Old Faithful')")
        page.click("#ship-1-panel .te-orders-button")
        menu.locator("button", has_text="Send to colony").click()
        menu.locator("button", has_text="Ferrum Forge").click()
        assert state(page, "s.ships['1'].destination") == "ferrum"
        point = page.evaluate("TradeChart.toClient(TradeChart.view.layout.ships['2'])")
        page.mouse.click(point[0], point[1], button="right")
        menu.locator("button", has_text="history").click()
        assert "History of Ship 2" in page.locator("#te-sheet:not([hidden])").inner_text()
        assert page.errors == []


def test_dragging_a_ship_from_the_fleet_list_previews_a_route_and_assigns_only_on_the_button(base):
    with desktop(base) as page:
        chip = page.locator("#te-roster [data-ship='1']")
        box = chip.bounding_box()
        a, b = node(page, "aurum"), node(page, "ferrum")
        chip_box = chip.bounding_box()
        page.mouse.move(chip_box["x"] + box["width"] / 2, chip_box["y"] + box["height"] / 2)
        page.mouse.down()
        page.mouse.move((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, steps=10)
        assert "Aurum Station → Ferrum Forge, about " in page.locator("#te-ghost").inner_text()
        page.mouse.up()
        sheet = page.locator("#te-sheet:not([hidden])")
        assert "Ship 1 on this route" in sheet.inner_text()
        assert page.evaluate("localStorage['te-assigned'] || null") is None
        sheet.locator("button", has_text="Assign").click()
        assert page.evaluate("JSON.parse(localStorage['te-assigned'])") == {"1": ["aurum", "ferrum"]}
        page.keyboard.press("Escape")
        page.focus("#te-roster [data-ship='2']")
        page.keyboard.press("Enter")
        page.select_option("#te-sheet select[name=from]", "verdant")
        page.select_option("#te-sheet select[name=to]", "cryo")
        page.locator("#te-sheet button", has_text="Preview route").click()
        assert "Verdant Reach to Cryo" in sheet.inner_text()
        assert page.errors == []


def test_a_shift_drag_selects_ships_and_one_order_sends_them_all(base):
    with desktop(base) as page:
        box = page.locator("#map-canvas").bounding_box()
        page.wait_for_function("Object.keys(TradeChart.view.layout.ships).length === 4")
        page.keyboard.down("Shift")
        drag(page, (box["x"] + 4, box["y"] + 4), (box["x"] + box["width"] - 4, box["y"] + box["height"] - 4))
        page.keyboard.up("Shift")
        bar = page.locator("#te-selection:not([hidden])")
        assert "4 selected" in bar.inner_text()
        bar.locator("select[name=to]").select_option("helion")
        bar.locator("button", has_text="Send").click()
        assert state(page, "Object.values(s.ships).filter(x => x.destination === 'helion').length") == 4
        page.keyboard.press("Escape")
        assert page.locator("#te-selection:not([hidden])").count() == 0
        assert page.errors == []


def test_control_groups_save_with_ctrl_and_recall_with_the_number(base):
    with desktop(base) as page:
        page.locator("#te-roster [data-ship='2']").click(modifiers=["Shift"])
        page.locator("#te-roster [data-ship='3']").click(modifiers=["Shift"])
        page.keyboard.press("Control+Digit1")
        page.keyboard.press("Escape")
        page.focus("#te-colonies [data-colony=ferrum]")
        page.keyboard.press("Control+Digit2")
        assert page.evaluate("JSON.parse(localStorage['te-groups'])") == {"1": {"ships": ["2", "3"]}, "2": {"colony": "ferrum"}}
        page.keyboard.press("Digit1")
        assert "2 selected" in page.locator("#te-selection").inner_text()
        page.keyboard.press("Digit2")
        page.wait_for_function("TradeChart.view.zoom > 1.5")
        page.wait_for_selector("#te-card:not([hidden])")
        assert "Ferrum Forge" in page.locator("#te-card").inner_text()
        assert page.errors == []


def test_p_toggles_a_profit_overlay_that_ranks_every_route(base):
    with desktop(base) as page:
        page.keyboard.press("p")
        assert page.is_visible("#te-overlay-legend")
        routes = page.evaluate("TradeUI.overlayRoutes")
        assert len(routes) == 5 and routes[0]["value"] >= routes[-1]["value"] > 0
        assert routes[0]["band"]["dash"] != routes[-1]["band"]["dash"]
        page.keyboard.press("p")
        assert not page.is_visible("#te-overlay-legend")
        assert page.errors == []


def test_the_route_ledger_ribbon_reports_each_route_after_a_delivery_on_a_wide_screen(base):
    with desktop(base) as page:
        assert "after the first delivery" in page.locator("#te-ribbon").inner_text()
        page.evaluate("TradeUI.actions.send({ship: '1', to: 'ferrum'})")
        page.wait_for_function("document.querySelector('#te-ribbon').textContent.includes('Aurum Station → Ferrum Forge: last')")
        page.click("#te-ribbon button")
        assert page.locator("#te-ribbon button").get_attribute("aria-pressed") == "true"
        page.set_viewport_size({"width": 1000, "height": 700})
        assert not page.is_visible("#te-ribbon")
        assert page.errors == []


def test_alt_click_opens_the_trade_post_window_and_shift_click_builds_a_route_leg_by_leg(base):
    with desktop(base) as page:
        page.keyboard.down("Alt")
        page.mouse.click(*node(page, "ferrum"))
        page.keyboard.up("Alt")
        page.wait_for_selector("#pc-market-panel:not([hidden])")
        assert "Machinery" in page.locator("#pc-market-panel .market-row.te-here").inner_text()
        page.keyboard.press("Escape")
        for colony in ("aurum", "ferrum", "verdant"):
            page.keyboard.down("Shift")
            page.mouse.click(*node(page, colony))
            page.keyboard.up("Shift")
        text = page.locator("#te-sheet:not([hidden])").inner_text()
        assert "Aurum Station to Verdant Reach" in text and "Ferrum Forge → Verdant Reach" in text
        assert page.errors == []


def test_save_files_list_a_thumbnail_profit_and_slots_and_load_only_after_a_confirm(base):
    with desktop(base) as page:
        page.click("#pc-menu-button")
        page.click("#te-save-files-button")
        page.click("#te-files [data-te-act=fileSave][data-n='1']")
        files = page.locator("#te-files")
        assert "Profit 0 credits · Automation slots 0/2" in files.inner_text()
        assert page.locator("#te-files img.te-file-thumb").get_attribute("src").startswith("data:image/jpeg")
        page.keyboard.press("Escape")
        page.evaluate("TradeUI.actions.send({ship: '1', to: 'ferrum'})")
        page.click("#pc-menu-button")
        page.click("#te-save-files-button")
        page.click("#te-files [data-te-act=fileLoad][data-n='1']")
        assert state(page, "s.ships['1'].location") is None
        page.click("#confirm-dialog-confirm")
        assert state(page, "s.ships['1'].location") == "aurum"
        assert page.errors == []
