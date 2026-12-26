"""LZ-4: Ranch of the Week and the More to do panel are lazy packs (modules.json), and the Desktop views are only loaded
on the Desktop page. The game boots without them and no save depends on them."""
import ast
import json
import sys
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
PACKS = {p["id"]: p for p in json.loads((GAME_DIR / "modules.json").read_text(encoding="utf-8"))["packs"]}
BOOT = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
DESKTOP_SCRIPTS = ("pc-desk.js", "pc-compare.js", "pc-tools.js")


def test_no_packed_file_is_loaded_by_a_page_at_boot():
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert 'data-manifest="modules.json"' in html
        for pack in PACKS.values():
            assert f'src="{pack["url"]}"' not in html, pack["url"]
        for script in DESKTOP_SCRIPTS:  # boot.js adds these, on the Desktop page only
            assert f'src="{script}"' not in html
    for script in DESKTOP_SCRIPTS:
        assert script in BOOT


def test_sizes_and_needs_are_honest():
    for pack in PACKS.values():
        real = (GAME_DIR / pack["url"]).stat().st_size
        assert pack["bytes"] * 0.8 <= real <= pack["bytes"] * 1.25, pack["id"]
        assert set(pack.get("needs", [])) <= set(PACKS), pack["id"]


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
    assert "herd_week" not in sys.modules
    game_env.module.farm.funds = 500
    game_env.grow_herd()
    game_env.advance_round()
    before = game_env.module.get_state()
    assert "packs_used" not in before
    import herd_week

    herd_week.mount()
    herd_week.week_act("herd")
    assert game_env.module.get_state() == before
