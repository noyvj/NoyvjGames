"""The phone ring tools in a real browser (index.html at phone sizes, with touch)."""
import pytest
from browser_helpers import READY

sync_api = pytest.importorskip("playwright.sync_api")


def open_phone(p, base, width=360, height=740, tab="Invest"):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block", has_touch=True, is_mobile=True)
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_selector("#loop-ring-view", state="attached")
    page.evaluate("document.querySelectorAll('#tutorial-overlay').forEach((n) => n.remove())")
    if width <= 640 and tab:
        page.click("#loop-dock >> text=" + tab)
    return browser, page


def swipe(page, element, dx, dy=0):
    """A real one-finger flick (touch events and pointer events, as a phone sends them) from the middle of `element`."""
    box = element.bounding_box()
    x, y = box["x"] + box["width"] / 2 - dx / 2, box["y"] + box["height"] / 2 - dy / 2
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for step in range(1, 9):
        point = {"x": x + dx * step / 8, "y": y + dy * step / 8}
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    cdp.detach()


def test_tapping_a_node_opens_a_sheet_with_one_slider_and_only_buy_spends(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.tap("#loop-ring-node-recycle")
        page.wait_for_selector("#loop-sheet:visible")
        assert page.locator("#loop-sheet input[type=range]").count() == 1
        page.locator("#loop-sheet-slider").fill("100")
        assert "0 repair, 0 reuse, 10 recycle" in page.inner_text(".loop-sheet-result")
        assert page.inner_text("#funds-display") == "Funds: 300"
        page.click(".loop-sheet-buy")
        page.wait_for_function("document.getElementById('recycle-count').innerText === '10'")
        assert not page.is_visible("#loop-sheet")
        assert page.page_errors == []
        browser.close()


def test_advance_is_a_wide_bar_with_the_circular_share_round_it(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base, width=320, height=640)
        bar = page.locator("#loop-dock-advance")
        page.wait_for_selector(".loop-bar-ring", state="attached")
        assert "0% circular" in bar.inner_text()
        assert bar.bounding_box()["width"] > 290
        page.tap("#repair-invest-button")
        page.wait_for_function("document.querySelector('.loop-bar-label').textContent.includes('6% circular')")
        assert page.evaluate("document.querySelector('.loop-bar-fill').style.strokeDasharray").startswith("6")
        bar.tap()
        page.wait_for_function("document.getElementById('cycle-display').innerText.includes('2')")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.page_errors == []
        browser.close()


def test_the_circular_percent_is_pinned_with_a_band_pattern_and_word(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base, width=320, height=640)
        page.wait_for_selector("#loop-pin:visible")
        assert "0%" in page.inner_text("#loop-pin") and "Straight line" in page.inner_text("#loop-pin")
        page.locator("#loop-ring-node-recycle").tap()
        page.locator("#loop-sheet-slider").fill("100")
        page.click(".loop-sheet-buy")
        page.wait_for_function("document.getElementById('loop-pin').dataset.band === 'closed'")
        page.evaluate("window.scrollTo(0, 2000)")
        assert page.locator("#loop-pin").bounding_box()["y"] == 44
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth") and page.page_errors == []
        browser.close()


def test_a_swipe_on_the_ring_shows_last_cycle_beside_this_one(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base, width=320, height=640)
        page.tap("#repair-invest-button")
        page.tap("#loop-dock-advance")
        page.tap("#repair-invest-button")
        view = page.locator("#loop-ring-view")
        view.scroll_into_view_if_needed()
        swipe(page, view, -120)
        page.wait_for_selector(".loop-compare:visible")
        assert page.locator(".loop-compare figure").count() == 2
        assert "Last cycle (1)" in page.inner_text(".loop-compare") and "Now (2)" in page.inner_text(".loop-compare")
        assert page.evaluate("document.body.dataset.loopActive") == "invest"  # the tabs did not move
        assert not page.is_visible("#loop-sheet")
        page.tap("#loop-compare-button")
        page.wait_for_selector("#loop-ring-view .loop-ring", state="visible")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth") and page.page_errors == []
        browser.close()


def test_a_left_swipe_on_a_goods_card_asks_and_then_relabels(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base, width=320, height=640, tab="Chain")
        page.tap("#loop-dock >> text=Invest")
        page.tap("#repair-invest-button")
        page.tap("#loop-dock-advance")  # the chain is running: relabelling is words only from here
        page.tap("#loop-dock >> text=Chain")
        card = page.locator('.loop-goods-card[data-goods="clothing"]')
        card.scroll_into_view_if_needed()
        swipe(page, card, -110)
        page.wait_for_selector(".loop-goods-ask")
        assert page.evaluate("document.body.dataset.loopActive") == "chain"  # the tabs did not move
        assert page.evaluate("window.pyodide.globals.get('get_state')().toJs().get('goods_category')") != "clothing"
        page.tap(".loop-goods-yes")
        page.wait_for_selector('.loop-goods-card--current[data-goods="clothing"]')
        page.tap('.loop-goods-card[data-goods="furniture"] .loop-goods-relabel')  # no swipe needed
        page.wait_for_selector('.loop-goods-card--current[data-goods="furniture"]')
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth") and page.page_errors == []
        browser.close()


def test_large_print_enlarges_the_ring_and_keeps_it_on_one_screen(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base, width=320, height=640)
        size = "parseFloat(getComputedStyle(document.querySelector('#loop-ring-node-recycle .loop-ring-label')).fontSize)"
        small = page.evaluate(size)
        page.evaluate("document.getElementById('loop-large-print-checkbox').click()")
        assert page.evaluate(size) >= small * 1.4
        for measure in ("repair", "reuse", "recycle"):
            box = page.locator("#loop-ring-node-%s .loop-ring-label" % measure).bounding_box()
            assert box["x"] >= 0 and box["x"] + box["width"] <= 320
        tops = [page.locator("#loop-ring-node-%s .loop-ring-label" % m).bounding_box() for m in ("repair", "recycle")]
        assert tops[1]["y"] + tops[1]["height"] - tops[0]["y"] < 640 - 92 - 176  # names, numbers and ring fit between the bars
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.reload()
        page.wait_for_selector("#loop-ring-view", state="attached", timeout=90000)
        assert page.evaluate("document.body.classList.contains('loop-large-print')")
        page.evaluate("document.getElementById('settings-reset-button').click()")
        assert not page.evaluate("document.body.classList.contains('loop-large-print')")
        assert page.page_errors == []
        browser.close()


def test_sideways_the_diagram_is_on_the_left_and_the_investments_on_the_right(base):
    with sync_api.sync_playwright() as p:
        for width, height in ((568, 320), (844, 390)):
            browser, page = open_phone(p, base, width=width, height=height, tab=None)
            page.wait_for_selector("#loop-bench:visible")
            ring = page.locator("#loop-bench .loop-ring").bounding_box()
            invest = page.locator("#repair-invest-button")
            invest.scroll_into_view_if_needed()
            assert ring["x"] + ring["width"] < width * 0.45 < invest.bounding_box()["x"]
            assert ring["y"] + ring["height"] <= height - 50
            assert not page.is_visible("#chain-flow-section") and not page.is_visible("#loop-dock")
            invest.tap()
            page.wait_for_function("document.querySelector('.loop-bench-numbers').textContent.includes('6% circular')")
            page.locator("#loop-bench-advance").tap()
            page.wait_for_function("document.querySelector('.loop-bench-numbers').textContent.startsWith('Cycle 2')")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.tap("#loop-bench-leave")
            assert page.is_visible("#chain-flow-section") or width <= 640
            assert page.is_visible("#loop-bench-back")
            page.tap("#loop-bench-back")
            page.set_viewport_size({"width": 360, "height": 740})  # upright again
            page.wait_for_selector("#loop-bench", state="hidden")
            assert page.evaluate("document.getElementById('circularity').contains(document.getElementById('loop-ring-view'))")
            assert page.page_errors == []
            browser.close()


def test_double_tap_fits_the_diagram_and_a_pinch_zooms_into_it(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base, width=360, height=740)
        width = "document.querySelector('.loop-ring').getBoundingClientRect().width"
        small = page.evaluate(width)
        zoom = page.locator(".loop-zoom")
        zoom.scroll_into_view_if_needed()
        box = zoom.bounding_box()
        page.touchscreen.tap(box["x"] + 20, box["y"] + 20)
        page.touchscreen.tap(box["x"] + 20, box["y"] + 20)
        page.wait_for_function(width + " > %d" % (small + 10))
        fit = page.evaluate(width)
        box = zoom.bounding_box()
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        cdp = page.context.new_cdp_session(page)
        for kind, apart in [("touchStart", 30)] + [("touchMove", 30 + 10 * n) for n in range(1, 8)]:
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": cx - apart, "y": cy, "id": 1}, {"x": cx + apart, "y": cy, "id": 2}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        page.wait_for_function(width + " > %d" % (fit * 1.5))
        assert not page.is_visible(".loop-compare") and not page.is_visible("#loop-sheet")
        page.tap('.loop-zoom-bar button[aria-label="Fit the diagram to the screen"]')
        page.wait_for_function("Math.abs(%s - %d) < 3" % (width, fit))
        zoom.focus()
        page.keyboard.press("+")
        assert page.evaluate(width) > fit * 1.2
        page.keyboard.press("0")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth") and page.page_errors == []
        browser.close()


def test_a_long_press_on_a_node_explains_its_flows_without_buying(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base, width=360, height=740)
        node = page.locator("#loop-ring-node-reuse")
        node.scroll_into_view_if_needed()
        box = node.bounding_box()
        cdp = page.context.new_cdp_session(page)
        point = {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2}
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
        page.wait_for_selector("#loop-flows-card:visible")
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        page.wait_for_timeout(300)
        text = page.inner_text("#loop-flows-card")
        assert "In: used goods handed back" in text and "Out: nothing yet" in text and "One more costs 25" in text
        assert not page.is_visible("#loop-sheet") and page.inner_text("#funds-display") == "Funds: 300"
        page.keyboard.press("Escape")
        page.wait_for_selector("#loop-flows-card", state="hidden")
        node.press("i")  # the keyboard way
        page.wait_for_selector("#loop-flows-card:visible")
        page.tap("#loop-flows-card button")
        node.tap()  # an ordinary tap still opens the sheet
        page.wait_for_selector("#loop-sheet:visible")
        assert page.page_errors == []
        browser.close()


def test_half_asleep_mode_is_one_button_that_repeats_and_advances(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base, width=320, height=640)
        page.tap("#repair-invest-button")
        page.tap("#loop-dock-advance")
        page.wait_for_function("document.getElementById('cycle-display').innerText.includes('2')")
        page.tap("#loop-sleep-button")
        page.wait_for_selector("#loop-sleep:visible")
        assert page.locator("#loop-sleep button").count() == 2  # the one big button, and Wake up
        assert "Buy Repair ×1 again" in page.inner_text(".loop-sleep-go")
        page.tap(".loop-sleep-go")
        page.wait_for_function("document.querySelector('.loop-sleep-line').textContent.startsWith('Cycle 3')")
        assert page.inner_text("#repair-count") == "2"
        page.tap(".loop-sleep-wake")
        page.wait_for_selector("#loop-sleep", state="hidden")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth") and page.page_errors == []
        browser.close()
