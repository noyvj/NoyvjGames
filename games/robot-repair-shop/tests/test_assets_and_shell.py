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
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")


def _module_list():
    block = CORE.split("ENGINE_MODULES: [")[1].split("]")[0]
    return re.findall(r'"([a-z_0-9]+)\.py"', block)


def test_the_page_loads_every_engine_module_and_no_stray_ones():
    assert set(_module_list()) == LOCAL and len(_module_list()) == len(set(_module_list()))


def test_every_local_import_is_loaded_before_the_module_that_needs_it():
    modules = _module_list()
    for path in GAME_DIR.glob("*.py"):
        for imported in re.findall(r"^(?:from|import)\s+([a-z_0-9]+)", path.read_text(encoding="utf-8"), flags=re.M):
            if imported in LOCAL:
                assert imported in modules, "%s imports %s" % (path.name, imported)
                if path.stem != "game":
                    assert modules.index(imported) < modules.index(path.stem), "%s must load before %s" % (imported, path.stem)


def test_the_dev_tools_are_not_loaded_by_the_page():
    assert "tools/" not in APP and "consistent" not in _module_list()


def test_the_app_scripts_load_after_the_save_widget_and_app_js_boots_last():
    tail = HTML[HTML.index("pyodide.js"):]
    order = ["shared/hub-auth.js", "shared/save-widget.js", "shared/story-toggle.js", "shared/confirm-dialog.js", 'src="app-1-core.js"',
             'src="app-2-bench.js"', 'src="app-3-panels.js"', 'src="app-4-kit.js"', 'src="app.js"']
    positions = [tail.index(name) for name in order]
    assert positions == sorted(positions)
    for path in APP_FILES:
        assert 'src="%s"' % path.name in HTML, path.name


def test_every_id_the_scripts_use_exists_in_the_page_and_ids_are_unique():
    ids = re.findall(r'(?<![-\w])id="([^"]+)"', HTML)
    assert len(ids) == len(set(ids))
    used = set(re.findall(r'\$\("([^"]+)"\)', APP))
    assert used and used <= set(ids), sorted(used - set(ids))


def test_shared_head_includes_keep_the_site_wide_order():
    head = HTML[: HTML.index("</head>")]
    order = ["shared/theme.js", "shared/lite-mode.js", "shared/error-boundary.js", "shared/perf-mark.js", "shared/site-settings.js"]
    positions = [head.index(name) for name in order]
    assert positions == sorted(positions)
    assert head.rstrip().endswith('lite-mode.css">') and 'data-game-id="robot-repair-shop"' in head


def test_every_file_the_page_links_exists_in_this_folder_or_shared():
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', HTML):
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref


def test_the_save_widget_is_wired_the_way_the_sibling_games_do_it():
    assert 'src="../../shared/save-widget.js" data-game-id="robot-repair-shop"' in HTML
    assert "window.pyodide = pyodide" in APP and 'globals.get("get_state")' in APP and 'globals.get("load_state")' in APP
    assert "robotRepairShopRefresh" in APP and "robotRepairShopRefresh" in (GAME_DIR / "game.py").read_text(encoding="utf-8")


def test_the_favicon_is_a_code_drawn_svg_in_this_folder_and_the_page_uses_it():
    svg = (GAME_DIR / "icons" / "favicon-robot-repair-shop.svg").read_text(encoding="utf-8")
    assert svg.startswith("<svg") and "<image" not in svg and "data:" not in svg
    assert 'href="../../icons/favicon-robot-repair-shop.svg"' in HTML


def test_the_view_never_decides_what_a_command_does():
    for word in ("hidden[", "mirror", "bays.fix", "is_fixed"):
        assert word not in APP, word


def test_the_page_has_the_controls_the_engine_actions_need():
    for needle in ('id="figure-holder"', 'id="bays-holder"', 'id="probe-buttons"', 'id="test-button"', 'id="restart-button"', 'id="announce"'):
        assert needle in HTML
    for needle in ('"press"', '"plug"', '"part"', '"test"', '"restart"', '"pick"', '"next"', '"reset"'):
        assert needle in APP


def test_cables_move_by_click_drag_keyboard_and_lists():
    assert "pointerdown" in APP and "pointerup" in APP and "keydown" in APP and "cable-select" in APP and "elementFromPoint" in APP


def test_targets_are_44_pixels_and_focus_is_visible():
    assert re.search(r"button, select \{[^}]*min-height: 44px", CSS)
    assert ".rr-jack:focus-visible rect" in CSS and "[hidden] { display: none !important; }" in CSS
