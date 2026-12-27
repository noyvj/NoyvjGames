"""QA-2: page bugs found by playing Signal in a browser, Classic (phone) and Desktop."""
import json

import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

CELL = "#board .cell[data-r='{}'][data-c='{}']"
READY = "window.SignalPage && window.SignalPage.engineReady"


def _page(p, base, name="index.html", width=1280, height=900, touch=False):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=touch, is_mobile=touch,
                              service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + name + "#play")
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def _state(page):
    return page.evaluate("[window.SignalPage.view.pings.length, window.SignalPage.view.marks.map(m => m.join(','))]")


def _finger(page, r, c, ms):
    cell = page.locator(CELL.format(r, c))
    cell.evaluate("n => n.scrollIntoView({block: 'center'})")
    box = cell.bounding_box()
    cdp = page.context.new_cdp_session(page)
    point = {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2}
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
    page.wait_for_timeout(ms)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def test_the_long_press_menu_stays_away_on_a_tap_and_its_buttons_work(base):
    with sync_playwright() as p:
        browser, page = _page(p, base, width=360, height=740, touch=True)
        page.tap(CELL.format(3, 3))
        page.wait_for_timeout(700)
        assert not page.locator("#radial-menu").is_visible()
        assert _state(page) == [1, []]
        _finger(page, 4, 4, 700)
        page.wait_for_timeout(200)
        assert page.locator("#radial-menu").is_visible()
        assert _state(page) == [1, []]                      # holding neither pings nor marks by itself
        menu = page.locator("#radial-menu").bounding_box()
        assert menu["x"] >= 0 and menu["x"] + menu["width"] <= 360
        page.tap("#radial-menu button[data-action='mark']")
        assert _state(page) == [1, ["4,4"]]
        assert not page.locator("#radial-menu").is_visible()
        page.tap(CELL.format(5, 5))                          # the next tap is an ordinary one again
        assert _state(page)[0] == 2
        assert page.page_errors == []
        browser.close()


def test_a_listener_run_survives_a_look_at_the_daily_and_offers_no_share(base):
    with sync_playwright() as p:
        browser, page = _page(p, base)
        page.click("#listen-toggle-button")
        page.click("#listen-start-button")
        page.click(CELL.format(3, 3))
        page.click("[data-mode-tab='easy']")
        page.click("[data-mode-tab='practice']")
        assert page.evaluate("window.SignalPage.view.session.seat") == "a" and _state(page)[0] == 1
        page.evaluate("window.SignalPage.act({action: 'give_up'})")
        assert page.locator("#result-panel").is_visible() and not page.locator("#share-button").is_visible()
        assert page.page_errors == []
        browser.close()


def test_opening_another_code_asks_before_dropping_a_half_played_practice(base):
    with sync_playwright() as p:
        browser, page = _page(p, base)
        page.click("[data-mode-tab='practice']")
        page.click(CELL.format(3, 3))
        page.fill("#practice-code", "P-E12345")
        page.click("#practice-load-button")
        assert page.locator("#confirm-dialog-overlay").is_visible()
        assert _state(page)[0] == 1
        assert page.page_errors == []
        browser.close()


def test_a_reload_resumes_practice_and_a_queued_board_is_the_same_board(base):
    with sync_playwright() as p:
        browser, page = _page(p, base)
        page.click("[data-mode-tab='practice']")
        page.click(CELL.format(3, 3))
        code = page.evaluate("window.SignalPage.view.session.code")
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        assert page.evaluate("window.SignalPage.view.session.code") == code and _state(page)[0] == 1
        assert page.page_errors == []
        browser.close()


