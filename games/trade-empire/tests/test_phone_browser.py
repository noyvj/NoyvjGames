"""The phone layout's tools (R4-TEMO) at a 360px touch screen."""
import contextlib

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import READY  # noqa: E402


@contextlib.contextmanager
def phone(base, width=360, height=740):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": width, "height": height}, has_touch=True, is_mobile=True)
        page = context.new_page()
        page.errors = []
        page.on("pageerror", lambda error: page.errors.append(str(error)))
        page.goto(base + "index.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_function("!!TradeUI.snap")
        yield page
        browser.close()


def tap_colony(page, colony):
    page.evaluate("document.querySelector('#map-canvas').scrollIntoView({block: 'center'})")
    page.wait_for_function("id => !!TradeChart.view.layout.nodes[id]", arg=colony)
    page.wait_for_timeout(100)
    page.touchscreen.tap(*page.evaluate("id => TradeChart.toClient(TradeChart.view.layout.nodes[id])", colony))


def state(page, expression):
    return page.evaluate("() => { const s = window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries});"
                         " return " + expression + "; }")


def overflow(page):
    return page.evaluate("document.documentElement.scrollWidth - window.innerWidth")


@pytest.mark.parametrize("width", [320, 360])
def test_the_chart_is_upright_and_two_taps_open_a_bottom_sheet_that_assigns_a_ship(base, width):
    with phone(base, width) as page:
        box = page.locator("#map-canvas").bounding_box()
        assert box["height"] >= box["width"]
        tap_colony(page, "aurum")
        assert "now pick where it goes" in page.locator("#te-route-hint").inner_text()
        tap_colony(page, "ferrum")
        sheet = page.locator("#te-sheet:not([hidden])")
        assert "Aurum Station to Ferrum Forge" in sheet.inner_text()
        place = sheet.bounding_box()
        assert place["x"] == 0 and place["y"] + place["height"] >= 740 - 52
        assert page.input_value("#te-sheet select[name=ship]") == "1"
        sheet.locator("button", has_text="Assign").click()
        assert page.evaluate("JSON.parse(localStorage['te-assigned'])") == {"1": ["aurum", "ferrum"]}
        sheet.locator("button", has_text="Send Ship 1 now").click()
        assert state(page, "s.ships['1'].destination") == "ferrum"
        assert overflow(page) <= 0
        assert page.errors == []


def test_the_ship_strip_sits_in_the_docked_panel_and_a_tap_gives_orders(base):
    with phone(base) as page:
        strip = page.locator("#mobile-needs-strip #te-ship-strip")
        assert strip.is_visible()
        box = strip.bounding_box()
        assert box["y"] > 740 * 0.6 and box["height"] >= 44
        strip.locator("[data-ship='1']").tap()
        sheet = page.locator("#te-sheet:not([hidden])")
        sheet.locator("button", has_text="Ferrum Forge").tap()
        assert state(page, "s.ships['1'].destination") == "ferrum"
        assert overflow(page) <= 0
        assert page.errors == []


def long_press(page, locator_or_point, ms=700):
    """A real touch held still, through the browser's own input pipeline."""
    if not isinstance(locator_or_point, (tuple, list)):
        box = locator_or_point.bounding_box()
        locator_or_point = (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    x, y = locator_or_point
    session = page.context.new_cdp_session(page)
    session.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    page.wait_for_timeout(ms)
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def test_a_long_press_on_a_ship_opens_a_round_menu_that_sends_assigns_and_renames(base):
    with phone(base) as page:
        chip = page.locator("#te-ship-strip [data-ship='1']")
        long_press(page, chip)
        menu = page.locator("#te-radial:not([hidden])")
        assert [b.inner_text() for b in menu.locator("button").all()] == ["Send to Ferrum Forge", "Assign route", "Rename"]
        assert page.locator("#te-sheet:not([hidden])").count() == 0
        menu.locator("button", has_text="Assign route").tap()
        assert "Route for Ship 1" in page.locator("#te-sheet:not([hidden])").inner_text()
        page.locator("#te-sheet .te-sheet-close").tap()
        page.evaluate("TradeUI.assign('1', ['aurum', 'ferrum'])")
        page.wait_for_timeout(200)
        long_press(page, chip)
        menu.locator("button", has_text="Send to Ferrum Forge").tap()
        assert state(page, "s.ships['1'].destination") == "ferrum"
        assert page.errors == []


def test_send_all_idle_ships_uses_each_route_and_lists_the_ones_without(base):
    with phone(base) as page:
        page.evaluate("TradeUI.assign('1', ['aurum', 'ferrum']); TradeUI.assign('2', ['verdant', 'cryo'])")
        page.locator("#te-send-all-row button").tap()
        text = page.locator("#te-sheet:not([hidden])").inner_text()
        assert "Sent (2)" in text and "Aurum Station → Ferrum Forge" in text
        assert "Not sent (2)" in text and "has no route yet" in text
        assert state(page, "[s.ships['1'].destination, s.ships['2'].destination, s.ships['3'].location]") == ["ferrum", "cryo", "ferrum"]
        assert overflow(page) <= 0
        assert page.errors == []


@pytest.mark.parametrize("width", [320, 360])
def test_the_top_card_shows_profit_per_minute_slots_and_the_next_need(base, width):
    with phone(base, width) as page:
        card = page.locator("#te-empire-card")
        page.wait_for_selector(".noyvj-pw-goals", state="attached", timeout=30000)   # shared blocks that load late and push content down
        assert card.is_visible() and card.bounding_box()["y"] < 740
        text = card.inner_text()
        assert "0 credits" in text and "0 of 2" in text and " needs " in text and "% met" in text
        page.evaluate("TradeUI.actions.send({ship: '1', to: 'ferrum'})")
        page.wait_for_function("!document.querySelector('#te-card-rate').textContent.startsWith('0 ')", timeout=60000)
        assert overflow(page) <= 0
        assert page.errors == []


def test_pinching_zooms_the_chart_and_a_double_tap_centres_a_colony(base):
    with phone(base) as page:
        page.evaluate("document.querySelector('#map-canvas').scrollIntoView({block: 'center'})")
        page.wait_for_timeout(200)
        box = page.locator("#map-canvas").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        session = page.context.new_cdp_session(page)

        def touch(kind, spread):
            points = [{"x": x - spread, "y": y, "id": 1}, {"x": x + spread, "y": y, "id": 2}] if spread else []
            session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})
        touch("touchStart", 30)
        for spread in (45, 60, 80):
            touch("touchMove", spread)
        touch("touchEnd", 0)
        page.wait_for_function("TradeChart.view.zoom > 1.8")
        assert page.locator("#te-sheet:not([hidden])").count() == 0 and page.evaluate("TradeUI.routeStart") is None
        page.locator(".te-zoom button", has_text="Reset view").tap()
        page.wait_for_function("TradeChart.view.zoom === 1")
        page.wait_for_timeout(200)
        point = page.evaluate("TradeChart.toClient(TradeChart.view.layout.nodes.verdant)")
        page.touchscreen.tap(*point)
        page.touchscreen.tap(*point)
        page.wait_for_function("TradeChart.view.zoom === 2")
        page.wait_for_timeout(200)
        centred = page.evaluate("TradeChart.toClient(TradeChart.view.layout.nodes.verdant)")
        assert abs(centred[0] - x) < 6
        assert page.evaluate("TradeUI.routeStart") is None
        assert page.errors == []


