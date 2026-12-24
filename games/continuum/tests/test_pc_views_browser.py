"""The Desktop page's pointer features in a real browser (R4-COPC-2 to 10). Skips without playwright."""

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from pointer_helpers import fits, open_page  # noqa: E402


def test_hovering_or_focusing_a_building_shows_its_card_and_escape_hides_it(base):
    with sync_playwright() as p:
        browser, page = open_page(p, base)
        page.hover("#hamlet-shelter-main")
        page.wait_for_selector("#cx-building-card:visible")
        text = page.inner_text("#cx-building-card")
        assert "Shelter" in text and "shelter places" in text and "Build one more" in text
        assert page.get_attribute("#hamlet-shelter-main", "aria-describedby") == "cx-building-card"
        page.keyboard.press("Escape")
        assert page.locator("#cx-building-card").is_hidden()
        assert page.locator("#pc-menu-panel").is_hidden()
        page.mouse.move(2, 2)
        page.focus("#hamlet-foragers-main")
        page.wait_for_selector("#cx-building-card:visible")
        assert "foragers working" in page.inner_text("#cx-building-card")
        assert page.errors == []
        browser.close()


def test_right_click_and_menu_key_open_the_building_menu_and_its_actions_work(base):
    with sync_playwright() as p:
        browser, page = open_page(p, base)
        page.evaluate("() => pyodide.runPython('import continuum_runstate as r; r.state.resources[\"materials\"] = 200')")
        built = page.evaluate("() => pyodide.runPython('import continuum_runstate as r; r.state.buildings[\"granary\"]')")
        page.click("#hamlet-granary-main", button="right")
        page.wait_for_selector("#cx-building-menu:visible")
        menu = page.inner_text("#cx-building-menu")
        for label in ("Upgrade", "Show its research", "Look back"):
            assert label in menu
        page.click("#cx-building-menu [role=menuitem] >> nth=0")
        assert page.evaluate("() => pyodide.runPython('import continuum_runstate as r; r.state.buildings[\"granary\"]')") == built + 1
        assert page.locator("#cx-building-menu").is_hidden()
        page.focus("#hamlet-foragers-main")
        page.keyboard.press("Shift+F10")
        page.wait_for_selector("#cx-building-menu:visible")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Escape")
        assert page.locator("#cx-building-menu").is_hidden() and page.locator("#pc-menu-panel").is_hidden()
        page.click("#hamlet-foragers-main", button="right")
        page.get_by_role("menuitem", name="Show its research").click()
        assert "Foraging Lore" in page.inner_text("#cx-research-window")
        page.keyboard.press("Escape")
        assert page.locator("#cx-research-window").is_hidden()
        page.click("#hamlet-foragers-main", button="right")
        page.get_by_role("menuitem", name="Look back").click()
        page.wait_for_timeout(300)
        assert "Look back opens once you have left the Tribal era." in page.inner_text(".cx-toast")
        assert page.errors == []
        browser.close()


def test_wasd_q_e_shift_and_the_scene_edge_move_the_camera(base):
    with sync_playwright() as p:
        browser, page = open_page(p, base)
        if not page.evaluate("() => !!(window.ContinuumScene && window.ContinuumScene.is3dVisible())"):
            pytest.skip("no WebGL here")
        state = "() => window.ContinuumScene.cameraState()"
        for key, field, sign in (("w", "targetZ", -1), ("d", "targetX", 1), ("q", "yaw", 1)):
            page.keyboard.press("1")
            before = page.evaluate(state)
            page.keyboard.down(key)
            page.wait_for_timeout(300)
            page.keyboard.up(key)
            after = page.evaluate(state)
            assert (after[field] - before[field]) * sign > 0.05, (key, before, after)
        page.keyboard.press("1")
        box = page.locator("#visual3d-container").bounding_box()
        page.mouse.move(box["x"] + box["width"] - 6, box["y"] + box["height"] / 2)
        page.wait_for_timeout(700)
        assert page.evaluate(state)["targetX"] > 0.05
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        assert page.evaluate("() => window.ContinuumKeys.keyFor('screensaver')") == "v"
        assert "camera" in page.evaluate("() => window.ContinuumKeys.setKey('pause', 'w').reason")
        assert page.errors == []
        browser.close()


def test_ctrl_k_palette_finds_research_buildings_and_eras(base):
    with sync_playwright() as p:
        browser, page = open_page(p, base)
        page.keyboard.press("Control+k")
        page.wait_for_selector("#cx-palette:visible")
        page.keyboard.type("foraging lore")
        assert "Research" in page.inner_text("#cx-palette-list")
        page.keyboard.press("Enter")
        page.wait_for_selector("#cx-research-window:visible")
        assert "Foraging Lore" in page.inner_text("#cx-research-window")
        page.keyboard.press("Escape")
        page.click("#pc-search-button")
        page.keyboard.type("storage pit")
        page.keyboard.press("Enter")
        assert page.locator("#cx-palette").is_hidden()
        assert page.evaluate("() => document.activeElement.id") == "hamlet-granary-main"
        page.keyboard.press("Control+k")
        page.keyboard.type("space age era")
        page.keyboard.press("Enter")
        assert "Look back opens once you have left" in page.inner_text(".cx-toast")
        page.keyboard.press("Control+k")
        page.keyboard.press("Escape")
        assert page.locator("#cx-palette").is_hidden() and page.locator("#pc-menu-panel").is_hidden()
        assert page.errors == []
        browser.close()


