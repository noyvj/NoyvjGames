"""The phone layout's touch features in a real browser (R4-COMO-1 to 10). Skips without playwright."""

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from pointer_helpers import fits, open_page  # noqa: E402


def phone(p, base, width=360, height=740, storage=None):
    """A returning player by default; pass storage={} for a first visit."""
    seen = {"continuum-first-run": "done"} if storage is None else storage
    return open_page(p, base, "index.html", width, height, touch=True, storage=seen)


def test_four_tabs_fit_320px_and_show_their_own_section(base):
    with sync_playwright() as p:
        browser, page = phone(p, base, width=320, height=700)
        assert page.locator("#cx-tabbar [role=tab]").count() == 4
        for tab, section, hidden in (("research", "#research", "#log"), ("lookback", "#revisit", "#research"),
                                     ("log", "#log", "#revisit"), ("city", "#work", "#research")):
            page.click(f"#cx-tab-{tab}")
            assert page.locator(section).is_visible() and page.locator(hidden).is_hidden(), tab
            assert page.get_attribute(f"#cx-tab-{tab}", "aria-selected") == "true"
            assert fits(page), tab
        page.focus("#cx-tab-city")
        page.keyboard.press("ArrowRight")
        assert page.locator("#research").is_visible()
        page.set_viewport_size({"width": 1280, "height": 800})
        page.wait_for_timeout(300)
        assert page.locator("#cx-tabbar").is_hidden() and page.locator("#log").is_visible()
        assert page.errors == []
        browser.close()


def scene_or_skip(page):
    page.wait_for_timeout(600)
    if not page.evaluate("() => !!(window.ContinuumScene && window.ContinuumScene.is3dVisible())"):
        pytest.skip("no WebGL here")
    page.wait_for_selector("#cx-scenebar:visible")


def station_point(page, station_id):
    return page.evaluate("""(id) => {
        const row = JSON.parse(pyodide.globals.get('inspect_station_list')()).find((r) => r.id === id);
        const at = window.ContinuumScene.project(row.x, 0.3, row.z);
        const box = document.querySelector('#visual3d-container canvas').getBoundingClientRect();
        return { x: box.left + box.width * at.left / 100, y: box.top + box.height * at.top / 100 };
    }""", station_id)


def pinch(page, x, y, start, end):
    session = page.context.new_cdp_session(page)
    def send(kind, gap):
        points = [] if kind == "touchEnd" else [{"x": x - gap, "y": y, "id": 1}, {"x": x + gap, "y": y, "id": 2}]
        session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})
    send("touchStart", start)
    for step in range(1, 9):
        send("touchMove", start + (end - start) * step / 8)
    send("touchEnd", end)