def test_half_asleep_mode_offers_only_the_most_valuable_idle_ship(base):
    with phone(base, 320) as page:
        page.locator("#te-empire-card button", has_text="Half-asleep").tap()
        sleep = page.locator("#te-sleep:not([hidden])")
        first = page.evaluate("TradeUI.snap.idle")
        assert first["name"] in sleep.inner_text() and sleep.locator("button").count() == 2
        send = sleep.locator("button", has_text="Send")
        assert send.bounding_box()["height"] >= 100
        send.tap()
        assert state(page, "s.ships['" + first["ship"] + "'].destination") == first["to"]
        page.wait_for_function("name => !document.querySelector('#te-sleep-ship').textContent.includes(name)", arg=first["name"])
        assert overflow(page) <= 0
        sleep.locator("button", has_text="Wake up").tap()
        assert page.locator("#te-sleep:not([hidden])").count() == 0
        assert page.errors == []


def test_battery_saver_repaints_the_chart_every_few_seconds_and_is_remembered(base):
    with phone(base) as page:
        page.evaluate("TradeUI.actions.battery()")
        assert page.evaluate("document.documentElement.classList.contains('battery-saver')")
        page.evaluate("TradeUI.actions.send({ship: '1', to: 'ferrum'})")
        count = ("() => { let n = 0; const end = TradeChart.end; TradeChart.end = function () { n++; return end.apply(this, arguments); };"
                 " return new Promise(done => setTimeout(() => { TradeChart.end = end; done(n); }, 3500)); }")
        assert page.evaluate(count) <= 1
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        assert page.evaluate("document.documentElement.classList.contains('battery-saver')")
        page.evaluate("TradeUI.actions.battery()")
        assert page.evaluate(count) >= 2
        assert page.errors == []


