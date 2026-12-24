"""The page is plain files with no build step, so the easy mistakes are a module the page forgets to load or an id the script expects that the
HTML lacks. Catch both here."""

import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP_FILES = sorted(GAME_DIR.glob("app*.js"))
APP = "\n".join(p.read_text(encoding="utf-8") for p in APP_FILES)
CORE = (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8")
LOCAL = {p.stem for p in GAME_DIR.glob("*.py") if p.stem != "game"}      # the entry point is run last


def _module_list():
    block = CORE.split("ENGINE_MODULES: [")[1].split("]")[0]
    return re.findall(r'"([a-z_0-9]+)\.py"', block)


def test_the_page_loads_every_engine_module_and_no_stray_ones():
    assert set(_module_list()) == LOCAL and len(_module_list()) == len(set(_module_list()))


def test_every_local_import_is_loaded_before_the_module_that_needs_it():
    modules = _module_list()
    for path in GAME_DIR.glob("*.py"):
        for imported in re.findall(r"^(?:from|import)\s+([a-z_0-9]+)", path.read_text(encoding="utf-8"), flags=re.M):
            if imported in LOCAL and path.stem != "game":
                assert modules.index(imported) < modules.index(path.stem), "%s must load before %s" % (imported, path.stem)


def test_every_app_script_is_on_the_page_in_order():
    tail = HTML[HTML.index("pyodide.js"):]
    order = ["shared/hub-auth.js", "shared/save-widget.js", "shared/confirm-dialog.js"] + ['src="%s"' % p.name for p in APP_FILES if p.name != "app.js"] + ['src="app.js"']
    positions = [tail.index(name) for name in order]
    assert positions == sorted(positions)


def test_every_id_the_scripts_use_exists_in_the_page_and_ids_are_unique():
    ids = re.findall(r'(?<![-\w])id="([^"]+)"', HTML)
    assert len(ids) == len(set(ids))
    used = set(re.findall(r'\$\("([^"]+)"\)', APP))
    assert used and used <= set(ids), sorted(used - set(ids))


def test_every_file_the_page_links_exists():
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', HTML):
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref


def test_the_save_widget_is_wired():
    assert 'src="../../shared/save-widget.js" data-game-id="circuit-playground"' in HTML
    assert "window.pyodide = pyodide" in APP and 'globals.get("get_state")' in APP and 'globals.get("load_state")' in APP
    assert "circuitPlaygroundRefresh" in APP and "circuitPlaygroundRefresh" in (GAME_DIR / "game.py").read_text(encoding="utf-8")


def test_the_favicon_is_a_code_drawn_svg_and_both_copies_match():
    svg = (GAME_DIR / "icons" / "favicon-circuit-playground.svg").read_text(encoding="utf-8")
    assert svg.startswith("<svg") and "<image" not in svg and "data:" not in svg
    assert svg == (GAME_DIR.parent.parent / "icons" / "favicon-circuit-playground.svg").read_text(encoding="utf-8")


def test_no_stylesheet_lets_hidden_elements_show():
    assert "[hidden] { display: none !important; }" in (GAME_DIR / "style.css").read_text(encoding="utf-8")
