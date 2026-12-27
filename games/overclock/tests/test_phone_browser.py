"""The phone layout: touch swaps, the portrait fight screen, the sheet, lock-in, the slide control and the settings."""

from browser_helpers import READY, open_game
from playwright.sync_api import sync_playwright


def open_phone(p, base, width=390, height=844):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=True, is_mobile=True, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    ctx.add_init_script("window.__buzz = []; navigator.vibrate = function (pattern) { window.__buzz.push(pattern); return true; };")
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def engage(page):
    page.tap('[data-sector="s01"]')
    page.tap("#engage-button")


def centre(page, selector):
    box = page.locator(selector).bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def touch(page, points, hold=0):
    """A finger that goes down at the first point, moves through the rest and lifts (optionally after holding still)."""
    client = page.context.new_cdp_session(page)
    x, y = points[0]
    client.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    if hold:
        page.wait_for_timeout(hold)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        for step in range(1, 9):
            client.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": ax + (bx - ax) * step / 8, "y": ay + (by - ay) * step / 8}]})
    client.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(100)


def ring(page):
    return page.evaluate("[...document.querySelectorAll('#ring .slot')].map(s => s.dataset.module)")


def test_swap_by_tapping_or_by_dragging(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        try:
            engage(page)
            page.tap('#ring [data-slot="0"]')
            page.tap('#ring [data-slot="1"]')
            assert ring(page)[:2] == ["shield", "laser"]
            page.locator("#ring").scroll_into_view_if_needed()
            touch(page, [centre(page, '#ring [data-slot="0"]'), centre(page, '#ring [data-slot="1"]')])
            assert ring(page)[:2] == ["laser", "shield"]
            assert page.page_errors == []
        finally:
            browser.close()


def test_a_fight_fits_one_portrait_screen(base):
    with sync_playwright() as p:
        for width, height in ((390, 844), (375, 667)):
            browser, page = open_phone(p, base, width, height)
            try:
                engage(page)
                page.wait_for_selector(".noyvj-pw-goals", state="attached", timeout=30000)   # the shared goals box loads late
                page.wait_for_timeout(300)
                mission = page.locator("#mission-panel").bounding_box()
                box = page.locator("#ring").bounding_box()
                dock = page.locator("#action-main").bounding_box()
                intents = page.locator("#intents").bounding_box()
                assert mission["y"] >= 0 and intents["y"] + intents["height"] <= box["y"]
                assert box["y"] + box["height"] <= dock["y"] + 2, (width, box, dock)
                assert box["width"] >= (340 if height > 800 else 260)
                assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0
                assert page.page_errors == []
            finally:
                browser.close()


def test_intents_are_a_swipeable_row_that_opens_into_a_damage_preview(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        try:
            page.evaluate("window.NoyvjDifficulty.set('overclock', 'easy')")
            engage(page)
            assert page.locator("#intents [data-intent]").count() == 5
            assert page.evaluate("(() => { const l = document.querySelector('#intents'); return l.scrollWidth > l.clientWidth; })()")
            assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0
            page.tap('#intents [data-intent="0"]')
            assert "This turn" in page.inner_text("#intent-preview") and "Hull 40 to 36." in page.inner_text("#intent-preview")
            page.tap("#intent-preview .intent-close")
            assert not page.is_visible("#intent-preview")
            assert page.page_errors == []
        finally:
            browser.close()


def test_heat_is_a_thick_bar_down_the_screen_edge(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        try:
            engage(page)
            page.wait_for_timeout(300)
            bar = page.locator("#heat-gauge").bounding_box()
            dock = page.locator("#action-main").bounding_box()
            assert bar["x"] + bar["width"] >= 385 and bar["width"] >= 16 and bar["height"] > 500
            assert bar["y"] + bar["height"] <= dock["y"]
            assert page.evaluate("getComputedStyle(document.querySelector('#heat-gauge')).pointerEvents") == "none"
            assert page.page_errors == []
        finally:
            browser.close()


def test_a_long_press_or_a_button_opens_the_module_card(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        try:
            engage(page)
            page.wait_for_timeout(300)
            before = ring(page)
            touch(page, [centre(page, '#ring [data-slot="4"]')], hold=700)
            assert page.is_visible("#card-sheet") and "Slot 5: Coolant" in page.inner_text("#sheet-body")
            assert ring(page) == before and page.locator("#ring .slot[aria-pressed='true']").count() == 0
            page.tap("#sheet-close")
            assert not page.is_visible("#card-sheet")
            page.tap('#ring [data-slot="1"]')
            page.locator("#card-button").scroll_into_view_if_needed()
            page.tap("#card-button")
            assert "Slot 2: Shield" in page.inner_text("#sheet-body")
            page.keyboard.press("Escape")
            assert not page.is_visible("#card-sheet")
            assert page.page_errors == []
        finally:
            browser.close()


def test_swaps_wait_for_lock_in_and_can_be_undone(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        try:
            engage(page)
            start = ring(page)
            page.tap('#ring [data-slot="0"]')
            page.tap('#ring [data-slot="1"]')
            assert page.is_visible("#lockin-bar") and "1 swap waiting" in page.inner_text("#lockin-text")
            page.tap("#fire-button", force=True)
            assert "Turns 0" in page.inner_text("#status-line")
            page.tap("#undo-swap-button")
            assert ring(page) == start and not page.is_visible("#lockin-bar")
            page.tap('#ring [data-slot="0"]')
            page.tap('#ring [data-slot="1"]')
            page.tap("#lock-button")
            assert not page.is_visible("#lockin-bar")
            page.tap("#fire-button")
            assert "Turns 1" in page.inner_text("#status-line")
            assert page.page_errors == []
        finally:
            browser.close()


def test_overclock_needs_a_slide_or_two_presses(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        try:
            engage(page)
            page.wait_for_timeout(300)
            armed = lambda: page.get_attribute("#overclock-button", "aria-pressed") == "true"
            assert not page.is_visible("#overclock-button")
            x, y = centre(page, "#slide-knob")
            touch(page, [(x, y), (x + 60, y)])                               # a short push is not enough
            assert not armed()
            page.tap("#slide-knob")
            assert page.is_visible("#slide-yes") and not armed()
            page.tap("#slide-no")
            x, y = centre(page, "#slide-knob")
            track = page.locator("#slide-track").bounding_box()
            touch(page, [(x, y), (track["x"] + track["width"] - 5, y)])
            assert armed() and page.is_visible("#slide-armed") and "Hits 10" in page.inner_text("#forecast")
            page.tap("#slide-off")
            assert not armed()
            page.focus("#slide-knob")
            page.keyboard.press("End")
            assert armed()
            assert "Turns 0" in page.inner_text("#status-line")
            assert page.page_errors == []
        finally:
            browser.close()


def test_firing_thumps_and_heat_buzzes_longer(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        try:
            engage(page)
            page.tap("#fire-button")
            assert page.evaluate("window.__buzz") == [[35]]
            page.evaluate("window.OverclockApp.toggleOverclock()")
            page.tap("#fire-button")
            hot = page.evaluate("window.__buzz[1]")
            assert hot[0] == 35 and len(hot) > 1
            assert page.evaluate("window.OverclockApp.heatBuzz(true, 10, false).length > window.OverclockApp.heatBuzz(true, 3, false).length")
            page.tap("#settings-toggle-button")
            page.uncheck("#haptics-checkbox")
            page.evaluate("window.__buzz.length = 0")
            page.tap("#fire-button")
            assert page.evaluate("window.__buzz") == []
            assert page.page_errors == []
        finally:
            browser.close()


def test_fast_fights_skip_animation_and_show_one_line_of_results(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        try:
            page.tap("#settings-toggle-button")
            page.check("#fast-fights-checkbox")
            page.tap("#settings-toggle-button")
            engage(page)
            page.tap("#fire-button")
            assert page.inner_text("#fast-result") == "Turn 1: hit 5, took 6, heat 0."
            assert not page.is_visible("#log-panel")
            assert page.evaluate("getComputedStyle(document.querySelector('#ring .slot')).animationName") == "none"
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_dim_cockpit_darkens_the_screen_and_grows_the_modules_without_overlap(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, 320, 640)
        try:
            page.evaluate("""() => { const h = window.pyodide.globals.get('handle');
                window.pyodide.runPython("GAME.progress.medals = {s['id']: ['clear','quick','cool'] for s in CONTENT.sector_rows}");
                for (const n of ['skiff','heron']) h(JSON.stringify({action:'buy', node:n}));
                h(JSON.stringify({action:'ship', ship:'heron'})); window.overclockRefresh(); }""")
            page.tap("#settings-toggle-button")
            engage_size = "document.querySelector('#ring .slot').getBoundingClientRect().width"
            page.check("#cockpit-checkbox")
            page.tap("#settings-toggle-button")
            engage(page)
            page.wait_for_timeout(300)
            big = page.evaluate(engage_size)
            boxes = [page.locator('#ring [data-slot="%d"]' % i).bounding_box() for i in range(8)]
            for i, a in enumerate(boxes):
                for b in boxes[i + 1:]:
                    assert a["x"] + a["width"] <= b["x"] + 1 or b["x"] + b["width"] <= a["x"] + 1 or \
                        a["y"] + a["height"] <= b["y"] + 1 or b["y"] + b["height"] <= a["y"] + 1, ("slots overlap", a, b)
            assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0
            assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(5, 4, 9)"
            page.evaluate("document.querySelector('#cockpit-checkbox').click()")
            assert page.evaluate(engage_size) < big
            assert page.page_errors == []
        finally:
            browser.close()
