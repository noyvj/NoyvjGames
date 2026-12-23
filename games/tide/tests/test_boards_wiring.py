"""The harbour boards and scene effects as the page ships them: markup, Desktop config, scripts and the changelog."""
import json
import re

import pytest

from .pagefiles import GAME_DIR, page_text

NEW_MODULES = ["tide_prefs.py", "tide_model_extras.py", "tide_scene.py", "tide_catch.py", "tide_reef.py",
               "tide_rivals.py", "tide_boards.py"]


def test_boot_loads_every_new_module_after_the_ones_it_imports():
    boot = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
    order = re.findall(r'"(tide_[a-z_]+\.py)"', boot.split("];")[0])
    for name in NEW_MODULES:
        assert name in order
    position = {name: order.index(name) for name in order}
    assert position["tide_prefs.py"] < position["tide_coastline.py"]  # the coastline reads the switches
    assert position["tide_model_extras.py"] < position["tide_model_season.py"]  # SettlementState inherits the extras mixin
    assert position["tide_boards.py"] < position["tide_renderer.py"] < position["tide_actions.py"] < position["tide_handlers.py"]
    assert position["tide_catch.py"] < position["tide_loading.py"]  # load_state merges the collection


@pytest.mark.parametrize("page", ["index.html", "pc.html"])
def test_both_pages_carry_the_scene_the_boards_container_and_the_settings_slot(page):
    html = (GAME_DIR / page).read_text(encoding="utf-8")
    for element_id in ("tide-scene", "tide-boards", "tide-extra-settings", "coastline-grid"):
        assert f'id="{element_id}"' in html, (page, element_id)


def test_index_html_stays_inside_its_cap_and_holds_only_empty_containers_for_the_new_panels():
    text = (GAME_DIR / "index.html").read_text(encoding="utf-8")
    assert len(text.encode()) // 4 <= 16_000
    assert '<div id="tide-boards" data-mview="coast"></div>' in text and '<div id="tide-extra-settings"></div>' in text
    assert "reef-tile" not in text and "rival-card" not in text  # built in Python, not written into the page


def test_the_desktop_gets_one_window_for_the_boards():
    cfg = json.loads((GAME_DIR / "pc-config.json").read_text(encoding="utf-8"))
    boards = [c for c in cfg["composites"] if "#tide-boards" in c["members"]]
    assert len(boards) == 1 and boards[0]["group"] == "Game" and boards[0]["title"].startswith("Harbour boards")
    assert "pc-boards-panel" in (GAME_DIR / "pc.html").read_text(encoding="utf-8")


def test_the_phone_dashboard_moves_the_boards_with_the_coastline_panel():
    ui = (GAME_DIR / "ui.js").read_text(encoding="utf-8")
    assert '".coastline-scene", "#tide-boards"' in ui


def test_the_settings_reset_hook_and_one_board_listener_exist():
    assert "on_reset_scene_prefs" in (GAME_DIR / "settings.js").read_text(encoding="utf-8")
    game = (GAME_DIR / "game.py").read_text(encoding="utf-8")
    assert 'getElementById("tide-boards")' in game and "on_boards_click" in game and "build_scene_settings()" in game


def test_the_changelog_names_every_new_feature_under_one_date():
    entries = [e["entry"] for e in json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
               if e["date"] == "2026-12-23"]
    joined = " ".join(entries)
    for word in ("rival harbours", "Reef Builder", "Lucky Catch", "boat traffic", "ripple one after another", "living harbour scene"):
        assert word in joined, word


def test_the_page_scripts_still_start_pyodide_once():
    assert page_text().count("loadPyodide()") == 1
