"""The Desktop boot (pc.html) is generated from index.html + pc-config.json; these keep the pieces honest from inside the game's own folder."""

import importlib.util
import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parent.parent
CFG = json.loads((GAME_DIR / "pc-config.json").read_text(encoding="utf-8"))
CLASSIC = (GAME_DIR / "index.html").read_text(encoding="utf-8")
DESKTOP = (GAME_DIR / "pc.html").read_text(encoding="utf-8")


def _ids(html):
    return set(re.findall(r'(?<![-\w])id="([^"]+)"', html))


def _generator():
    spec = importlib.util.spec_from_file_location("generate_pc_pages", ROOT / "scripts" / "generate-pc-pages.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_pc_html_is_exactly_what_the_generator_makes_from_the_classic_page():
    assert DESKTOP == _generator().build("query-the-archive", CFG)


def test_every_toolbar_button_is_kept_and_every_panel_is_a_window():
    kept = {i for i, _e in CFG["toolbar"]["icons"]} | {i for g in CFG["toolbar"]["menu"] for i in g["ids"]}
    kept |= {toggle for _p, toggle, _t in CFG["windows"] if toggle}
    block = re.search(r'<div class="game-toolbar">(.*?)\n  </div>', CLASSIC, re.S).group(1)
    for button in re.findall(r'<button[^>]*\bid="([^"]+)"', block):
        assert button in kept, button
    assert {panel for panel, _t, _n in CFG["windows"]} == set(re.findall(r'<section id="([^"]+-panel)" class="panel" hidden', CLASSIC))


def test_the_desktop_tutorial_only_points_at_things_that_exist_there():
    js = (GAME_DIR / "pc.js").read_text(encoding="utf-8")
    selectors = re.findall(r'selector:\s*"#([\w-]+)"', js)
    assert len(selectors) >= 6
    for selector in selectors:
        assert selector in _ids(DESKTOP) | {"pc-menu-button"}, selector
    assert "queryArchiveTutorialSteps" in CLASSIC and "QUERY_ARCHIVE_PC_TUTORIAL_STEPS" in js


def test_the_desktop_css_is_scoped_to_the_desktop_layout():
    css = (GAME_DIR / "pc.css").read_text(encoding="utf-8")
    for rule in re.findall(r"^([^\s/@}][^{]*)\{", css, re.M):
        for selector in rule.split(","):
            assert selector.strip().startswith(('html[data-layout="pc"]', "#pc-")), selector
