"""The Desktop page's editor tools (R4-RSPC-1 onward), driven in a real browser."""
import pytest
from browser_helpers import READY, open_game  # noqa: F401  (the `base` fixture comes from conftest.py)

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_pc(p, base, width=1280, height=1100):
    browser, page = open_game(p, base, width, height)
    page.goto(base + "pc.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_selector("#room-holder svg", state="attached")
    page.evaluate("document.querySelectorAll('#difficulty-panel details, #difficulty-slot details').forEach(d => d.open = false)")
    return browser, page


def engine(page, **request):
    return page.evaluate("""r => { const d = {request: r, edit: true};
        document.dispatchEvent(new CustomEvent('robotScriptSend', {detail: d})); return d.result; }""", request)


def room_with_repeat(page):
    """The first room (in play order) whose toolbox has turns and repeats."""
    view = engine(page, action="open")
    for chapter in view["rooms"]:
        for room in chapter["rooms"]:
            v = engine(page, action="pick", room=room["id"])
            if {"F", "L", "R", "rep"} <= {x["k"] for x in v["program"]["palette"]}:
                return v
    raise AssertionError("no room with repeat")


def drag(page, source, target):
    page.locator(source).first.scroll_into_view_if_needed()
    a, b = page.locator(source).first.bounding_box(), page.locator(target).first.bounding_box()
    page.mouse.move(a["x"] + min(30, a["width"] / 2), a["y"] + a["height"] / 2)
    page.mouse.down()
    page.mouse.move(b["x"] + 40, b["y"] + b["height"] / 2, steps=8)
    page.mouse.up()


def text_of(page):
    return page.evaluate("""() => { const d = {request: {action: 'open'}};
        document.dispatchEvent(new CustomEvent('robotScriptSend', {detail: d})); return d.result.program.text; }""")


def test_blocks_drag_from_the_palette_reorder_and_drop_into_a_repeat(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        room_with_repeat(page)
        drag(page, "[data-testid=robot-script-add-rep]", "#program .gap")
        drag(page, "[data-testid=robot-script-add-F]", "#program .block .plist .gap")          # into the repeat
        drag(page, "[data-testid=robot-script-add-L]", "#program > .plist > li:last-child > .gap")
        assert text_of(page) == "main:\n  rep 3 {\n    F\n  }\n  L"
        drag(page, "#program > .plist > li > .node .node-label", "#program .block .plist li:last-child > .gap")   # move L inside
        assert text_of(page) == "main:\n  rep 3 {\n    F\n    L\n  }"
        # the click way back out: mark the first gap, then press the step's move button
        page.click("#program > .plist > li:first-child > .gap")
        page.click("#program .block .plist .node >> nth=1 >> .node-here")
        assert text_of(page) == "main:\n  L\n  rep 3 {\n    F\n  }"
        assert page.page_errors == []
        browser.close()
