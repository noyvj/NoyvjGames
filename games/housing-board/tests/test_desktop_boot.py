"""The Desktop boot (pc.html) is generated from index.html + pc-config.json; these keep the pieces honest from inside the game's own folder."""

import importlib.util
import json
import re
from pathlib import Path

import pytest
import rounds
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
    assert DESKTOP == module.build("housing-board", CFG)


def test_every_window_and_toolbar_button_exists_and_is_reachable():
    kept = {i for i, _e in CFG["toolbar"]["icons"]} | {i for g in CFG["toolbar"]["menu"] for i in g["ids"]} | {t for _p, t, _n in CFG["windows"]}
    block = re.search(r'<div class="game-toolbar">(.*?)\n  </div>', CLASSIC, re.S).group(1)
    for button in re.findall(r'<button[^>]*\bid="([^"]+)"', block):
        assert button in kept, button
    for panel, _toggle, _title in CFG["windows"]:
        assert panel in _ids(CLASSIC)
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


def test_the_desktop_page_plays_without_scrolling_the_page(base):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        try:
            page.goto(base + "pc.html#play")
            page.wait_for_function("document.querySelector('#engine-status') && document.querySelector('#engine-status').textContent === ''", timeout=90000)
            page.wait_for_selector("#pc-stage [data-choose]")
            best = rounds.BY_ID["r01"]["best"]
            letters = {h["id"]: "ABCDE"[i] for i, h in enumerate(rounds.BY_ID["r01"]["homes"])}
            for home, who in best.items():
                page.get_by_test_id("housing-board-choose-" + who).click()
                page.get_by_test_id("housing-board-put-" + letters[home]).click()
            assert "Not settled" not in page.get_by_test_id("housing-board-stamp").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth <= 1440 && document.documentElement.scrollHeight <= 900")
            page.keyboard.press("u")
            assert "Not settled" in page.get_by_test_id("housing-board-stamp").inner_text(), "the keys work on the Desktop page"
            page.locator('#pc-topbar .pc-icon-button[aria-label^="Case Book"]').click()
            assert page.locator("#town-holder g.hb-house").count() == 30
            assert page.page_errors == []
        finally:
            browser.close()
