"""LZ-4: the real-world pages, the time-lapse and the lantern keeper are lazy packs (modules.json). The game boots
without them, saves load and save the same without them, and loading one twice is harmless."""
import ast
import importlib.util
import json
import re
import sys

import pytest

from .pagefiles import GAME_DIR, engine_module_list

PACKS = {p["id"]: p for p in json.loads((GAME_DIR / "modules.json").read_text(encoding="utf-8"))["packs"]}
BOOT = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
PYTHON_PACKS = [p["url"] for p in PACKS.values() if p["kind"] == "python"]
PACKED_PARTS = ("continuum_timelapse", "continuum_lantern")


@pytest.fixture
def bare_game(monkeypatch, request):
    """A game as the browser boots it: none of the pack files are there yet."""
    real_find_spec = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec",
                        lambda name, *a: None if name in PACKED_PARTS else real_find_spec(name, *a))
    for name in ("timelapse", "lantern"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    monkeypatch.setitem(sys.modules, "info_content", None)  # "import info_content" raises ImportError
    return request.getfixturevalue("game_env")


def test_nothing_in_a_pack_is_fetched_at_boot():
    boot_modules = engine_module_list()
    for pack in PACKS.values():
        assert pack["url"] not in boot_modules, pack["url"]
        for page in ("index.html", "pc.html"):
            assert f'src="{pack["url"]}"' not in (GAME_DIR / page).read_text(encoding="utf-8"), pack["url"]


def test_sizes_needs_and_the_ids_boot_asks_for_are_honest():
    for pack in PACKS.values():
        real = (GAME_DIR / pack["url"]).stat().st_size
        assert pack["bytes"] * 0.8 <= real <= pack["bytes"] * 1.25, pack["id"]
        assert set(pack.get("needs", [])) <= set(PACKS), pack["id"]
    block = re.search(r"const CONTINUUM_PACKS = \{(.*?)\n\};", BOOT, re.S).group(1)
    asked = [i for ids in re.findall(r"ids: \[(.*?)\]", block) for i in re.findall(r'"([^"]+)"', ids)]
    assert sorted(asked) == sorted(PACKS)


def test_no_boot_module_imports_a_packed_module():
    """info_content is the one exception: continuum_infopanels imports it inside a function that expects it to be missing."""
    stems = {url[:-3] for url in PYTHON_PACKS}
    for name in engine_module_list() + ["game.py"]:
        tree = ast.parse((GAME_DIR / name).read_text(encoding="utf-8"))
        for node in tree.body:  # top level only: a top-level import is what would fail at boot
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                [node.module] if isinstance(node, ast.ImportFrom) else [])
            assert not stems & set(names), name


def test_the_game_boots_and_plays_without_the_packs(bare_game):
    game = bare_game.module
    assert not [name for name in PACKED_PARTS if name in sys.modules]
    assert not hasattr(game, "on_toggle_timelapse") and not hasattr(game, "lantern_do")
    bare_game.advance_season(3)
    assert bare_game.state.season == 4
    assert bare_game.elements["real-world-note"].hidden is False  # the closed note is there to be opened


def test_the_info_panel_says_loading_until_its_file_arrives_and_the_save_keeps_it_open(bare_game, monkeypatch):
    game = bare_game.module
    bare_game.elements["info-page-toggle-button"].dispatch("click", None)
    assert bare_game.elements["info-page-framing"].innerText == game.LOADING_TEXT
    assert bare_game.elements["info-page-report-button"].hidden is True
    assert game.submit_info_page_report() is None
    saved = game.get_state()
    assert game.load_state(json.loads(json.dumps(saved))) is True and game.info_page_open is True
    game.info_pack_failed()
    assert bare_game.elements["info-page-framing"].innerText == game.FAILED_TEXT
    monkeypatch.delitem(sys.modules, "info_content")
    game.render_info_page()
    assert bare_game.elements["info-page-framing"].innerText != game.FAILED_TEXT
    assert bare_game.elements["info-page-report-button"].hidden is False


def test_a_save_with_lantern_deliveries_loads_and_saves_unchanged_without_the_packs(bare_game):
    game = bare_game.module
    saved = json.loads(json.dumps(game.get_state()))
    saved["ui"]["lantern"] = {"season": 1, "done": [0, 2], "visits": 4}
    assert game.load_state(saved) is True
    again = game.get_state()
    assert again["ui"]["lantern"] == saved["ui"]["lantern"]
    assert "continuum_lantern" not in sys.modules and "lantern" not in sys.modules


def test_loading_a_packed_part_twice_wires_it_once(bare_game):
    game = bare_game.module
    assert game.load_optional("continuum_timelapse") is True
    assert game.load_optional("continuum_timelapse") is True
    toggle, panel = bare_game.elements["timelapse-toggle-button"], bare_game.elements["timelapse-panel"]
    assert panel.hidden is True
    toggle.dispatch("click", None)  # two listeners would open it and close it again
    assert panel.hidden is False and game.timelapse_open is True
    assert len(game.optional_updates) == 1
    bare_game.advance_season(1)  # the open panel is redrawn with the season
    assert game.load_optional("continuum_lantern") is True
    assert json.loads(game.lantern_do("open"))["player"]
