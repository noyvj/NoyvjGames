"""LZ-4: the More to do panel is a set of lazy packs (modules.json). The game boots without it, saves are untouched by
it, and a save made with it loaded loads on a page that never opened it."""

import ast
import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
PACKS = {p["id"]: p for p in json.loads((GAME_DIR / "modules.json").read_text(encoding="utf-8"))["packs"]}
BOOT = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
MORE_JS = (GAME_DIR / "more.js").read_text(encoding="utf-8")


def test_nothing_in_a_pack_is_loaded_or_named_at_boot():
    pages = [(GAME_DIR / name).read_text(encoding="utf-8") for name in ("index.html", "pc.html")]
    for page in pages:
        assert 'data-manifest="modules.json"' in page
    for pack in PACKS.values():
        for text in [BOOT] + pages:
            assert pack["url"] not in text, pack["url"]


def test_sizes_and_needs_are_honest():
    for pack in PACKS.values():
        real = (GAME_DIR / pack["url"]).stat().st_size
        assert pack["bytes"] * 0.8 <= real <= pack["bytes"] * 1.25, pack["id"]
        assert set(pack.get("needs", [])) <= set(PACKS), pack["id"]
    assert PACKS["more-engine"]["needs"] == ["more-rules"]
    # the ice core list is optional (the archive says so without it), so nothing may depend on it
    assert not any("more-cores" in p.get("needs", []) for p in PACKS.values())


def test_every_id_boot_asks_for_is_a_pack():
    asked = set(re.findall(r'"(more-(?!stub)[a-z]+)"', BOOT)) - {"more-strip", "more-open"}
    assert asked == {"more-engine", "more-style", "more-panel", "more-cores", "more-tabs"}
    assert asked <= set(PACKS)


def test_every_python_call_the_panel_makes_is_copied_into_the_page(game_env):
    import thaw_more

    called = set(re.findall(r'P\.(?:call|act)\("([a-z_]+)"', MORE_JS))
    called |= set(re.findall(r'stateName: "([a-z_]+)"', MORE_JS))
    assert called <= set(thaw_more.PAGE_NAMES)
    assert all(callable(getattr(thaw_more, name)) for name in thaw_more.PAGE_NAMES)


def test_the_boot_modules_never_import_a_packed_one():
    lazy = {p["url"][:-3] for p in PACKS.values() if p["kind"] == "python"}
    for path in GAME_DIR.glob("*.py"):
        if path.stem in lazy:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                [node.module] if isinstance(node, ast.ImportFrom) else [])
            assert not lazy & set(names), path.name


def test_a_save_never_depends_on_the_packs(game_env):
    """game_env loads game.py alone: the packed modules are not imported until something asks for them."""
    import sys

    assert "thaw_more" not in sys.modules and "thaw_fieldrules" not in sys.modules
    game_env.module.region.invest("preserve")
    game_env.advance_round()
    before = game_env.module.get_state()
    assert "packs_used" not in before and "packs_used" not in json.loads(json.dumps(before))
    import thaw_more

    thaw_more.more_state()
    assert game_env.module.get_state() == before
