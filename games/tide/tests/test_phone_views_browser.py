"""The phone layout's R4-TIMO views in a real browser (index.html at phone width, with touch)."""
import pytest
from browser_helpers import READY

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_phone(p, base, width=360, height=740):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block",
                              has_touch=True, is_mobile=True)
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_function("window.TideViews && window.TideViews.data")
    return browser, page


def drag(page, from_selector, to_selector):
    page.locator(to_selector).scroll_into_view_if_needed()
    page.locator(from_selector).scroll_into_view_if_needed()
    start = page.locator(from_selector).bounding_box()
    end = page.locator(to_selector).bounding_box()
    page.mouse.move(start["x"] + start["width"] / 2, start["y"] + start["height"] / 2)
    page.mouse.down()
    page.mouse.move(end["x"] + end["width"] / 2, end["y"] + end["height"] / 2, steps=8)
    page.mouse.up()


def owned(page):
    return page.evaluate("window.TideViews.data.owned")


def test_dragging_a_seawall_onto_the_coast_asks_before_it_spends(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        drag(page, "#tide-chip-wall", "#coastline-tile-4-2")
        assert page.is_visible("#tide-drop-confirm") and owned(page) == 0
        assert "stretch C for 30 funds" in page.inner_text("#tide-drop-text")
        page.click("#tide-drop-no")
        assert owned(page) == 0 and not page.is_visible("#tide-drop-confirm")
        drag(page, "#tide-chip-wall", "#coastline-tile-4-2")
        page.click("#tide-drop-yes")
        assert page.evaluate("window.TideViews.data.units") == [[2, "wall"]]
        # tap instead of drag, and the opt-in that skips the question
        page.check("#tide-auto-place")
        page.click("#tide-chip-wetland")
        page.click("#coastline-tile-3-5")
        assert page.evaluate("window.TideViews.data.units") == [[2, "wall"], [5, "wetland"]]
        assert page.page_errors == []
        browser.close()


def test_advance_sits_bottom_centre_with_a_ring_of_seasons_left(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        box = page.locator("#advance-season-button").bounding_box()
        assert abs(box["x"] + box["width"] / 2 - 180) <= 4 and box["height"] >= 80 and box["y"] > 500
        assert page.inner_text(".tide-ring-count") == "4"
        for _ in range(3):
            page.click("#advance-season-button")
        assert page.inner_text(".tide-ring-count") == "1"
        page.click("#advance-season-button")
        assert page.inner_text(".tide-ring-count") == "4"
        page.set_viewport_size({"width": 900, "height": 700})
        page.wait_for_selector(".tide-ring-count", state="hidden")
        assert page.page_errors == []
        browser.close()


def test_the_edge_gauge_stays_in_view_and_names_the_flood_line(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=320)
        assert "next row floods at 15" in page.get_attribute("#tide-gauge", "aria-label")
        for _ in range(3):
            page.click("#advance-season-button")
        assert "Sea level 15" in page.get_attribute("#tide-gauge", "aria-label")
        page.evaluate("window.scrollTo(0, 900)")
        box = page.locator("#tide-gauge").bounding_box()
        assert box["x"] == 0 and box["y"] == 56 and box["width"] <= 16
        page.click("#tide-gauge")
        assert page.is_visible("#tide-gauge-text")
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()


def test_a_double_tap_zooms_into_the_stretch(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        shown = "Array.from(document.querySelectorAll('#coastline-grid .coastline-tile')).filter(t => t.offsetParent).length"
        total = page.evaluate(shown)
        page.locator("#coastline-tile-2-4").scroll_into_view_if_needed()
        page.tap("#coastline-tile-2-4")
        page.tap("#coastline-tile-2-4")
        page.wait_for_function("document.querySelector('#coastline-grid.tide-zoomed')")
        assert page.evaluate(shown) == total * 3 // 8
        assert "stretches D to F" in page.inner_text("#tide-build-note")
        page.click("#advance-season-button")
        assert page.evaluate(shown) == total * 3 // 8
        page.click("#tide-zoom")
        assert page.evaluate(shown) == total
        page.keyboard.press("z")
        assert page.evaluate(shown) == total * 3 // 8
        assert page.page_errors == []
        browser.close()


def test_the_season_strip_opens_a_season(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=320)
        for _ in range(9):
            page.click("#advance-season-button")
        assert page.locator(".tide-season").count() == 9
        assert page.evaluate("(() => { const s = document.getElementById('tide-strip'); return s.scrollWidth > s.clientWidth && s.scrollLeft > 0; })()")
        page.click(".tide-season[data-season='3']")
        text = page.inner_text("#tide-sheet")
        assert "You bought: nothing." in text and "Income: 0" in text
        page.keyboard.press("a")  # game keys wait while the sheet is open
        assert page.evaluate("window.TideViews.data.season") == 10
        page.click(".tide-sheet-view")
        assert page.evaluate("window.TideViews.data.scrubbed") == 4
        assert not page.is_visible("#tide-sheet")
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()


def test_meter_cards_swipe_flip_and_close(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=320, height=640)
        for _ in range(3):
            page.click("#advance-season-button")
        page.click("#tide-open-cards")
        assert "card 1 of 3" in page.inner_text(".tide-card-counter")
        page.evaluate("document.querySelector('.tide-card-track').scrollLeft = 320")
        page.wait_for_function("document.querySelector('.tide-card-counter').textContent.includes('card 2 of 3')")
        page.click(".tide-card[data-meter='fish'] .tide-card-flip")
        assert page.locator(".tide-card[data-meter='fish'] svg").count() == 1
        page.click("#tide-cards [aria-label='Next card']")
        assert "card 3 of 3" in page.inner_text(".tide-card-counter")
        page.keyboard.press("a")
        assert page.evaluate("window.TideViews.data.season") == 4
        page.keyboard.press("Escape")
        assert not page.is_visible("#tide-cards")
        assert page.evaluate("document.getElementById('game').inert") is False
        assert page.page_errors == []
        browser.close()


def test_calm_harbour_shows_one_word_and_no_numbers(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.click("#tide-open-calm")
        assert page.inner_text(".tide-calm-word") == "Thriving"
        assert not any(ch.isdigit() for ch in page.inner_text("#tide-calm"))
        page.click("#tide-calm [data-invest='adaptation']")
        assert owned(page) == 1
        page.click("#tide-calm-advance")
        assert page.evaluate("window.TideViews.data.season") == 2
        page.click("#tide-calm-close")
        assert not page.is_visible("#tide-calm")
        assert page.page_errors == []
        browser.close()


def test_holding_a_season_on_a_graph_opens_what_was_decided(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.click("#adaptation-invest-button")
        for _ in range(4):
            page.click("#advance-season-button")
        graph = page.locator("#acidity-fish-graph svg")
        page.evaluate("document.querySelector('#acidity-fish-graph').scrollIntoView({block: 'center'})")
        page.wait_for_timeout(400)  # a scroll still in flight would rightly cancel the press
        box = graph.bounding_box()
        page.mouse.move(box["x"] + 1, box["y"] + box["height"] / 2)
        page.mouse.down()
        page.wait_for_selector("#tide-sheet", state="visible")
        page.mouse.up()
        assert "Season 1: what you decided" in page.inner_text("#tide-sheet")
        assert "You bought: 1 Adaptation." in page.inner_text("#tide-sheet")
        page.click("#tide-sheet-close")
        graph.focus()
        page.keyboard.press("Home")
        page.keyboard.press("Enter")
        assert page.is_visible("#tide-sheet")
        assert page.page_errors == []
        browser.close()


def test_battery_saver_stops_every_animation_and_is_remembered(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        moving = "document.getAnimations().filter(a => a.playState === 'running' && a.effect.getTiming().iterations === Infinity).length"
        assert page.evaluate(moving) > 0
        page.click("#tide-battery")
        assert page.evaluate(moving) == 0
        page.click("#advance-season-button")
        assert page.evaluate(moving) == 0
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_function("document.documentElement.hasAttribute('data-tide-battery')")
        page.set_viewport_size({"width": 900, "height": 700})
        page.wait_for_function("!document.documentElement.hasAttribute('data-tide-battery')")
        assert page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width", [320, 390])
def test_the_thumb_rail_invests_and_flips_to_the_left(base, width):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=width, height=640)
        box = page.locator("#tide-rail").bounding_box()
        assert box["x"] + box["width"] >= width - 4
        page.click("[data-rail='adaptation']")
        assert owned(page) == 1
        page.click("#tide-rail-flip")
        assert page.locator("#tide-rail").bounding_box()["x"] <= 4
        assert page.locator("#tide-gauge").bounding_box()["x"] >= width - 16
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        grid = page.locator("#coastline-grid").bounding_box()
        assert grid["x"] >= 54, grid
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_selector("html.tide-rail-left #tide-rail", state="visible")
        page.set_viewport_size({"width": 1280, "height": 800})
        page.wait_for_selector("#tide-rail", state="hidden")
        assert page.page_errors == []
        browser.close()
