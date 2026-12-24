"""The phone layout's chart table (R4-DEMO-2 onward), driven in a real browser with real touch events."""
import pytest
from browser_helpers import READY  # noqa: F401  (the `base` fixture comes from conftest.py)

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_phone(p, base, width=375, height=740, view=None):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=True, is_mobile=True, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    if view:
        ctx.add_init_script("localStorage.setItem('dead-reckoning:phone-view', '%s')" % view)
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_selector("#chart-holder svg", state="attached")
    return browser, page


def touch(page, cdp, kind, points):
    cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(points)]})
    page.wait_for_timeout(30)


def middle(page):
    page.eval_on_selector("#chart-holder", "n => n.scrollIntoView({block: 'center'})")
    box = page.locator("#chart-holder").bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def test_pinching_zooms_and_dragging_pans_the_chart(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, view="page")
        cdp = page.context.new_cdp_session(page)
        whole = page.get_attribute("#dr-chart", "viewBox")
        x, y = middle(page)
        touch(page, cdp, "touchStart", [(x - 30, y), (x + 30, y)])
        for d in (50, 80, 110):
            touch(page, cdp, "touchMove", [(x - d, y), (x + d, y)])
        touch(page, cdp, "touchEnd", [])
        zoomed = page.get_attribute("#dr-chart", "viewBox")
        assert zoomed != whole and float(zoomed.split()[2]) < 300
        touch(page, cdp, "touchStart", [(x, y)])
        for step in (20, 45, 70):
            touch(page, cdp, "touchMove", [(x + step, y)])
        touch(page, cdp, "touchEnd", [])
        assert page.get_attribute("#dr-chart", "viewBox") != zoomed
        assert page.text_content("#ruler-readout") == "No point marked."
        page.click("#chart-tools [data-view=centre]")
        assert page.get_attribute("#dr-chart", "viewBox") == whole
        assert page.page_errors == []
        browser.close()


def test_a_long_press_drops_a_fix_mark_and_the_button_does_it_with_a_tap(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, view="page")
        cdp = page.context.new_cdp_session(page)
        x, y = middle(page)
        touch(page, cdp, "touchStart", [(x, y)])
        page.wait_for_timeout(800)
        touch(page, cdp, "touchEnd", [])
        assert page.locator(".dr-pencil-cross").count() == 1
        assert page.text_content("#ruler-readout") == "No point marked."       # the press was not also a tap
        page.tap("#fix-mark-button")
        page.touchscreen.tap(x + 40, y)
        assert page.locator(".dr-pencil-cross").count() == 2
        page.tap("#clear-marks-button")
        assert page.locator(".dr-pencil-cross").count() == 0
        page.touchscreen.tap(x, y)
        page.wait_for_function("document.querySelector('#ruler-readout').textContent !== 'No point marked.'")
        assert page.page_errors == []
        browser.close()


def test_the_wheels_set_speed_and_time(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, view="page")
        page.tap("#leg-card-button")
        assert page.text_content("#leg-card-title") == "New leg"
        page.tap("#leg-card-add")
        page.wait_for_function("document.querySelector('#total-legs').textContent === '1'")
        leg = page.evaluate("DeadReckoningApp.view().legs[0]")
        # tap the line below the middle of each wheel: one step up
        for wheel, field in (("#wheel-speed", "speed"), ("#wheel-hours", "hours")):
            box = page.locator(wheel).bounding_box()
            page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] - 20)
            page.wait_for_function("([f, v]) => DeadReckoningApp.view().legs[0][f] === v", arg=[field, leg[field] + 0.5])
        # spinning (scrolling) works too, and so do the arrow keys
        page.eval_on_selector("#wheel-hours", "n => { n.scrollTop = 44 * 5; }")
        page.wait_for_function("DeadReckoningApp.view().legs[0].hours === 3")
        page.focus("#wheel-hours")
        page.keyboard.press("ArrowDown")
        assert page.evaluate("DeadReckoningApp.view().legs[0].hours") == 2.5
        assert page.get_attribute("#wheel-hours", "aria-valuenow") == "2.5"
        page.fill("#leg-card-heading", "135")
        page.press("#leg-card-heading", "Tab")
        assert page.evaluate("DeadReckoningApp.view().legs[0].heading") == 135
        page.tap("#leg-card-more")
        assert page.evaluate("DeadReckoningApp.view().legs[0].heading") == 140
        card = page.locator("#leg-card").bounding_box()
        assert card["y"] >= 0 and card["y"] + card["height"] <= 740 - 50
        page.set_viewport_size({"width": 320, "height": 640})
        card = page.locator("#leg-card").bounding_box()
        assert card["x"] >= 0 and card["x"] + card["width"] <= 320
        page.tap("#leg-card-close")
        assert page.is_hidden("#leg-card")
        assert page.page_errors == []
        browser.close()


