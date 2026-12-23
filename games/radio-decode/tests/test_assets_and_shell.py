"""The page is plain files with no build step, so the easy mistakes are a module the page forgets to load or an id the script expects that the HTML
lacks. Catch both here."""

import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP_FILES = sorted(GAME_DIR.glob("app*.js"))
APP = "\n".join(p.read_text(encoding="utf-8") for p in APP_FILES)
CORE = (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8")
LOCAL = {p.stem for p in GAME_DIR.glob("*.py") if p.stem != "game"}      # the entry point is run last
SHARED_PY = {"info_page", "narrative_log"}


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


def test_the_dev_tools_are_not_loaded_by_the_page_and_the_engine_does_not_import_them():
    assert "tools/" not in APP
    for path in GAME_DIR.glob("*.py"):
        assert not re.search(r"^(?:from|import)\s+(brute|make_words)\b", path.read_text(encoding="utf-8"), flags=re.M), path.name


def test_the_app_scripts_load_in_order_after_the_save_widget_and_the_last_one_boots():
    tail = HTML[HTML.index("pyodide.js"):]
    order = ["shared/hub-auth.js", "shared/save-widget.js", "shared/confirm-dialog.js"] + ['src="%s"' % p.name for p in APP_FILES if p.name != "app.js"] + ['src="app.js"']
    positions = [tail.index(name) for name in order]
    assert positions == sorted(positions)


def test_every_id_the_scripts_use_exists_in_the_page_and_ids_are_unique():
    ids = re.findall(r'(?<![-\w])id="([^"]+)"', HTML)
    assert len(ids) == len(set(ids))
    used = set(re.findall(r'\$\("([^"]+)"\)', APP))
    assert used and used <= set(ids) | {"decoder-"}, sorted(used - set(ids))


def test_shared_head_includes_keep_the_site_wide_order():
    head = HTML[: HTML.index("</head>")]
    order = ["shared/theme.js", "shared/lite-mode.js", "shared/error-boundary.js", "shared/perf-mark.js", "shared/site-settings.js"]
    positions = [head.index(name) for name in order]
    assert positions == sorted(positions)
    assert head.rstrip().endswith('lite-mode.css">') and 'data-game-id="radio-decode"' in head


def test_every_file_the_page_links_exists_in_this_folder_or_shared():
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', HTML):
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref


def test_the_save_widget_is_wired_the_way_the_sibling_games_do_it():
    assert 'src="../../shared/save-widget.js" data-game-id="radio-decode"' in HTML
    assert "window.pyodide = pyodide" in APP and 'globals.get("get_state")' in APP and 'globals.get("load_state")' in APP
    assert "radioDecodeRefresh" in APP and "radioDecodeRefresh" in (GAME_DIR / "game.py").read_text(encoding="utf-8")


def test_the_favicon_is_a_code_drawn_svg_and_the_page_uses_it():
    local = GAME_DIR / "icons" / "favicon-radio-decode.svg"
    svg = local.read_text(encoding="utf-8")
    assert svg.startswith("<svg") and "<image" not in svg and "data:" not in svg
    assert re.search(r'href="(\.\./\.\./)?icons/favicon-radio-decode\.svg"', HTML)     # hub registration moves it to the root icons/ folder


def test_the_view_never_decodes_anything_itself():
    """The page draws what the engine returns; it holds no codes and no ciphers."""
    for word in ("MORSE", "charCodeAt", "fromCharCode", "parseInt(", "atbash", "vigenere"):
        assert word not in APP, word


def test_the_page_has_the_controls_the_engine_actions_need():
    for needle in ('id="dial"', 'id="next-button"', 'id="file-button"', 'id="decoder-1"', 'id="decoder-2"', 'id="letter-table"', 'id="tiles"', 'id="announce"'):
        assert needle in HTML
    for needle in ('"tune"', '"turn"', '"jump"', '"next"', '"band"', '"decoder"', '"setting"', '"read"', '"clear"', '"file"', '"reset"'):
        assert needle in APP, needle


def test_targets_are_44_pixels_and_keys_write_into_the_tiles():
    css = (GAME_DIR / "style.css").read_text(encoding="utf-8")
    assert re.search(r"button, select, input\[type=\"text\"\] \{[^}]*min-height: 44px", css)
    assert "[hidden] { display: none !important; }" in css
    assert 'addEventListener("keydown"' in APP and "ArrowLeft" in APP and "Backspace" in APP


def test_moving_parts_are_switchable_and_still_under_reduced_motion():
    settings = (GAME_DIR / "settings.js").read_text(encoding="utf-8")
    css = (GAME_DIR / "style.css").read_text(encoding="utf-8")
    assert 'id="animate-checkbox"' in HTML and 'id="glow-checkbox"' in HTML and "ANIMATE_KEY" in settings and "GLOW_KEY" in settings
    assert 'html[data-animate="on"][data-reduced-motion="false"] .rd-trace' in css and 'html[data-glow="on"] .rd-trace' in css
    assert "localStorage" in settings and "getState" not in settings and "pyodide" not in settings
