"""The Desktop boot (pc.html) is generated from index.html + pc-config.json; these keep the pieces honest from inside the game's own folder (the shared
tests in shared/tests/test_pc_games.py check the same things for every game)."""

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


def test_pc_html_is_exactly_what_the_generator_makes_from_the_classic_page():
    assert DESKTOP == _generator().build("robot-repair-shop", CFG)


def test_both_pages_share_the_game_id_so_the_save_is_shared():
    assert set(re.findall(r'data-game-id="([^"]+)"', CLASSIC)) == {"robot-repair-shop"}
    assert set(re.findall(r'data-game-id="([^"]+)"', DESKTOP)) == {"robot-repair-shop"}
    assert 'data-pc-page="pc.html"' in CLASSIC and "layout-pref.js" in CLASSIC


def test_every_classic_toolbar_button_is_an_icon_a_menu_entry_or_a_window_toggle():
    kept = {i for i, _e in CFG["toolbar"]["icons"]} | {i for g in CFG["toolbar"]["menu"] for i in g["ids"]}
    kept |= {toggle for _p, toggle, _t in CFG["windows"] if toggle}
    block = re.search(r'<div class="game-toolbar">(.*?)\n  </div>', CLASSIC, re.S).group(1)
    for button in re.findall(r'<button[^>]*\bid="([^"]+)"', block):
        assert button in kept, button


def test_the_desktop_tutorial_only_points_at_things_that_exist_there():
    js = (GAME_DIR / "pc.js").read_text(encoding="utf-8")
    shell = {"pc-stagebar", "pc-stage", "pc-side", "pc-topbar", "pc-body", "pc-menu-button", "pc-hud", "pc-readouts"}
    selectors = re.findall(r'selector:\s*"#([\w-]+)"', js)
    assert len(selectors) >= 6
    for selector in selectors:
        assert selector in _ids(DESKTOP) | shell, selector
    assert "robotRepairTutorialSteps" in CLASSIC and "ROBOT_REPAIR_PC_TUTORIAL_STEPS" in js


def test_the_stage_holds_the_bench_and_the_side_column_the_test_rig_and_hints():
    assert "#bench-panel" in CFG["zones"]["stage"]
    for need in ("#door-card", ".bench-buttons", "#test-box", "#verdict-card", "#hint-box", "#tally", "#difficulty-panel"):
        assert need in CFG["zones"]["side"], need
    assert "#goals" in CFG["zones"]["stagebar"] and "#stats" in CFG["zones"]["stagebar"], "the three goals stay in view on the Desktop layout"


def test_the_desktop_css_is_scoped_to_the_desktop_layout():
    css = (GAME_DIR / "pc.css").read_text(encoding="utf-8")
    for rule in re.findall(r"^([^\s/@}][^{]*)\{", css, re.M):
        for selector in rule.split(","):
            selector = selector.strip()
            assert selector.startswith(('html[data-layout="pc"]', "#pc-")), selector


def test_every_id_the_scripts_look_up_is_on_both_pages():
    used = set(re.findall(r'\$\("([^"]+)"\)', APPS))
    assert used
    for name, html in (("index.html", CLASSIC), ("pc.html", DESKTOP)):
        assert not sorted(used - _ids(html)), (name, sorted(used - _ids(html)))


def test_every_panel_is_a_window_and_is_reachable():
    window_panels = {panel for panel, _toggle, _title in CFG["windows"]}
    for panel in ("shelves-panel", "friends-panel", "achievements-panel", "changelog-panel", "settings-panel", "info-page-panel"):
        assert panel in window_panels, panel
    for panel, toggle, _title in CFG["windows"]:
        assert toggle in _ids(CLASSIC) and 'id="%s"' % toggle in DESKTOP, toggle
    icons = [i for i, _e in CFG["toolbar"]["icons"]]
    assert "achievements-toggle-button" in icons and "shelves-toggle-button" in icons and "friends-toggle-button" in icons


def test_the_desktop_page_keeps_the_save_and_tutorial_pieces_the_classic_page_has():
    for needle in ("shared/save-widget.js", "shared/opening-screen.js", "shared/tutorial.js", "shared/achievement-share.js", "app.js", "pc.js", "pc.css", "shared/pc-shell.js"):
        assert needle in DESKTOP, needle
    assert 'data-layout="pc"' in DESKTOP and "(Desktop)" in DESKTOP


def test_the_desktop_layout_never_scrolls_the_page_when_a_robot_is_picked():
    assert 'window.NOYVJ_LAYOUT !== "pc" && $("bench-panel").scrollIntoView' in APPS
