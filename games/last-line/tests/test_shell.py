"""Milestone 10: the page is plain files with no build step, so the easy mistakes are a module the page forgets to load or an id the script
expects that the HTML lacks; plus the standard kit (tutorial, About, What's New, keyboard help, confirm dialogs, light theme, access)."""

import importlib.util
import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parents[1]
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
PC = (GAME_DIR / "pc.html").read_text(encoding="utf-8")
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
CORE = (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8")
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
IDS = re.findall(r'(?<![-\w])id="([^"]+)"', HTML)
LOCAL = {p.stem for p in GAME_DIR.glob("*.py") if p.stem != "game"}


def _list(name):
    return re.findall(r'"([a-z_0-9\-]+\.(?:py|json))"', CORE.split(name + ": [")[1].split("]")[0])


def test_the_page_loads_every_engine_module_in_import_order_and_every_data_file():
    modules = [m[:-3] for m in _list("ENGINE_MODULES")]
    assert set(modules) == LOCAL and len(modules) == len(set(modules))
    for path in GAME_DIR.glob("*.py"):
        for imported in re.findall(r"^(?:from|import)\s+([a-z_0-9]+)", path.read_text(encoding="utf-8"), flags=re.M):
            if imported in LOCAL and path.stem != "game":
                assert modules.index(imported) < modules.index(path.stem), "%s must load before %s" % (imported, path.stem)
    used = set()
    for path in GAME_DIR.glob("*.py"):
        used.update(re.findall(r'read_json\("([a-z]+\.json)"\)', path.read_text(encoding="utf-8")))
    assert used == set(_list("DATA_FILES"))
    assert _list("SHARED_MODULES") == ["seed.py"]


def test_every_id_the_scripts_use_exists_and_ids_are_unique():
    assert len(IDS) == len(set(IDS))
    used = set(re.findall(r'\$\("([^"]+)"\)', APP + (GAME_DIR / "settings.js").read_text(encoding="utf-8")))
    assert used and used <= set(IDS), sorted(used - set(IDS))
    for path in sorted(GAME_DIR.glob("app*.js")):
        assert 'src="%s"' % path.name in HTML and 'src="%s"' % path.name in PC, path.name


def test_every_file_the_page_links_exists():
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', HTML):
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref


def test_the_head_and_script_order_match_the_sibling_games():
    head = HTML[: HTML.index("</head>")]
    order = ["shared/theme.js", "shared/lite-mode.js", "shared/error-boundary.js", "shared/perf-mark.js", "shared/site-settings.js"]
    assert [head.index(n) for n in order] == sorted(head.index(n) for n in order)
    assert head.rstrip().endswith('lite-mode.css">')
    tail = HTML[HTML.index("pyodide.js"):]
    order = ["shared/tutorial.js", "shared/hub-auth.js", "shared/save-widget.js", "shared/opening-screen.js", "shared/confirm-dialog.js",
             'src="app-1-core.js"', 'src="app.js"', "shared/whats-new-banner.js", "shared/keyboard-shortcuts.js"]
    assert [tail.index(n) for n in order] == sorted(tail.index(n) for n in order)


def test_the_hub_only_pieces_are_left_for_registration():
    assert "last-played.js" not in HTML and "serviceWorker" not in HTML + APP and "leaderboard.js" not in HTML


def test_the_tutorial_teaches_the_forecast_and_points_at_real_elements():
    block = APP.split("var TUTORIAL_STEPS = [")[1].split("];")[0]
    selectors = re.findall(r'selector: "#([^"]+)"', block)
    assert set(selectors) <= set(IDS) and "marker-key" in selectors and len(re.findall("title:", block)) >= 8
    assert "budding" in block and "withering" in block and "Skip any time" in block
    assert all(len(t) < 420 for t in re.findall(r'text: "([^"]+)"', block))
    assert 'GameTutorial.init(TUTORIAL_STEPS, { gameId: "last-line" })' in APP and "tutorial-restart-button" in IDS


def test_keyboard_help_lists_every_panel_toggle():
    block = HTML.split("KeyboardShortcuts.init(")[1].split("</script>")[0]
    pairs = re.findall(r'toggle: "([^"]+)", panel: "([^"]+)"', block)
    assert len(pairs) == 4
    for toggle, panel in pairs:
        assert re.search(r'id="%s"[^>]*aria-controls="%s"' % (toggle, panel), HTML)
        assert re.search(r'<section id="%s"[^>]*\bhidden\b' % panel, HTML)


def test_destructive_actions_ask_first():
    for confirm in ("last-line-sell", "last-line-new-run", "last-line-reset", "last-line-level"):
        assert '"%s"' % confirm in APP, confirm


def test_the_light_theme_has_its_own_value_for_every_colour():
    dark = set(re.findall(r"(--[\w-]+):", CSS.split(":root {")[1].split("}")[0]))
    light = set(re.findall(r"(--[\w-]+):", CSS.split('html[data-theme="light"] {')[1].split("}")[0]))
    assert dark == light, dark ^ light
    assert "[hidden] { display: none !important; }" in CSS
    board = (GAME_DIR / "board.css").read_text(encoding="utf-8")
    assert not re.search(r"background(?:-color)?: #(?!000)", board), "board colours come from the theme variables"


def test_accessibility_labels_focus_and_reduced_motion():
    assert 'class="skip-link" href="#board-panel"' in HTML and 'id="announce"' in HTML
    for panel in re.findall(r'<section id="([^"]+-panel)"', HTML):
        assert re.search(r'<section id="%s"[^>]*aria-label(?:ledby)?="[^"]+"' % panel, HTML), panel
    for m in re.finditer(r'<input type="checkbox" id="([^"]+)"', HTML):
        assert re.search(r'<label>\s*<input type="checkbox" id="%s"' % m.group(1), HTML)
    for m in re.finditer(r"<button\b([^>]*)>([^<]*)</button>", HTML):
        attrs, label = m.groups()
        assert label.strip() and 'type="button"' in attrs, attrs
    assert "button:focus-visible" in CSS and "min-height: 44px" in CSS
    assert "data-reduced-motion" in (GAME_DIR / "board.css").read_text(encoding="utf-8")


def test_the_board_states_are_told_apart_by_shape_not_only_colour():
    board = (GAME_DIR / "board.css").read_text(encoding="utf-8")
    assert ".c-bud" in board and "dashed" in board and ".c-wither::before" in board and ".on-route::after" in board
    assert ".shape-triangle" in board and ".shape-diamond" in board and ".shape-square" in board


def test_no_audio_and_no_randomness_in_the_page():
    text = APP + HTML + (GAME_DIR / "settings.js").read_text(encoding="utf-8")
    assert "Math.random" not in text and "<audio" not in text and "AudioContext" not in text
    for path in GAME_DIR.glob("*.py"):
        assert not re.search(r"^\s*(import|from) random\b", path.read_text(encoding="utf-8"), flags=re.M), path.name


def test_the_favicon_and_the_json_files():
    svg = (GAME_DIR / "icons" / "favicon-last-line.svg").read_text(encoding="utf-8")
    assert svg.startswith("<svg") and "<image" not in svg
    assert (ROOT / "icons" / "favicon-last-line.svg").read_text(encoding="utf-8") == svg
    for name in ("sources.json", "register.json", "pc-config.json", "achievements.json", "changelog.json"):
        json.loads((GAME_DIR / name).read_text(encoding="utf-8"))


def test_the_desktop_page_is_exactly_what_the_generator_makes():
    spec = importlib.util.spec_from_file_location("gen_pc", ROOT / "scripts" / "generate-pc-pages.py")
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    cfg = json.loads((GAME_DIR / "pc-config.json").read_text(encoding="utf-8"))
    assert PC == generator.build("last-line", cfg)
    assert 'data-pc-page="pc.html"' in HTML and 'data-layout="pc"' in PC and "(Desktop)" in PC


def test_the_smoke_actions_for_registration_all_answer():
    import game
    g = game.Game()
    for request in json.loads((GAME_DIR / "register.json").read_text(encoding="utf-8"))["smoke_actions"]:
        assert "board" in g.dispatch(request), request