def swipe(page, box, dx):
    session = page.context.new_cdp_session(page)
    x, y = box["x"] + box["width"] / 2 - dx / 2, box["y"] + box["height"] / 2
    session.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for step in range(1, 6):
        session.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x + dx * step / 5, "y": y}]})
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


@pytest.mark.parametrize("width", [320, 360])
def test_a_colony_card_swipes_to_needs_and_stockpile_without_spending_anything(base, width):
    with phone(base, width) as page:
        row = page.locator("#colonies-panel .colony-row").first
        name = page.locator("#colony-aurum-name")
        name.evaluate("e => e.scrollIntoView({block: 'center'})")
        page.wait_for_timeout(200)
        card = row.bounding_box()
        assert card["height"] < 300
        for button in row.locator("button:visible").all():
            box = button.bounding_box()
            assert box["x"] + box["width"] <= card["x"] + card["width"]
        swipe(page, name.bounding_box(), -90)
        assert row.get_attribute("data-te-view") == "needs"
        assert "Needs Grain" in row.inner_text()
        swipe(page, name.bounding_box(), 90)
        assert row.get_attribute("data-te-view") == "card"
        swipe(page, name.bounding_box(), 90)
        assert row.get_attribute("data-te-view") == "stock" and "held" in row.inner_text()
        row.locator(".te-tabs button", has_text="Card").tap()
        assert row.get_attribute("data-te-view") == "card"
        assert state(page, "s.total_profit") == 0
        assert overflow(page) <= 0
        assert page.errors == []


@pytest.mark.parametrize("width", [320, 360])
def test_market_cards_sort_by_earnings_and_a_long_press_opens_the_price_history(base, width):
    with phone(base, width) as page:
        cards = "Array.from(document.querySelectorAll('#te-market-cards .market-row:not(.te-no-market) .market-price')).map(p => p.id.split('-')[1])"
        assert len(page.evaluate(cards)) == 5
        page.evaluate("TradeUI.actions.send({ship: '1', to: 'verdant'})")
        page.wait_for_function("TradeUI.snap.market.some(m => m.earned > 0)", timeout=60000)
        page.wait_for_function("() => " + cards + "[0] === 'ore'")
        first = page.locator("#te-market-cards .market-row").first
        assert "Earned" in first.inner_text() and "sells at" in first.inner_text()
        title = first.locator(".market-price")
        title.evaluate("e => e.scrollIntoView({block: 'center'})")
        page.wait_for_timeout(200)
        long_press(page, title)
        sheet = page.locator("#te-sheet:not([hidden])")
        assert "Ore price history" in sheet.inner_text() and sheet.locator("svg.te-history").count() == 1
        sheet.locator(".te-sheet-close").tap()
        first.locator("button", has_text="Price history").tap()
        assert "Ore price history" in sheet.inner_text()
        assert overflow(page) <= 0
        page.set_viewport_size({"width": 900, "height": 700})
        page.wait_for_function("!document.querySelector('#te-market-cards .market-row')")
        assert page.errors == []
