"""LZ-4: the More to do extras are a set of lazy packs (modules.json). The game boots without them, saves are
untouched by them, and a save made with them in use loads on a page that never loaded them."""

import ast
import json
import re
import sys
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
PACKS = {p["id"]: p for p in json.loads((GAME_DIR / "modules.json").read_text(encoding="utf-8"))["packs"]}
BOOT = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
MORE_JS = (GAME_DIR / "more.js").read_text(encoding="utf-8")


def _boot_modules():
    block = re.search(r"const LOOP_PY_MODULES = \[(.*?)\];", BOOT, re.S).group(1)
    return re.findall(r'"([^"]+\.py)"', block)


def test_nothing_in_a_pack_is_fetched_at_boot():
    pages = [(GAME_DIR / name).read_text(encoding="utf-8") for name in ("index.html", "pc.html")]
    for pack in PACKS.values():
        for text in [BOOT] + pages:
            assert pack["url"] not in text, pack["url"]


def test_sizes_and_needs_are_honest():
    for pack in PACKS.values():
        real = (GAME_DIR / pack["url"]).stat().st_size
        assert pack["bytes"] * 0.8 <= real <= pack["bytes"] * 1.25, pack["id"]
        assert set(pack.get("needs", [])) <= set(PACKS), pack["id"]


def test_every_module_is_either_loaded_at_boot_or_a_pack():
    lazy = [p["url"] for p in PACKS.values() if p["kind"] == "python"]
    assert sorted(_boot_modules() + lazy) == sorted(path.name for path in GAME_DIR.glob("loop_*.py"))
    stems = {name[:-3] for name in lazy}
    for path in GAME_DIR.glob("*.py"):
        if path.stem in stems:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                [node.module] if isinstance(node, ast.ImportFrom) else [])
            assert not stems & set(names), path.name


def test_every_id_boot_asks_for_is_a_pack():
    asked = set(re.findall(r'"(more-(?!stub)[a-z]+)"', BOOT))
    assert asked == {"more-engine", "more-style", "more-panel", "more-tabs"}
    assert asked <= set(PACKS)


def test_every_python_call_the_panel_makes_is_copied_into_the_page(game_env):
    import loop_more

    called = set(re.findall(r'P\.(?:call|act)\("([a-z_]+)"', MORE_JS))
    called |= set(re.findall(r'stateName: "([a-z_]+)"', MORE_JS))
    assert called == set(loop_more.PAGE_NAMES)
    assert all(callable(getattr(loop_more, name)) for name in loop_more.PAGE_NAMES)


def test_a_scrap_station_save_loads_and_saves_unchanged_without_the_packs(game_env):
    game = game_env.module
    saved = dict(game.get_state(), scrap_station=True)
    assert "loop_more" not in sys.modules and "loop_crewrules" not in sys.modules
    assert game.load_state(saved) is True
    again = game.get_state()
    assert again["scrap_station"] is True and "packs_used" not in again
    assert "loop_more" not in sys.modules