def test_the_chart_fills_a_portrait_screen_and_the_plan_peeks_up(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        chart = page.locator("#chart-holder").bounding_box()
        assert chart["height"] > 740 * 0.45 and chart["y"] < 140
        tools = page.locator("#chart-tools").bounding_box()
        grip = page.locator("#plan-sheet-grip").bounding_box()
        assert tools["y"] + tools["height"] <= grip["y"] + 1          # the chart and its buttons are all on screen, above the sheet
        assert page.is_hidden("#add-leg-button")
        page.tap("#plan-sheet-grip")
        page.tap("#add-leg-button")
        assert "1 leg" in page.text_content("#plan-sheet-grip")
        page.tap("#plan-sheet-grip")
        assert page.is_hidden("#plan-sheet-body")
        page.tap("#sail-button")
        page.wait_for_function("document.querySelector('#plan-sheet-grip').textContent.indexOf('passage') > -1")
        page.tap("#plan-sheet-grip")
        assert page.is_visible("#result-panel")
        page.tap("#table-view-button")                              # the ordinary page, remembered
        assert page.locator("#plan-sheet").count() == 0
        assert page.eval_on_selector("#result-panel", "n => n.parentNode.className") == "play"
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_selector("#chart-holder svg", state="attached")
        assert page.locator("#plan-sheet").count() == 0
        page.tap("#table-view-button")
        assert page.locator("#plan-sheet").count() == 1
        for width, height in ((320, 568), (375, 740)):
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_timeout(200)
            assert page.evaluate("document.documentElement.scrollWidth") <= width
        assert page.page_errors == []
        browser.close()


def test_the_leg_card_slides_to_the_top_and_back(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        cdp = page.context.new_cdp_session(page)
        page.tap("#leg-card-button")
        low = page.locator("#leg-card").bounding_box()["y"]
        title = page.locator("#leg-card-title").bounding_box()
        x, y = title["x"] + title["width"] / 2, title["y"] + title["height"] / 2
        touch(page, cdp, "touchStart", [(x, y)])
        for dy in (60, 150, 260):
            touch(page, cdp, "touchMove", [(x, y - dy)])
        touch(page, cdp, "touchEnd", [])
        assert page.locator("#leg-card").bounding_box()["y"] < 120 < low
        assert page.get_attribute("#leg-card-move", "aria-label").endswith("bottom")
        page.tap("#leg-card-move")                                      # the tap way back
        assert page.locator("#leg-card").bounding_box()["y"] == low
        assert page.page_errors == []
        browser.close()


def test_turned_sideways_the_chart_is_full_screen_with_a_floating_editor(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=740, height=360)
        chart = page.locator("#chart-holder").bounding_box()
        card = page.locator("#leg-card").bounding_box()
        assert chart["height"] > 200 and chart["x"] + chart["width"] <= card["x"] + 1      # beside the editor, not under it
        assert card["x"] > 300 and card["y"] >= 0 and card["y"] + card["height"] <= 360 - 50
        page.tap("#leg-card-close")
        assert page.locator("#chart-holder").bounding_box()["width"] > 700            # the whole screen
        page.tap("#leg-card-button")
        page.tap("#leg-card-add")
        page.wait_for_function("DeadReckoningApp.view().legs.length === 1")
        page.tap("#leg-card-sail")
        page.wait_for_function("DeadReckoningApp.view().phase === 'reveal'")
        page.tap("#plan-sheet-grip")
        assert page.is_visible("#result-panel")
        page.tap("#plan-sheet-grip")
        page.tap("#table-view-button")
        assert page.eval_on_selector("#chart-panel", "n => getComputedStyle(n).position") != "fixed"
        page.tap("#table-view-button")
        page.set_viewport_size({"width": 360, "height": 740})          # turned back: the portrait table again
        page.wait_for_function("!document.documentElement.classList.contains('chart-table-land')")
        assert page.locator("#plan-sheet").count() == 1
        assert page.page_errors == []
        browser.close()


def test_charts_saved_for_offline_open_with_no_network(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 360, "height": 740}, has_touch=True, is_mobile=True)
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        page.page_errors = []
        page.on("pageerror", lambda error: page.page_errors.append(str(error)))
        page.goto(base + "index.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.tap("#picker-toggle-button")
        page.wait_for_function("document.querySelectorAll('#offline-list li').length > 5")
        assert "not saved" in page.text_content("#offline-list")
        page.tap("#offline-all-button")
        page.wait_for_function("document.querySelector('#offline-status').textContent.indexOf('Everything is saved') === 0", timeout=240000)
        page.wait_for_function("document.querySelector('#offline-list').textContent.indexOf('not saved') === -1")
        ctx.set_offline(True)
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_selector("#chart-holder svg", state="attached")
        page.evaluate("DeadReckoningApp.withPacks(['practice'], () => DeadReckoningApp.send({action: 'practice', difficulty: 1, seed: 5}))")     # a lazy pack, offline
        page.wait_for_function("DeadReckoningApp.view().chart.practice")
        assert page.page_errors == []
        browser.close()
