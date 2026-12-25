"""game.py is split into grid_*.py modules. Three lists have to agree: the .py files on disk, _PART_NAMES in game.py
(the import order) and GRID_PY_MODULES in boot.js (what the page writes into Pyodide's file system before it runs
game.py). A module may only import from the ones listed before it."""
import ast
import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent


def _modules_on_disk():
    return sorted(path.stem for path in GAME_DIR.glob("grid_*.py"))


def _part_names_in_game_py():
    tree = ast.parse((GAME_DIR / "game.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "_PART_NAMES" for t in node.targets):
            return [elt.value for elt in node.value.elts]
    raise AssertionError("_PART_NAMES not found in game.py")


def _boot_js_modules():
    text = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
    block = re.search(r"const GRID_PY_MODULES = \[(.*?)\];", text, re.S).group(1)
    return re.findall(r'"([^"]+)"', block)


def _lazy_modules():
    """The modules fetched when their panel is first opened (LZ-4): the packs in modules.json."""
    packs = json.loads((GAME_DIR / "modules.json").read_text(encoding="utf-8"))["packs"]
    return [pack["url"][:-3] for pack in packs]


def _lazy_modules_in_grid_packs():
    tree = ast.parse((GAME_DIR / "grid_packs.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "LAZY_PANELS" for t in node.targets):
            return [name for row in ast.literal_eval(node.value) for name in row[5]]
    raise AssertionError("LAZY_PANELS not found in grid_packs.py")


def test_every_module_on_disk_is_loaded_at_boot_or_listed_as_a_lazy_pack():
    on_disk = _modules_on_disk()
    lazy = _lazy_modules()
    assert sorted(_part_names_in_game_py() + lazy) == on_disk
    assert sorted([name[:-3] for name in _boot_js_modules()] + lazy) == on_disk
    assert all(name.endswith(".py") for name in _boot_js_modules())
    assert sorted(_lazy_modules_in_grid_packs()) == sorted(lazy)


def test_no_module_imports_a_lazy_one_it_is_not_packed_with():
    """A boot module that imported a lazy one would fail on the page, where that file is not there yet."""
    lazy = _lazy_modules()
    packs = {p["id"]: p for p in json.loads((GAME_DIR / "modules.json").read_text(encoding="utf-8"))["packs"]}
    allowed = {p["url"][:-3]: {packs[n]["url"][:-3] for n in p.get("needs", [])} for p in packs.values()}
    for name in _modules_on_disk() + ["game"]:
        tree = ast.parse((GAME_DIR / f"{name}.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            targets = []
            if isinstance(node, ast.ImportFrom) and node.module:
                targets = [node.module]
            elif isinstance(node, ast.Import):
                targets = [alias.name for alias in node.names]
            for target in targets:
                if target in lazy:
                    assert target in allowed.get(name, set()), f"{name} imports the lazy module {target}"


def test_a_lazy_module_saves_nothing_and_runs_nothing_on_its_own():
    """A pack may be absent when a save is loaded, so it must not register saved fields, notices or round hooks."""
    for name in _lazy_modules():
        source = (GAME_DIR / f"{name}.py").read_text(encoding="utf-8")
        for hook in ("feature_field(", "on_after_action", "@notice"):
            assert hook not in source, f"{name} uses {hook}"


def test_the_boot_list_and_game_py_use_the_same_order():
    assert [name[:-3] for name in _boot_js_modules()] == _part_names_in_game_py()


def test_a_module_only_imports_from_the_modules_before_it():
    order = _part_names_in_game_py() + _lazy_modules_in_grid_packs()
    for index, name in enumerate(order):
        tree = ast.parse((GAME_DIR / f"{name}.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            targets = []
            if isinstance(node, ast.ImportFrom) and node.module:
                targets = [node.module]
            elif isinstance(node, ast.Import):
                targets = [alias.name for alias in node.names]
            for target in targets:
                if target.startswith("grid_"):
                    assert target in order[:index], f"{name} imports {target}, which is not before it in _PART_NAMES"


def test_no_module_reads_a_live_variable_by_importing_it():
    """`from grid_runstate import state` would copy the grid once and go stale when the grid is replaced."""
    for name in _modules_on_disk():
        tree = ast.parse((GAME_DIR / f"{name}.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "grid_runstate":
                raise AssertionError(f"{name}.py does 'from grid_runstate import ...'; use runstate.<name> instead")


def test_live_names_are_forwarded_by_the_game_module(game_env):
    module = game_env.module
    import grid_runstate

    assert module.state is grid_runstate.state
    replacement = module.GridState()
    module.state = replacement
    assert grid_runstate.state is replacement
    assert game_env.state is replacement
    module.career_open = True
    assert grid_runstate.career_open is True
    assert "state" in dir(module) and "career_open" in dir(module)


def test_every_live_name_is_defined_in_the_state_module(game_env):
    import grid_runstate

    for name in grid_runstate.LIVE_NAMES:
        assert hasattr(grid_runstate, name), name