def test_log_dock_filters_entries_and_is_only_offered_on_a_wide_screen(base):
    with sync_playwright() as p:
        browser, page = open_page(p, base)
        assert page.locator("#cx-logdock").is_hidden()
        page.click("#pc-logdock-button")
        page.wait_for_selector("#cx-logdock:visible")
        page.evaluate("() => pyodide.runPython('import continuum_runstate as r; r.state.resources[\"knowledge\"] = 200')")
        page.evaluate("() => { pyodide.globals.get('inspect_study')('foraging_lore'); pyodide.globals.get('on_advance_season')(); }")
        page.wait_for_timeout(300)
        page.get_by_role("button", name="Research", exact=True).click()
        rows = page.locator("#cx-logdock .cx-logrow")
        assert rows.count() >= 1
        assert all("Research" in rows.nth(i).inner_text() for i in range(rows.count()))
        page.get_by_role("button", name="Citizens", exact=True).click()
        assert page.locator("#cx-logdock .cx-logrow--research").count() == 0
        assert fits(page)
        page.set_viewport_size({"width": 900, "height": 700})
        page.wait_for_timeout(300)
        assert page.locator("#cx-logdock").is_hidden() and page.locator("#pc-logdock-button").is_hidden()
        assert page.errors == []
        browser.close()


def test_local_slots_save_load_and_ask_before_overwriting(base):
    with sync_playwright() as p:
        browser, page = open_page(p, base)
        season = "() => pyodide.runPython('import continuum_runstate as r; r.state.season')"
        page.click("#pc-slots-button")
        page.get_by_role("button", name="Save here slot 1").click()
        row = page.locator(".cx-slot").first.inner_text()
        assert "Tribal era" in row and "season 1" in row and "people" in row
        page.keyboard.press("Escape")
        page.evaluate("() => pyodide.globals.get('on_advance_season')()")
        assert page.evaluate(season) == 2
        page.click("#pc-slots-button")
        page.get_by_role("button", name="Overwrite slot 1").click()
        page.keyboard.press("Escape")
        assert page.locator("#cx-slots").is_visible()
        page.get_by_role("button", name="Load slot 1").click()
        page.click("#confirm-dialog-confirm")
        page.wait_for_timeout(400)
        assert page.evaluate(season) == 1 and page.locator("#cx-slots").is_hidden()
        assert page.errors == []
        browser.close()


def test_mission_control_tiles_the_three_views_with_keyboard_and_mouse_dividers(base):
    with sync_playwright() as p:
        browser, page = open_page(p, base)
        page.evaluate("() => pyodide.globals.get('on_advance_season')()")  # the flow diagram needs one season
        page.get_by_role("button", name="Council").click()
        page.wait_for_selector("#cx-mission:visible")
        assert page.locator("#cx-mission .views-dash-section").count() > 1
        assert page.locator("#cx-mission .cx-pane--map svg").count() >= 1
        assert page.locator("#cx-mission .cx-pane--flow svg").count() == 1
        width = "() => document.querySelector('.cx-pane--dash').getBoundingClientRect().width"
        before = page.evaluate(width)
        page.focus(".cx-divider--left")
        page.keyboard.press("ArrowRight")
        assert page.evaluate(width) > before
        bar = page.locator(".cx-divider--top").bounding_box()
        top = "() => document.querySelector('.cx-pane--map').getBoundingClientRect().height"
        before = page.evaluate(top)
        page.mouse.move(bar["x"] + 20, bar["y"] + 3)
        page.mouse.down()
        page.mouse.move(bar["x"] + 20, bar["y"] - 60, steps=4)
        page.mouse.up()
        assert page.evaluate(top) < before
        page.keyboard.press("Escape")
        assert page.locator("#cx-mission").is_hidden()
        assert page.errors == []
        browser.close()


def test_f1_to_f3_switch_between_builder_council_and_archive(base):
    with sync_playwright() as p:
        browser, page = open_page(p, base)
        page.keyboard.press("F2")
        page.wait_for_selector("#cx-mission:visible")
        assert page.get_attribute(".cx-layout-button[data-layout=council]", "aria-pressed") == "true"
        page.keyboard.press("F3")
        page.wait_for_selector("#cx-logdock:visible")
        assert page.locator("#cx-mission").is_hidden()
        assert page.locator("#revisit").is_visible()
        page.keyboard.press("F1")
        page.wait_for_timeout(300)
        assert page.locator("#cx-logdock").is_hidden() and page.locator("#revisit").is_hidden()
        assert page.get_attribute(".cx-layout-button[data-layout=builder]", "aria-pressed") == "true"
        assert fits(page) and page.errors == []
        browser.close()


def test_data_window_sorts_and_copies(base):
    with sync_playwright() as p:
        browser, page = open_page(p, base)
        page.context.grant_permissions(["clipboard-read", "clipboard-write"])
        page.click("#pc-data-button")
        first = "() => document.querySelector('.cx-table tbody tr td').textContent"
        page.get_by_role("button", name="Building", exact=True).click()
        ascending = page.evaluate(first)
        page.get_by_role("button", name="Building ▲").click()
        assert page.evaluate(first) != ascending
        assert page.get_attribute(".cx-table th", "aria-sort") == "descending"
        page.click(".cx-copy")
        page.wait_for_timeout(200)
        copied = page.evaluate("() => navigator.clipboard.readText()")
        assert copied.startswith("Building\tEra\tBuilt") and "Shelter\tTribal" in copied
        page.locator("#cx-data [data-table=research]").click()
        assert "Foraging Lore" in page.inner_text("#cx-data")
        assert page.errors == []
        browser.close()