def test_full_screen_scene_tap_opens_the_sheet_and_pinch_zooms(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        scene_or_skip(page)
        box = page.locator("#visual3d-container").bounding_box()
        assert box["width"] >= 355 and box["height"] > 420
        assert fits(page)
        point = station_point(page, "shelter")
        page.touchscreen.tap(point["x"], point["y"])
        page.wait_for_selector("#cx-sheet:visible")
        assert "Shelter" in page.inner_text("#cx-sheet")
        page.evaluate("() => pyodide.runPython('import continuum_runstate as r; r.state.resources[\"materials\"] = 100')")
        page.evaluate("() => window.continuumAfterRender()")
        page.wait_for_timeout(100)
        built = page.evaluate("() => pyodide.runPython('import continuum_runstate as r; r.state.buildings[\"shelter\"]')")
        page.locator("#cx-sheet").get_by_role("button", name="Build (12)").click()
        assert page.evaluate("() => pyodide.runPython('import continuum_runstate as r; r.state.buildings[\"shelter\"]')") == built + 1
        page.click(".cx-sheet-grip")
        assert page.locator("#cx-sheet").bounding_box()["height"] > 500
        page.keyboard.press("Escape")
        assert page.locator("#cx-sheet").is_hidden()
        page.click("#cx-scene-list")
        page.locator(".cx-sheet-item", has_text="Foragers").click()
        assert "Assign worker" in page.inner_text("#cx-sheet")
        page.click("#cx-sheet-close")
        state = "() => window.ContinuumScene.cameraState()"
        before = page.evaluate(state)["distance"]
        pinch(page, 180, 300, 40, 120)
        assert page.evaluate(state)["distance"] < before - 0.5
        assert page.locator("#cx-sheet").is_hidden()
        page.click("#cx-scene-town")
        assert page.locator("#work").is_visible() and page.locator("#cx-scene-toggle").is_visible()
        page.click("#cx-scene-toggle")
        page.wait_for_selector("#cx-scenebar:visible")
        page.click("#cx-tab-research")
        assert page.locator("#research").is_visible() and page.locator("#visual-stage").is_hidden()
        assert page.errors == []
        browser.close()


def test_view_buttons_and_my_last_view(base):
    with sync_playwright() as p:
        browser, page = phone(p, base, width=320, height=640)
        scene_or_skip(page)
        state = "() => window.ContinuumScene.cameraState()"
        buttons = page.locator("#cx-views .cx-view")
        assert buttons.count() == 5 and buttons.nth(0).bounding_box()["height"] >= 55
        assert page.locator("#cx-view-mine").is_disabled()
        page.click("#cx-views [data-view=aerial]")
        aerial = page.evaluate(state)
        page.mouse.move(160, 250)
        page.mouse.down()
        page.mouse.move(230, 270, steps=4)
        page.mouse.up()
        page.wait_for_timeout(100)
        mine = page.evaluate(state)
        assert mine["yaw"] != aerial["yaw"]
        page.click("#cx-views [data-view=closeup]")
        page.click("#cx-view-mine")
        assert page.evaluate(state) == pytest.approx(mine)
        assert fits(page) and page.errors == []
        browser.close()


def test_era_cards_open_a_snapshot_and_show_what_is_ahead(base):
    with sync_playwright() as p:
        browser, page = phone(p, base, width=320, height=640)
        page.evaluate("() => pyodide.runPython('import continuum_runstate as r; r.campaign.advance_to_era(\"agrarian\"); "
                      "r.state = r.campaign.state; r.tree = r.campaign.tree')")
        page.evaluate("() => pyodide.globals.get('render')()")
        page.click("#cx-tab-lookback")
        cards = page.locator(".cx-era")
        assert cards.count() == 8
        assert "Tap to open" in cards.nth(0).inner_text() and "You are here" in cards.nth(1).inner_text()
        assert "Not reached yet" in cards.nth(2).inner_text()
        assert page.locator("#revisit-era-list").is_hidden()
        page.click("text=Later ›")
        page.wait_for_timeout(400)
        assert page.evaluate("() => document.querySelector('.cx-era-rail').scrollLeft") > 0
        cards.nth(0).click()
        page.wait_for_timeout(500)
        assert page.evaluate("() => pyodide.runPython('import continuum_runstate as r; r.campaign.revisiting')") == "tribal"
        assert page.get_attribute("#cx-tab-city", "aria-selected") == "true"
        assert fits(page) and page.errors == []
        browser.close()


def test_pull_down_only_arms_and_the_tick_advances_one_season(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        scene_or_skip(page)
        season = "() => pyodide.runPython('import continuum_runstate as r; r.state.season')"
        box = page.locator("#cx-pull-grip").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x, y + 30, steps=3)
        page.mouse.up()
        assert page.locator("#cx-pull-confirm").is_hidden(), "a short pull does nothing"
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x, y + 80, steps=5)
        page.mouse.up()
        assert page.locator("#cx-pull-confirm").is_visible()
        assert page.evaluate(season) == 1, "a pull alone never advances"
        page.click("#cx-pull-yes")
        assert page.evaluate(season) == 2
        page.click("#cx-pull-grip")  # the tap alternative
        assert page.locator("#cx-pull-confirm").is_visible()
        page.keyboard.press("Escape")
        assert page.locator("#cx-pull-confirm").is_hidden() and page.evaluate(season) == 2
        assert page.errors == []
        browser.close()


