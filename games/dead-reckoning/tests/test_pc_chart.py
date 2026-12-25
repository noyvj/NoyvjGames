"""The Desktop page's chart tools (R4-DEPC-2 onward), driven in a real browser."""
import pytest
from browser_helpers import READY, open_game  # noqa: F401  (the `base` fixture comes from conftest.py)

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_pc(p, base):
    browser, page = open_game(p, base)
    page.goto(base + "pc.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_selector("#chart-holder svg", state="attached")
    return browser, page


def test_wheel_zooms_drag_pans_and_c_recentres(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        view_box = lambda: page.get_attribute("#dr-chart", "viewBox")
        whole = view_box()
        box = page.locator("#chart-holder").bounding_box()
        mx, my = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(mx, my)
        page.mouse.wheel(0, -400)
        page.wait_for_function("document.querySelector('#chart-holder').classList.contains('zoomed')")
        zoomed = view_box()
        assert zoomed != whole
        assert "nm" in page.text_content(".view-scale")
        page.mouse.down()
        page.mouse.move(mx + 90, my + 30, steps=5)
        page.mouse.up()
        assert view_box() != zoomed
        assert page.text_content("#ruler-readout") == "No point marked."      # a drag is not a click
        page.keyboard.press("c")
        assert view_box() == whole
        page.click("#chart-tools [data-view=in]")
        assert view_box() != whole
        page.focus("#chart-holder")
        page.keyboard.press("Home")
        assert view_box() == whole
        assert page.page_errors == []
        browser.close()


def test_hovering_reads_the_position_and_the_charted_stream(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.evaluate("DeadReckoningApp.send({action: 'start', chart_id: 'open-03'})")
        page.wait_for_function("DeadReckoningApp.view().chart.id === 'open-03'")
        zone = page.evaluate("DeadReckoningApp.view().sea.zones[0]")
        at = page.evaluate("""([z]) => {
            const f = DeadReckoningApp.view().frame, s = document.querySelector('#dr-chart');
            const x = (z.rect[0] + z.rect[2]) / 2, y = (z.rect[1] + z.rect[3]) / 2;
            const p = s.createSVGPoint(); p.x = f.left + x * f.s; p.y = f.top + (f.size - y) * f.s;
            const q = p.matrixTransform(s.getScreenCTM()); return [q.x, q.y];
        }""", [zone])
        page.mouse.move(*at)
        page.wait_for_function("document.querySelector('#hover-readout').textContent.indexOf('Cursor:') === 0")
        text = page.text_content("#hover-readout")
        assert zone["name"] in text and "east" in text and "kn" in text
        assert "true_set" not in str(page.evaluate("DeadReckoningApp.view().sea"))
        assert page.page_errors == []
        browser.close()


def test_the_chart_menu_drops_marks_measures_and_adds_a_waypoint(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        box = page.locator("#chart-holder").bounding_box()
        mx, my = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.click(mx, my, button="right")
        page.click("#chart-menu >> text=Drop a fix mark")
        assert page.locator(".dr-pencil-cross").count() == 1
        page.mouse.click(mx, my, button="right")
        page.click("#chart-menu >> text=Measure from the ship")
        assert "nm on" in page.text_content("#measure-readout")
        page.mouse.click(mx + 20, my, button="right")
        page.click("#chart-menu >> text=Add a waypoint")
        assert page.text_content("#total-legs") == "1"
        # the keyboard way in: the button, arrows and Escape
        page.click("#chart-menu-button")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Escape")
        assert page.locator("#chart-menu").count() == 0
        assert page.evaluate("document.activeElement.id") == "chart-menu-button"
        page.click("#clear-marks-button")
        assert page.locator(".dr-pencil-cross").count() == 0
        assert page.page_errors == []
        browser.close()


def test_layers_hide_parts_of_the_picture_and_are_remembered(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#layers-box summary")
        page.uncheck("#layers-box input[data-layer=grid]")
        assert page.eval_on_selector("#chart-holder .dr-grid", "n => getComputedStyle(n).display") == "none"
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_selector("#chart-holder svg", state="attached")
        assert not page.is_checked("#layers-box input[data-layer=grid]")
        assert page.eval_on_selector("#chart-holder .dr-grid", "n => getComputedStyle(n).display") == "none"
        assert page.page_errors == []
        browser.close()


def test_the_plan_table_redraws_the_chart_as_you_type(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#plan-table-button")
        page.click("#plan-table-add")
        assert page.evaluate("document.activeElement.id") == "cell-0-heading"
        before = page.get_attribute(".dr-est-track", "points")
        page.keyboard.type("090")
        page.wait_for_function("DeadReckoningApp.view().legs[0].heading === 90")
        assert page.get_attribute(".dr-est-track", "points") != before
        assert page.evaluate("document.activeElement.id") == "cell-0-heading"      # redrawing never steals the cell
        page.keyboard.press("Tab")
        page.keyboard.type("6")
        page.keyboard.press("Tab")
        page.keyboard.type("2")
        page.keyboard.press("Enter")
        page.wait_for_function("DeadReckoningApp.view().legs.length === 2")
        assert page.evaluate("document.activeElement.id") == "cell-1-hours"
        leg = page.evaluate("DeadReckoningApp.view().legs[0]")
        assert (leg["heading"], leg["speed"], leg["hours"]) == (90, 6, 2)
        page.click("#plan-table-button")
        assert page.locator("#legs-list > li.leg").count() == 2
        assert page.page_errors == []
        browser.close()


def test_the_tide_table_docks_beside_the_chart_and_marks_the_legs_hour(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#tide-dock-button")
        assert "No tidal stream" in page.text_content("#tide-dock-body")
        # practice level 4, seed 1, has a tidal stream (the tide chapter is locked for a new player)
        page.evaluate("DeadReckoningApp.withPacks(['practice'], () => DeadReckoningApp.send({action: 'practice', difficulty: 4, seed: 1}))")
        page.wait_for_function("DeadReckoningApp.view().sea.zones.some(z => z.rows)")
        page.click("#add-leg-button")
        assert page.locator("#tide-dock tr.now").count() >= 1
        assert "leg 1" in page.text_content("#tide-dock tr.now")
        dock, chart = page.locator("#tide-dock").bounding_box(), page.locator("#chart-holder").bounding_box()
        assert chart["x"] + chart["width"] <= dock["x"] + 1
        page.click("#tide-dock-close")
        assert page.is_hidden("#tide-dock")
        assert page.page_errors == []
        browser.close()


def test_plan_files_keep_a_track_and_open_it_again(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#add-leg-button")
        page.click("#add-leg-button")
        legs = page.evaluate("DeadReckoningApp.view().legs")
        page.evaluate("document.getElementById('files-toggle-button').click()")       # the Desktop shell moves it into an icon
        page.click("[aria-label='Save the plan into file 1']")
        assert page.locator(".file-thumb polyline").count() == 1
        assert "First Light" in page.text_content("#files-list")
        page.evaluate("DeadReckoningApp.send({action: 'clear'})")
        page.evaluate("DeadReckoningApp.send({action: 'start', chart_id: 'open-02'})")
        page.click("[aria-label^='Open File 1']")
        page.wait_for_function("DeadReckoningApp.view().chart.id === 'open-01' && DeadReckoningApp.view().legs.length === 2")
        assert page.evaluate("DeadReckoningApp.view().legs") == legs
        assert page.is_hidden("#files-panel")
        assert page.page_errors == []
        browser.close()
