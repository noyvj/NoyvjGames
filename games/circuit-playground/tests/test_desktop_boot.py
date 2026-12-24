"""The Desktop boot (pc.html) is generated from index.html + pc-config.json; these keep the pieces honest from inside the game's own folder
(the shared tests in shared/tests/test_pc_games.py check the same things for every game)."""

import importlib.util
import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parent.parent
CFG = json.loads((GAME_DIR / "pc-config.json").read_text(encoding="utf-8"))
CLASSIC = (GAME_DIR / "index.html").read_text(encoding="utf-8")
DESKTOP = (GAME_DIR / "pc.html").read_text(encoding="utf-8")
APPS = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))


def _ids(html):
    return set(re.findall(r'(?<![-\w])id="([^"]+)"', html))


def _generator():
    spec = importlib.util.spec_from_file_location("generate_pc_pages", ROOT / "scripts" / "generate-pc-pages.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_pc_html_is_exactly_what_the_generator_makes():
    assert DESKTOP == _generator().build("circuit-playground", CFG)


def test_both_pages_share_the_game_id_so_the_save_is_shared():
    assert set(re.findall(r'data-game-id="([^"]+)"', CLASSIC)) == {"circuit-playground"}
    assert set(re.findall(r'data-game-id="([^"]+)"', DESKTOP)) == {"circuit-playground"}


def test_every_toolbar_button_and_panel_is_reachable_on_the_desktop():
    kept = {i for i, _e in CFG["toolbar"]["icons"]} | {i for g in CFG["toolbar"]["menu"] for i in g["ids"]}
    kept |= {toggle for _p, toggle, _t in CFG["windows"] if toggle}
    block = re.search(r'<div class="game-toolbar">(.*?)\n  </div>', CLASSIC, re.S).group(1)
    for button in re.findall(r'<button[^>]*\bid="([^"]+)"', block):
        assert button in kept, button
    panels = set(re.findall(r'<section id="([\w-]+-panel)"[^>]*hidden', CLASSIC))
    assert panels == {p for p, _t, _n in CFG["windows"]}


def test_the_desktop_tutorial_only_points_at_things_that_exist_there():
    js = (GAME_DIR / "pc.js").read_text(encoding="utf-8")
    shell = {"pc-stagebar", "pc-stage", "pc-side", "pc-topbar", "pc-body", "pc-menu-button"}
    selectors = re.findall(r'selector:\s*"#([\w-]+)"', js)
    assert len(selectors) >= 6
    for selector in selectors:
        assert selector in _ids(DESKTOP) | shell, selector
    assert "circuitTutorialSteps" in CLASSIC and "CIRCUIT_PC_TUTORIAL_STEPS" in js


def test_the_desktop_css_is_scoped_to_the_desktop_layout():
    css = (GAME_DIR / "pc.css").read_text(encoding="utf-8")
    for rule in re.findall(r"^([^\s/@}][^{]*)\{", css, re.M):
        for selector in rule.split(","):
            assert selector.strip().startswith(('html[data-layout="pc"]', "#pc-")), selector


def test_every_id_the_scripts_look_up_is_on_both_pages():
    used = set(re.findall(r'\$\("([^"]+)"\)', APPS))
    assert used
    for name, html in (("index.html", CLASSIC), ("pc.html", DESKTOP)):
        assert not sorted(used - _ids(html)), (name, sorted(used - _ids(html)))