def test_half_asleep_mode_offers_one_action_and_next_season(base):
    with sync_playwright() as p:
        browser, page = phone(p, base, width=320, height=640)
        scene_or_skip(page)
        season = "() => pyodide.runPython('import continuum_runstate as r; r.state.season')"
        idle = "() => pyodide.runPython('import continuum_runstate as r; r.state.idle_workers()')"
        page.click("#cx-sleep-toggle")
        assert page.locator("#cx-sleep").is_visible()
        before = page.evaluate(idle)
        assert before > 0
        page.click("#cx-sleep-act")
        assert page.evaluate(idle) == before - 1
        page.click("#cx-sleep-next")
        assert page.evaluate(season) == 2
        assert fits(page)
        page.keyboard.press("Escape")
        assert page.locator("#cx-sleep").is_hidden() and page.errors == []
        browser.close()


def test_frame_rate_and_pixel_density_can_be_capped_in_settings(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        scene_or_skip(page)
        page.click("#cx-scene-town")
        page.click("#settings-toggle-button")
        page.select_option("#quality-ratio-select", "1")
        assert page.evaluate("() => window.ContinuumVisual.pixelRatio()") == 1
        page.select_option("#quality-fps-select", "30")
        stored = page.evaluate("() => JSON.parse(localStorage.getItem('continuum-render-v1'))")
        assert stored["fps"] == 30 and stored["ratio"] == 1
        assert fits(page) and page.errors == []
        browser.close()


def test_first_run_picker_sets_text_size_and_detail_once(base):
    with sync_playwright() as p:
        browser, page = phone(p, base, width=320, height=640, storage={})
        page.wait_for_selector("#cx-firstrun:visible")
        assert page.evaluate("() => JSON.stringify(window.ContinuumQuality.get())") == (
            '{"fps":45,"ratio":1.5,"lowPower":false,"detail":"standard"}')
        page.check("#cx-firstrun input[name=cx-text][value=large]")
        page.check("#cx-firstrun input[name=cx-detail][value=small]")
        assert page.evaluate("() => localStorage.getItem('continuum-text-scale')") == "1.2"
        assert page.evaluate("() => window.ContinuumQuality.get().ratio") == 1
        assert fits(page)
        page.click("#cx-firstrun .cx-firstrun-done")
        assert page.locator("#cx-firstrun").count() == 0
        page.reload()
        page.wait_for_function("() => !!window.ContinuumUI && !!window.pyodide", timeout=90000)
        page.wait_for_timeout(1500)
        assert page.locator("#cx-firstrun").count() == 0 and page.errors == []
        browser.close()


def test_a_returning_player_is_not_asked(base):
    with sync_playwright() as p:
        browser, page = phone(p, base, storage={"last-played:continuum": "1"})
        assert page.locator("#cx-firstrun").count() == 0
        browser.close()


def test_low_power_flat_map_replaces_3d_and_uses_the_same_sheet(base):
    with sync_playwright() as p:
        browser, page = phone(p, base, width=320, height=640, storage={
            "continuum-first-run": "done", "continuum-render-v1": '{"lowPower": true}'})
        page.wait_for_selector("#cx-flatmap:visible")
        assert page.evaluate("() => window.ContinuumScene.ready()") is False, "the 3D engine is not started"
        assert page.locator("#cx-views").is_hidden() and page.locator("#visual3d-container").is_hidden()
        assert page.locator(".cx-station").count() == 7
        page.locator(".cx-station[data-station=shelter] circle").first.click()
        assert "Shelter" in page.inner_text("#cx-sheet")
        page.keyboard.press("Escape")
        page.focus(".cx-station[data-station=foragers]")
        page.keyboard.press("Enter")
        assert "Foragers" in page.inner_text("#cx-sheet")
        page.click("#cx-sheet-close")
        assert fits(page)
        page.click("#cx-scene-town")
        page.click("#settings-toggle-button")
        page.uncheck("#low-power-checkbox")
        page.wait_for_function("() => window.ContinuumScene.ready()", timeout=30000)
        page.wait_for_timeout(400)
        assert page.locator("#cx-flatmap").is_hidden()
        assert page.errors == []
        browser.close()
