"""R4-PBPC-4: the arrangeable stall scene (engine places and the Desktop page)."""
import json

import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

import game


def _ask(**request):
    return json.loads(game.handle(json.dumps(request)))


def _with_a_cat():
    game.stall.__init__()
    game.stall.decor_owned = ["cat_tabby"]
    game.stall.decor_put = {"cat": "cat_tabby"}


def test_an_old_save_uses_the_default_places_and_writes_no_layout_key():
    _with_a_cat()
    assert _ask(action="open")["decor_layout"]["cat"] == [18, 80]
    assert "layout" not in game.stall.to_dict()


def test_a_moved_decoration_is_saved_loaded_and_reset():
    _with_a_cat()
    assert _ask(action="place_decor", slot="cat", x=40, y=55)["decor_layout"]["cat"] == [40, 55]
    saved = game.stall.to_dict()
    assert saved["layout"] == {"cat": [40, 55]}
    game.stall.__init__()
    game.stall.load(saved)
    assert game.stall.layout == {"cat": [40, 55]}
    assert _ask(action="reset_layout")["decor_layout"]["cat"] == [18, 80]


def test_bad_places_are_refused_and_dropped_on_load():
    _with_a_cat()
    for bad in ({"slot": "cat", "x": 101, "y": 1}, {"slot": "cat", "x": "3", "y": 1}, {"slot": "sign", "x": 1, "y": 1}):
        assert _ask(action="place_decor", **bad)["ok"] is False
    game.stall.load({"layout": {"cat": [1], "sign": [5, 500], "nothing": [1, 1]}})
    assert game.stall.layout == {}
    game.stall.__init__()


pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

SEED = """() => { const A = window.PocketBazaarApp; const s = {coins: 500, decor: ['cat_tabby', 'sign_plain'], put: {cat: 'cat_tabby', sign: 'sign_plain'}};
  A.engine.loadState(window.pyodide.toPy(s)); }"""


def _desktop(p, base):
    browser, page = open_game(p, base)
    page.goto(base + "pc.html#play")
    page.wait_for_function("window.PocketBazaarApp && window.PocketBazaarApp.view", timeout=90000)
    page.evaluate(SEED)
    page.wait_for_selector("#pc-scene .slot-cat")
    return browser, page


def _spot(page, slot):
    return page.evaluate("s => window.PocketBazaarApp.view.decor_layout[s]", slot)


def test_decorations_move_by_drag_click_and_keys_on_the_desktop_page(base):
    with sync_playwright() as p:
        browser, page = _desktop(p, base)
        cat = page.locator("#pc-scene .slot-cat")
        cat.scroll_into_view_if_needed()
        scene = page.locator("#pc-scene").bounding_box()
        box = cat.bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.down()
        page.mouse.move(scene["x"] + scene["width"] * 0.6, scene["y"] + scene["height"] * 0.5, steps=5)
        page.mouse.up()
        x, y = _spot(page, "cat")
        assert abs(x - 60) <= 2 and abs(y - 50) <= 2
        page.locator("#pc-scene .slot-cat").focus()
        page.keyboard.press("ArrowRight")
        page.keyboard.press("Shift+ArrowUp")
        assert _spot(page, "cat") == [x + 2, y - 10]
        page.locator("#pc-scene .slot-sign").click()                       # pick up, then click a place
        page.locator("#pc-scene").scroll_into_view_if_needed()
        page.locator("#pc-scene").click(position={"x": scene["width"] * 0.3, "y": scene["height"] * 0.8})
        sx, sy = _spot(page, "sign")
        assert abs(sx - 30) <= 2 and abs(sy - 80) <= 2
        page.click("#pc-scene-reset")
        assert _spot(page, "cat") == [18, 80]
        assert page.page_errors == []
        browser.close()
