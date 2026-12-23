"""Milestone 7: the Desktop boot (pc.html) is generated from index.html + pc-config.json; these keep the pieces honest from inside the game's
own folder (shared/tests/test_pc_games.py checks the same generic things for every game)."""

import importlib.util
import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parent.parent
CFG = json.loads((GAME_DIR / "pc-config.json").read_text(encoding="utf-8"))
CLASSIC = (GAME_DIR / "index.html").read_text(encoding="utf-8")
DESKTOP = (GAME_DIR / "pc.html").read_text(encoding="utf-8")
APP = (GAME_DIR / "app.js").read_text(encoding="utf-8")
PC_JS = (GAME_DIR / "pc.js").read_text(encoding="utf-8")
PC_CSS = (GAME_DIR / "pc.css").read_text(encoding="utf-8")
SHELL = {"pc-stagebar", "pc-stage", "pc-side", "pc-topbar", "pc-body", "pc-menu-button", "pc-hud", "pc-readouts"}


def _ids(html):
    return set(re.findall(r'(?<![-\w])id="([^"]+)"', html))


def _generator():
    spec = importlib.util.spec_from_file_location("generate_pc_pages", ROOT / "scripts" / "generate-pc-pages.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_pc_html_is_exactly_what_the_generator_makes_from_the_classic_page():
    assert DESKTOP == _generator().build("teach-the-machine", CFG)


def test_both_pages_share_the_game_id_so_the_save_is_shared():
    assert set(re.findall(r'data-game-id="([^"]+)"', CLASSIC)) == {"teach-the-machine"}
    assert set(re.findall(r'data-game-id="([^"]+)"', DESKTOP)) == {"teach-the-machine"}
    assert 'data-pc-page="pc.html"' in CLASSIC and 'data-classic-page="index.html"' in CLASSIC
    assert CLASSIC.index("layout-pref.js") < CLASSIC.index("<title>")


def test_every_id_app_js_uses_exists_in_both_pages():
    used = set(re.findall(r'\$\("([^"]+)"\)', APP)) | set(re.findall(r'mount\("#([\w-]+)"', APP))
    assert {"goals", "hint-box", "hint-button", "hint-apply-button", "achievements-list", "result-groups", "train-groups", "feature-list", "fair-checkbox"} <= used
    for name, html in (("index.html", CLASSIC), ("pc.html", DESKTOP)):
        assert used <= _ids(html), (name, sorted(used - _ids(html)))
    for needle in ("lesson-panel", "goals", "hint-box", "tree-box", "result-box", "why-box"):
        assert len(re.findall(r'(?<![-\w])id="%s"' % needle, DESKTOP)) == 1, needle


def test_every_classic_toolbar_button_is_an_icon_a_menu_entry_or_a_window_toggle():
    kept = {i for i, _e in CFG["toolbar"]["icons"]} | {i for g in CFG["toolbar"]["menu"] for i in g["ids"]}
    kept |= {toggle for _p, toggle, _t in CFG["windows"] if toggle}
    block = re.search(r'<div class="game-toolbar">(.*?)\n  </div>', CLASSIC, re.S).group(1)
    buttons = re.findall(r'<button[^>]*\bid="([^"]+)"', block)
    assert len(buttons) == 7
    for button in buttons:
        assert button in kept, button


def test_every_panel_is_reachable_from_an_icon_the_menu_or_a_window():
    panels = set(re.findall(r'<section id="([\w-]+-panel)"', CLASSIC))
    reachable = {p for p, _t, _title in CFG["windows"]}
    assert panels - reachable == {"lesson-panel"}                          # the workshop itself is the stage
    assert CFG["zones"]["stage"] == ["#lesson-panel"]
    for _p, toggle, _title in CFG["windows"]:
        assert toggle in CLASSIC
    icons = {i for i, _e in CFG["toolbar"]["icons"]}
    assert {"lessons-toggle-button", "notebook-toggle-button", "achievements-toggle-button", "settings-toggle-button"} <= icons
    help_ids = [g for g in CFG["toolbar"]["menu"] if g["heading"] == "Help"][0]["ids"]
    assert "tutorial-restart-button" in help_ids and "info-page-toggle-button" in help_ids and "credits-link" in help_ids


def test_the_side_column_holds_the_goals_suggestions_tree_and_result_and_the_stats_stay_in_the_top_bar():
    z = CFG["zones"]
    assert "#stats" in z["topbar"] and z["topbar"][:2] == [".hub-back-link", "h1"]
    for needle in ("#goals", "#hint-box", "#tree-box", "#result-box", "#why-box"):
        assert needle in z["side"], needle
    assert not {"#feature-list", "#train-button", "#test-button"} & set(z["side"] + z["hidden"])    # the switches and the buttons stay on the stage


def test_the_desktop_tutorial_only_points_at_things_that_exist_there():
    selectors = re.findall(r'selector:\s*"([^"]+)"', PC_JS)
    assert len(selectors) >= 6
    for selector in selectors:
        assert selector.startswith("#") and selector[1:] in _ids(DESKTOP) | SHELL, selector
    assert "PC_TUTORIAL_STEPS" in CLASSIC and "TEACH_THE_MACHINE_PC_TUTORIAL_STEPS" in PC_JS
    assert "teachTheMachineTutorialSteps" in APP and len(re.findall(r"title: ", PC_JS)) >= 8
    assert PC_JS.count("selector") < PC_JS.count("title: ")                      # an intro and an outro card with no spotlight


def test_only_keys_the_game_really_has_are_listed():
    keys = dict((k, v) for k, v in CFG["hints"])
    assert keys["Esc"].startswith("Menu") and "?" in keys and {"1-8", "T", "E", "H"} <= set(keys)
    for needle in ('key >= "1" && key <= "8"', 'key === "t"', 'key === "e"', 'key === "h"'):
        assert needle in APP, needle


def test_the_desktop_css_is_scoped_to_the_desktop_layout_and_the_stage_scrolls_inside_itself():
    for rule in re.findall(r"^([^\s/@}][^{]*)\{", PC_CSS, re.M):
        for selector in rule.split(","):
            assert selector.strip().startswith(('html[data-layout="pc"]', "#pc-")), selector
    assert "#pc-stage > #lesson-panel" in PC_CSS and "overflow-y: auto" in PC_CSS and "min-height: 0" in PC_CSS
    assert "pc-shell" not in CLASSIC and "NOYVJ_LAYOUT" not in CLASSIC.replace("window.NOYVJ_LAYOUT", "")


def test_the_desktop_pages_include_the_shell_and_the_game_files_in_order():
    assert DESKTOP.count("pc-shell.js") == 1 and DESKTOP.index("pc.js") < DESKTOP.index('src="app.js"') < DESKTOP.index("pc-shell.js")
    assert DESKTOP.index("style.css") < DESKTOP.index("pc-shell.css") < DESKTOP.index("pc.css")
    assert 'data-layout="pc"' in DESKTOP and "(Desktop)" in DESKTOP


def test_this_folder_still_links_nothing_outside_itself_for_the_desktop_boot():
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', DESKTOP):
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref
