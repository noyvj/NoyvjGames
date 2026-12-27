"""The Desktop boot (pc.html) is generated from index.html + pc-config.json; these keep the pieces honest from inside the game's own folder."""

import importlib.util
import json
import re
from pathlib import Path

import pytest
from browser_helpers import open_game

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parent.parent
CFG = json.loads((GAME_DIR / "pc-config.json").read_text(encoding="utf-8"))
CLASSIC = (GAME_DIR / "index.html").read_text(encoding="utf-8")
DESKTOP = (GAME_DIR / "pc.html").read_text(encoding="utf-8")


def _ids(html):
    return set(re.findall(r'(?<![-\w])id="([^"]+)"', html))


def test_pc_html_is_exactly_what_the_generator_makes_from_the_classic_page():
    spec = importlib.util.spec_from_file_location("generate_pc_pages", ROOT / "scripts" / "generate-pc-pages.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert DESKTOP == module.build("assembly-line", CFG)


def test_every_window_and_toolbar_button_exists_and_is_reachable():
    kept = {i for i, _e in CFG["toolbar"]["icons"]} | {i for g in CFG["toolbar"]["menu"] for i in g["ids"]} | {t for _p, t, _n in CFG["windows"]}
    block = re.search(r'<div class="game-toolbar">(.*?)\n  </div>', CLASSIC, re.S).group(1)
    for button in re.findall(r'<button[^>]*\bid="([^"]+)"', block):
        assert button in kept, button
    for panel, toggle, _title in CFG["windows"]:
        assert panel in _ids(CLASSIC) and toggle in _ids(CLASSIC), panel
    for panel in re.findall(r'<section id="([^"]+-panel)"[^>]*\bhidden\b', CLASSIC):
        assert panel in {p for p, _t, _n in CFG["windows"]}


def test_the_desktop_css_is_scoped_and_the_tutorial_points_at_real_things():
    css = (GAME_DIR / "pc.css").read_text(encoding="utf-8")
    for rule in re.findall(r"^([^\s/@}][^{]*)\{", css, re.M):
        for selector in rule.split(","):
            assert selector.strip().startswith(('html[data-layout="pc"]', "#pc-")), selector
    js = (GAME_DIR / "pc.js").read_text(encoding="utf-8")
    for selector in re.findall(r'selector:\s*"#([\w-]+)"', js):
        assert selector in _ids(DESKTOP) | {"pc-menu-button"}, selector


def test_the_desktop_page_ships_a_toy_without_scrolling_the_page(base):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 800)
        try:
            page.goto(base + "pc.html#play")
            page.wait_for_function("document.querySelector('#engine-status') && document.querySelector('#engine-status').textContent === ''", timeout=90000)
            if page.get_by_test_id("tutorial-skip").count():
                page.get_by_test_id("tutorial-skip").click()
            page.locator('#pc-side [data-order="o6-3"]').click()
            last = page.locator("#floor [data-cell]").last.bounding_box()
            assert last["y"] + last["height"] <= 800, "the whole floor is in view"
            page.locator('#pc-side [data-order="o1-1"]').click()
            page.locator("#floor [data-cell='0']").focus()
            page.keyboard.press("ArrowRight")
            for key in ("1", "Enter"):
                page.keyboard.press(key)
            assert "belt" in page.locator("#floor [data-cell='1']").get_attribute("aria-label")
            assert page.evaluate("document.documentElement.scrollWidth <= 1280 && document.documentElement.scrollHeight <= 800 && window.scrollY === 0")
            page.locator('#pc-topbar .pc-icon-button[aria-label="Design Book"]').click()
            assert page.locator("#book-summary").is_visible()
            assert page.page_errors == []
        finally:
            browser.close()