def test_desktop_preview_ruler_history_and_drag_pan(base):
    with sync_playwright() as p:
        browser, page = _page(p, base, "pc.html", 1440, 900)
        page.wait_for_selector("#move-history", state="attached")
        assert page.locator("#hist-par .hist-bar").count() == 7       # filled from the first load
        page.evaluate("window.SignalPage.act({action: 'practice', mode: 'bigsky'})")
        page.hover(CELL.format(6, 6))
        assert "d0: +6" in page.locator("#hover-preview").inner_text()
        page.click(CELL.format(7, 7))
        page.hover(CELL.format(2, 2))
        page.keyboard.down("Shift")
        assert page.locator("#ruler-label").text_content().startswith("d=10")
        page.keyboard.up("Shift")

        box = page.locator(CELL.format(5, 5)).bounding_box()
        page.mouse.move(box["x"] + 5, box["y"] + 5)
        page.mouse.down()
        page.mouse.move(box["x"] + 45, box["y"] + 35, steps=5)
        page.mouse.up()
        assert _state(page)[0] == 1                                   # dragging the board never pings
        assert "translate(40px, 30px)" in page.eval_on_selector("#board", "n => n.style.transform")

        page.click("#tool-toggle-button")                              # Mark: a drag sweeps markers, the board stays put
        page.wait_for_timeout(1500)                                    # a late shared banner above the board moves it once
        before = page.eval_on_selector("#board", "n => n.style.transform")
        a, b = page.locator(CELL.format(3, 3)).bounding_box(), page.locator(CELL.format(3, 5)).bounding_box()
        page.mouse.move(a["x"] + 5, a["y"] + 5)
        page.mouse.down()
        page.mouse.move(b["x"] + 5, b["y"] + 5, steps=12)
        page.mouse.up()
        assert _state(page)[1] == ["3,3", "3,4", "3,5"]
        assert page.eval_on_selector("#board", "n => n.style.transform") == before
        assert page.page_errors == []
        browser.close()


def test_desktop_hint_panel_sits_in_the_side_column(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.goto(base + "pc.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_selector("#pc-side > #hint-slot", state="attached")
        assert page.page_errors == []
        browser.close()


def test_the_same_code_from_another_seat_asks_and_the_same_code_retyped_does_not(base):
    with sync_playwright() as p:
        browser, page = _page(p, base)
        page.click("#listen-toggle-button")
        page.click("#listen-start-button")
        page.click(CELL.format(3, 3))
        code = page.evaluate("window.SignalPage.view.session.code")
        page.fill("#practice-code", code)                                   # no seat: a different puzzle record
        page.click("#practice-load-button")
        assert page.locator("#confirm-dialog-overlay").is_visible()
        page.keyboard.press("Escape")
        assert page.evaluate("window.SignalPage.view.session.seat") == "a" and _state(page)[0] == 1
        page.click("#practice-new-button")
        page.click("#confirm-dialog-overlay button:has-text('Open the new one')")
        page.click(CELL.format(3, 3))
        code = page.evaluate("window.SignalPage.view.session.code")
        page.fill("#practice-code", code.lower().replace("p-", "p "))        # the engine reads this as the same code
        page.click("#practice-load-button")
        assert not page.locator("#confirm-dialog-overlay").is_visible() and _state(page)[0] == 1
        assert page.page_errors == []
        browser.close()


def test_today_closes_the_practice_tools_so_only_one_tab_is_pressed(base):
    with sync_playwright() as p:
        browser, page = _page(p, base)
        page.click("[data-mode-tab='practice']")
        page.click("#today-button")
        assert not page.locator("#practice-controls").is_visible()
        assert page.locator("[data-mode-tab][aria-pressed='true']").count() == 1
        assert page.page_errors == []
        browser.close()


def test_a_damaged_cached_view_never_stops_the_page(base):
    good = {"board": {"n": 9, "k": 2, "radius": 4, "budget": 8, "top": 5}, "session": {"type": "practice", "mode": "easy"}, "pings": []}
    bad = [dict(good, pings=[None]), dict(good, marks=[None]), dict(good, board={"n": 100000}), dict(good, truth=5), "abc"]
    with sync_playwright() as p:
        browser, page = _page(p, base)
        for view in bad:
            page.evaluate("v => { localStorage.setItem('signal:lastview', v); localStorage.removeItem('signal:state'); }", json.dumps(view))
            page.reload()
            page.wait_for_function(READY, timeout=90000)
            assert page.locator("#board .cell").count() == 81, view
        assert page.page_errors == []
        browser.close()


def test_a_first_visit_offers_no_resume_and_a_phone_wide_desktop_page_still_shows_the_board(base):
    with sync_playwright() as p:
        browser, page = _page(p, base, "pc.html", 360, 740, touch=True)
        assert page.locator(".resume-banner").count() == 0
        assert page.locator("#board").bounding_box()["width"] > 300
        assert page.page_errors == []
        browser.close()
