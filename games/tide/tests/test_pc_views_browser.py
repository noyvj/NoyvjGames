"""The Desktop page's R4-TIPC views in a real browser (pc.html)."""
import pytest
from browser_helpers import READY

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_pc(p, base, width=1280, height=800):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "pc.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_function("window.TideViews && window.TideViews.data")
    return browser, page


def test_the_harbour_map_places_with_a_click_and_with_the_keyboard(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#coastline-tile-2-3")  # Look spends nothing
        assert page.evaluate("window.TideViews.data.owned") == 0
        page.click("#tide-tool-wall")
        page.click("#coastline-tile-2-3")
        assert page.evaluate("window.TideViews.data.units") == [[3, "wall"]]
        page.hover("#coastline-tile-1-5")
        assert "Stretch F" in page.inner_text("#tide-map-info")
        page.click("#tide-tool-wetland")
        page.focus("#tide-stretch-0")
        page.keyboard.press("Enter")
        assert page.evaluate("window.TideViews.data.units") == [[3, "wall"], [0, "wetland"]]
        assert page.locator(".tide-unit").count() == 2
        assert page.page_errors == []
        browser.close()


def test_the_coast_has_a_right_click_menu_and_a_button_for_it(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#coastline-tile-3-4", button="right")
        assert page.is_visible("#tide-map-menu")
        assert page.locator("#tide-map-menu [role=menuitem]").all_inner_texts()[:2] == ["🧱 Build seawall", "🌾 Restore wetland"]
        page.click("#tide-menu-wetland")
        assert page.evaluate("window.TideViews.data.units") == [[4, "wetland"]]
        page.click("#tide-actions")
        page.keyboard.press("Escape")
        assert not page.is_visible("#tide-map-menu")
        assert not page.is_visible("#pc-menu-panel")  # the same Escape does not open the game Menu
        funds = page.evaluate("window.TideViews.data.funds")
        page.click("#coastline-tile-3-1", button="right")
        page.click("#tide-menu-plan")
        assert page.input_value("#planner-s1-adaptation") == "1"
        assert page.evaluate("window.TideViews.data.funds") == funds
        assert page.page_errors == []
        browser.close()


def test_middle_click_and_p_flip_between_previews_without_spending(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        ghost = "document.querySelector('.tide-ghost-unit').getAttribute('data-ghost')"
        page.click("#coastline-tile-2-2", button="middle")
        assert page.evaluate(ghost) == "🧱"
        page.click("#coastline-tile-2-2", button="middle")
        assert page.evaluate(ghost) == "🌾"
        page.focus("#tide-stretch-2")
        page.keyboard.press("p")
        assert page.evaluate(ghost) == "🧱"
        assert page.evaluate("window.TideViews.data.owned") == 0
        assert "Preview only" in page.inner_text("#tide-map-info")
        assert page.page_errors == []
        browser.close()


def test_graph_crosshair_names_the_season_value_and_choices(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#tide-tool-wall")
        page.click("#coastline-tile-0-0")
        for _ in range(3):
            page.click("#advance-season-button")
        page.click("#tide-open-graphs")
        for kind, word in (("sea", "sea level"), ("acidity", "acidity")):
            page.focus(f"#tide-graph-{kind} svg")
            page.keyboard.press("Home")
            text = page.inner_text(f"#tide-graph-{kind} .graph-readout")
            assert text.startswith("Season 1:") and word in text and "bought 1 Adaptation" in text, text
        page.hover("#tide-graph-sea svg")
        assert "Season" in page.inner_text("#tide-graph-sea .graph-readout")
        assert page.page_errors == []
        browser.close()


def test_a_pinned_graph_floats_updates_moves_and_survives_a_reload(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        for _ in range(2):
            page.click("#advance-season-button")
        page.click("#tide-open-graphs")
        page.click("#tide-pin-sea")
        page.keyboard.press("Escape")  # closes the graphs window; the pin stays
        assert page.is_visible("#tide-float-sea") and page.locator("#tide-float-sea svg").count() == 1
        before = page.inner_html("#tide-float-sea .tide-float-body")
        page.click("#advance-season-button")
        page.wait_for_function("html => document.querySelector('#tide-float-sea .tide-float-body').innerHTML !== html", arg=before)
        x = page.evaluate("document.querySelector('#tide-float-sea').offsetLeft")
        page.focus("#tide-float-sea .tide-float-bar")
        page.keyboard.press("ArrowRight")
        assert page.evaluate("document.querySelector('#tide-float-sea').offsetLeft") == x + 16
        page.reload()
        page.wait_for_selector("#tide-float-sea", timeout=90000)
        page.focus("#tide-float-sea .tide-float-close")
        page.keyboard.press("Escape")
        assert page.locator("#tide-float-sea").count() == 0
        assert not page.is_visible("#pc-menu-panel")
        assert page.page_errors == []
        browser.close()


def test_the_wipe_compares_then_and_now_by_drag_or_keyboard(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        for _ in range(5):
            page.click("#advance-season-button")
        page.click("#tide-open-wipe")
        assert "Season 1, 6 rows dry" in page.inner_text("#tide-wipe-text")
        assert "The sea has taken 1 row." in page.inner_text("#tide-wipe-text")
        box = page.locator("#tide-wipe-stage").bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + 30)
        page.mouse.down()
        page.mouse.move(box["x"] + box["width"] * 0.8, box["y"] + 30)
        page.mouse.up()
        assert 78 <= int(page.input_value("#tide-wipe-slider")) <= 82
        page.focus("#tide-wipe-slider")
        page.keyboard.press("Home")
        assert page.input_value("#tide-wipe-slider") == "0"
        page.select_option("#tide-wipe-season", "5")
        assert page.page_errors == []
        browser.close()


def test_a_filmstrip_frame_shows_that_season_read_only(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        for _ in range(4):
            page.click("#advance-season-button")
        assert page.locator(".tide-frame").count() == 5
        page.click(".tide-frame[data-season='2']")
        assert page.evaluate("window.TideViews.data.scrubbed") == 2
        page.keyboard.press("ArrowRight")
        assert page.evaluate("window.TideViews.data.scrubbed") == 3
        page.keyboard.press("End")
        assert page.evaluate("window.TideViews.data.scrubbed") is None
        assert page.evaluate("window.TideViews.data.season") == 5
        assert page.page_errors == []
        browser.close()


def test_the_planner_resizes_and_pins_beside_the_harbour(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#pc-menu-button")
        page.click("#planner-toggle-button")
        frame = "document.querySelector('#planner-panel').parentNode"
        width = page.evaluate(frame + ".offsetWidth")
        page.click("#tide-planner-narrower")
        assert page.evaluate(frame + ".offsetWidth") < width
        page.click("#tide-planner-pin")
        assert not page.is_visible("#pc-backdrop")
        # the game stays playable beside it, by key and by click
        page.locator("#planner-panel").click(position={"x": 5, "y": 5})
        page.keyboard.press("a")
        page.wait_for_function("window.TideViews.data.season === 2")
        page.click("#coastline-tile-0-0")
        box = page.evaluate(f"[{frame}.getBoundingClientRect().left, document.querySelector('#pc-stage').getBoundingClientRect().right]")
        assert box[1] <= box[0], box
        docked = page.evaluate(frame + ".offsetWidth")
        page.focus("#tide-planner-grip")
        page.keyboard.press("ArrowLeft")
        assert page.evaluate(frame + ".offsetWidth") == docked + 20
        page.click("#tide-planner-pin")
        assert page.is_visible("#pc-backdrop")
        assert page.page_errors == []
        browser.close()


def test_two_named_plans_compare_in_a_split_view(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#pc-menu-button")
        page.click("#planner-toggle-button")
        page.fill("#planner-s1-adaptation", "2")
        page.fill("#tide-plan-name", "Walls first")
        page.click("#tide-plan-save")
        page.fill("#planner-s1-adaptation", "0")
        page.select_option("#tide-plan-list", "Walls first")
        page.click("#tide-plan-compare")
        assert page.locator("#tide-plan-split .tide-plan-column").count() == 2
        page.click("#tide-plan-load")
        assert page.input_value("#planner-s1-adaptation") == "2"
        page.once("dialog", lambda dialog: dialog.accept())
        page.click("#tide-plan-delete")
        assert page.locator("#tide-plan-list option").count() == 1
        assert page.page_errors == []
        browser.close()


def test_a_wide_screen_keeps_the_ledger_open_at_the_newest_season(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base, width=1600, height=700)
        for _ in range(30):
            page.click("#advance-season-button")
        assert page.is_visible("#tide-ledger-column")
        assert page.locator("#tide-ledger-column tbody tr").count() == 30
        at = "(() => { const s = document.querySelector('.tide-ledger-scroll'); return s.scrollHeight - s.clientHeight - s.scrollTop; })()"
        assert page.evaluate(at) <= 1
        page.set_viewport_size({"width": 1280, "height": 800})
        assert not page.is_visible("#tide-ledger-column")
        page.set_viewport_size({"width": 1600, "height": 700})
        page.click("#tide-ledger-toggle")
        assert not page.is_visible("#tide-ledger-column")
        assert page.page_errors == []
        browser.close()
