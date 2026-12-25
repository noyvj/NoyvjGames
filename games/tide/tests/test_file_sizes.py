"""Tide is split into small files so a small local AI (it holds about 24k tokens and must read a whole file to edit
it) can edit them. These tests keep it that way: no editable file passes about 14,000 estimated tokens (bytes / 4),
and the Python module list the page loads matches the tide_*.py files on disk. See "File map" in CLAUDE.md."""

import ast
import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
MAX_TOKENS = 14_000

# Not edited by hand by the AI: the Desktop page is generated (scripts/generate-pc-pages.py), the JSON files are
# data, CLAUDE.md and NOTES.md are documentation (NOTES.md is the long history, read one section at a time).
EXEMPT = {"pc.html", "CLAUDE.md", "NOTES.md", "achievements.json", "changelog.json", "sources.json", "pc-config.json"}
# index.html is the page's markup (about 62 KB once every script and stylesheet is a separate file: roughly 700 lines
# of panels and controls, 9 KB of them explanatory comments). It is the one file allowed above the usual limit, with a
# hard cap so it cannot keep growing.
CAPS = {"index.html": 16_000}
SUFFIXES = {".py", ".js", ".css", ".html", ".md", ".txt"}


def _tokens(path):
    return len(path.read_bytes().replace(b"\r\n", b"\n")) // 4


def _editable_files():
    for path in sorted(GAME_DIR.rglob("*")):
        rel = path.relative_to(GAME_DIR)
        if not path.is_file() or "__pycache__" in rel.parts or ".pytest_cache" in rel.parts:
            continue
        if path.suffix not in SUFFIXES or path.name in EXEMPT:
            continue
        yield rel, path


def test_no_editable_file_is_over_the_token_limit():
    too_big = {
        str(rel): _tokens(path)
        for rel, path in _editable_files()
        if _tokens(path) > CAPS.get(rel.as_posix(), MAX_TOKENS)
    }
    assert not too_big, f"split these files (limit {MAX_TOKENS} tokens, about {MAX_TOKENS * 4} bytes): {too_big}"


def _boot_modules():
    boot = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
    block = re.search(r"const TIDE_PY_MODULES = \[(.*?)\];", boot, re.S).group(1)
    return re.findall(r'"([^"]+\.py)"', block)


def _game_part_names():
    tree = ast.parse((GAME_DIR / "game.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "_PART_NAMES" for t in node.targets):
            return [f"{ast.literal_eval(e)}.py" for e in node.value.elts]
    raise AssertionError("game.py has no _PART_NAMES")


def _pack_modules():
    """LZ-4: the tide_*.py files that are lazy packs (modules.json), not written at boot."""
    packs = json.loads((GAME_DIR / "modules.json").read_text(encoding="utf-8"))["packs"]
    return [p["url"] for p in packs if p["kind"] == "python"]


def test_the_page_module_list_matches_the_python_files_on_disk():
    on_disk = sorted(path.name for path in GAME_DIR.glob("tide_*.py"))
    everything = _boot_modules() + _pack_modules()
    assert sorted(everything) == on_disk
    assert len(set(everything)) == len(everything)


def test_game_py_and_the_page_list_the_modules_in_the_same_order():
    packs = _pack_modules()
    assert _boot_modules() == [name for name in _game_part_names() if name not in packs]
    game = (GAME_DIR / "game.py").read_text(encoding="utf-8")
    declared = ast.literal_eval(re.search(r"^_PACK_PART_NAMES = (\(.*?\))$", game, re.M).group(1))
    assert sorted(f"{name}.py" for name in declared) == sorted(packs)


def test_no_module_imports_a_lazy_pack_and_no_pack_registers_a_saved_field():
    # A pack that registered a field would make load_state drop that value while the pack is not loaded.
    packs = {name[:-3] for name in _pack_modules()}
    for path in GAME_DIR.glob("tide_*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert node.module not in packs, f"{path.name} imports a lazy pack"
            elif isinstance(node, ast.Import):
                assert not packs.intersection(alias.name for alias in node.names), f"{path.name} imports a lazy pack"
            elif path.stem in packs and isinstance(node, ast.Call):
                assert getattr(node.func, "id", "") != "field", f"{path.name} registers a saved field"


def test_each_module_imports_only_from_modules_listed_before_it():
    order = [name[:-3] for name in _boot_modules()]
    for position, module in enumerate(order):
        tree = ast.parse((GAME_DIR / f"{module}.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("tide_"):
                imported = [node.module]
            elif isinstance(node, ast.Import):
                imported = [alias.name for alias in node.names if alias.name.startswith("tide_")]
            else:
                continue
            for name in imported:
                assert name in order and order.index(name) < position, f"{module} imports {name}"


def test_the_pages_load_the_split_stylesheets_in_order():
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        links = re.findall(r'<link rel="stylesheet" href="(style[^"]*\.css)"', html)
        assert links == ["style-1-base.css", "style-2-visuals.css", "style-3-panels.css", "style.css"], page


def test_the_late_bound_names_are_filled_in_when_the_provider_loads(game_env):
    # A few names are called by an earlier module but defined in a later one (get_state, render): the earlier module
    # holds a None placeholder and the later module fills it in. This keeps that wiring from being forgotten.
    import sys

    assert sys.modules["tide_model_town"].get_state is sys.modules["tide_savestate"].get_state
    assert sys.modules["tide_libraryview"].render is sys.modules["tide_renderer"].render
    assert sys.modules["tide_flavour"].render is sys.modules["tide_renderer"].render
    assert game_env.module.get_state is sys.modules["tide_savestate"].get_state
    assert game_env.module.render is sys.modules["tide_renderer"].render
