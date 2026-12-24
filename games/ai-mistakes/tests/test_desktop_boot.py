"""The Desktop boot (pc.html) is generated from index.html + pc-config.json; these keep the pieces honest from inside the game's folder."""

import importlib.util
import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parent.parent
CFG = json.loads((GAME_DIR / "pc-config.json").read_text(encoding="utf-8"))
CLASSIC = (GAME_DIR / "index.html").read_text(encoding="utf-8")
DESKTOP = (GAME_DIR / "pc.html").read_text(encoding="utf-8")
PC_JS = (GAME_DIR / "pc.js").read_text(encoding="utf-8")
PC_CSS = (GAME_DIR / "pc.css").read_text(encoding="utf-8")
SHELL = {"pc-stagebar", "pc-stage", "pc-side", "pc-topbar", "pc-body", "pc-menu-button", "pc-hud", "pc-readouts"}


def _ids(html):
    return set(re.findall(r'(?<![-\w])id="([^"]+)"', html))


def test_pc_html_is_exactly_what_the_generator_makes_from_the_classic_page():
    spec = importlib.util.spec_from_file_location("generate_pc_pages", ROOT / "scripts" / "generate-pc-pages.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    assert DESKTOP == gen.build("ai-mistakes", CFG)


def test_both_pages_share_the_game_id_and_every_id():
    assert set(re.findall(r'data-game-id="([^"]+)"', CLASSIC)) == set(re.findall(r'data-game-id="([^"]+)"', DESKTOP)) == {"ai-mistakes"}
    assert 'data-pc-page="pc.html"' in CLASSIC and CLASSIC.index("layout-pref.js") < CLASSIC.index("<title>")
    assert _ids(CLASSIC) <= _ids(DESKTOP) | {"noyvj-report-menu-button"}


def test_every_panel_and_toolbar_button_is_reachable_and_the_zones_exist():
    panels = set(re.findall(r'<section id="([\w-]+-panel)"', CLASSIC))
    assert panels - {p for p, _t, _title in CFG["windows"]} == {"case-panel"}
    kept = {i for i, _e in CFG["toolbar"]["icons"]} | {i for g in CFG["toolbar"]["menu"] for i in g["ids"]}
    block = re.search(r'<div class="game-toolbar">(.*?)\n  </div>', CLASSIC, re.S).group(1)
    assert set(re.findall(r'<button[^>]*\bid="([^"]+)"', block)) <= kept
    for zone in ("stage", "side", "topbar"):
        for selector in CFG["zones"][zone]:
            if selector.startswith("#"):
                assert selector[1:] in _ids(CLASSIC), selector


def test_the_desktop_tutorial_only_points_at_things_that_exist_there():
    selectors = re.findall(r'selector:\s*"#([^"\s]+)"', PC_JS)
    assert len(selectors) >= 6 and set(selectors) <= _ids(DESKTOP) | SHELL


def test_the_desktop_css_is_scoped_to_the_desktop_layout():
    for rule in re.findall(r"^([^\s/@}][^{]*)\{", PC_CSS, re.M):
        for selector in rule.split(","):
            assert selector.strip().startswith(('html[data-layout="pc"]', "#pc-")), selector


def test_the_desktop_page_loads_the_shell_and_files_in_order():
    assert DESKTOP.count("pc-shell.js") == 1 and DESKTOP.index("pc.js") < DESKTOP.index('src="app.js"') < DESKTOP.index("pc-shell.js")
    assert DESKTOP.index("style.css") < DESKTOP.index("pc-shell.css") < DESKTOP.index("pc.css")
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', DESKTOP):
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref
