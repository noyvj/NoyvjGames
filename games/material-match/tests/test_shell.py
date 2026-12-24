"""The page and the standard kit: the easy mistakes are a module the page forgets to load, an id the script expects that
the HTML lacks, or a source the About page forgets."""

import json
import re
from datetime import date
from pathlib import Path

import info
import materials

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP_FILES = sorted(GAME_DIR.glob("app*.js"))
APP = "\n".join(p.read_text(encoding="utf-8") for p in APP_FILES)
CORE = (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8")
KIT = (GAME_DIR / "app-5-kit.js").read_text(encoding="utf-8")
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
CHANGELOG = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
SOURCES = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
IDS = set(re.findall(r'(?<![-\w])id="([^"]+)"', HTML))
LOCAL = {p.name for p in GAME_DIR.glob("*.py") if p.name != "game.py"}


def modules():
    return re.findall(r'"([a-z_0-9]+\.(?:py|json))"', CORE.split("ENGINE_MODULES: [")[1].split("]")[0])


def test_the_page_loads_every_engine_module_in_import_order():
    listed = modules()
    assert set(listed) == LOCAL | {"materials.json"} and len(listed) == len(set(listed))
    for name in LOCAL:
        for imported in re.findall(r"^(?:from|import)\s+([a-z_0-9]+)", (GAME_DIR / name).read_text(encoding="utf-8"), flags=re.M):
            if imported + ".py" in LOCAL:
                assert listed.index(imported + ".py") < listed.index(name), "%s before %s" % (imported, name)


def test_every_id_the_scripts_use_exists_once():
    ids = re.findall(r'(?<![-\w])id="([^"]+)"', HTML)
    assert len(ids) == len(set(ids))
    used = set(re.findall(r'\$\("([^"]+)"\)', APP))
    assert used and used <= IDS, sorted(used - IDS)


def test_scripts_load_in_order_and_shared_head_includes_keep_the_site_order():
    tail = HTML[HTML.index("pyodide.js"):]
    order = ["shared/tutorial.js", "shared/hub-auth.js", "shared/save-widget.js", "shared/opening-screen.js", "shared/confirm-dialog.js"]
    order += ['src="%s"' % p.name for p in APP_FILES if p.name != "app.js"]
    order += ['src="app.js"', "shared/whats-new-banner.js", "shared/keyboard-shortcuts.js"]
    positions = [tail.index(n) for n in order]
    assert positions == sorted(positions)
    head = HTML[: HTML.index("</head>")]
    order = ["shared/theme.js", "shared/lite-mode.js", "shared/error-boundary.js", "shared/perf-mark.js", "shared/site-settings.js"]
    positions = [head.index(n) for n in order]
    assert positions == sorted(positions) and head.rstrip().endswith('lite-mode.css">')
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', HTML):
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref


def test_the_save_widget_is_wired_like_the_sibling_games():
    assert 'src="../../shared/save-widget.js" data-game-id="material-match"' in HTML
    assert "window.pyodide = pyodide" in APP and 'globals.get("get_state")' in APP and 'globals.get("load_state")' in APP
    assert "materialMatchRefresh" in APP and "materialMatchRefresh" in (GAME_DIR / "game.py").read_text(encoding="utf-8")


def test_the_view_holds_no_figures_and_judges_nothing():
    for name in materials.IDS:
        assert not re.search(r'"%s"' % name, APP), name


def test_the_tutorial_is_skippable_reopenable_and_points_at_real_elements():
    assert "tutorial-restart-button" in IDS
    block = KIT.split("var TUTORIAL_STEPS = [")[1].split("];")[0]
    selectors = re.findall(r'selector: "([^"]+)"', block)
    assert len(selectors) >= 6 and all(s[1:] in IDS for s in selectors), selectors
    assert all(len(t) < 300 for t in re.findall(r'text: "([^"]+)"', block)) and "Skip any time" in block


def test_whats_new_has_a_panel_a_changelog_and_the_shared_banner():
    assert len(CHANGELOG) >= 3
    for entry in CHANGELOG:
        assert date.fromisoformat(entry["date"]) and 40 < len(entry["entry"]) < 900
    assert [e["date"] for e in CHANGELOG] == sorted((e["date"] for e in CHANGELOG), reverse=True)
    assert "window.CHANGELOG_JSON = text" in KIT and "changelog-entries" in IDS


def test_the_keyboard_help_lists_every_panel_toggle():
    block = HTML.split("KeyboardShortcuts.init(")[1].split("</script>")[0]
    pairs = re.findall(r'toggle: "([^"]+)", panel: "([^"]+)"', block)
    assert {p for _t, p in pairs} == set(re.findall(r'<section id="([^"]+-panel)"[^>]*\bhidden\b', HTML))
    for toggle, panel in pairs:
        assert re.search(r'id="%s"[^>]*aria-controls="%s"' % (toggle, panel), HTML)
    assert "Tab" in block and "Esc" in block


def test_destructive_actions_ask_first():
    assert "ConfirmDialog.ask" in APP and "material-match-reset" in APP and "material-match-new-game" in APP
    assert "material-match-answer" in APP and "allowSkip: false" in APP


def test_the_light_theme_has_its_own_value_for_every_colour():
    dark = CSS.split(":root {")[1].split("}")[0]
    light = CSS.split('html[data-theme="light"] {')[1].split("}")[0]
    assert set(re.findall(r"(--[\w-]+):", dark)) == set(re.findall(r"(--[\w-]+):", light))
    assert "theme-setting-button" in IDS and "shared/theme-light-games.css" in HTML


def test_accessibility_labels_focus_and_targets():
    assert 'class="skip-link" href="#brief-panel"' in HTML and 'id="announce"' in HTML
    for panel in re.findall(r'<section id="([^"]+-panel)"', HTML):
        assert re.search(r'<section id="%s"[^>]*aria-labelledby="[^"]+"' % panel, HTML), panel
    for match in re.finditer(r"<button\b([^>]*)>([^<]*)</button>", HTML):
        assert (match.group(2).strip() or "aria-label" in match.group(1)) and 'type="button"' in match.group(1)
    assert "outline: 3px solid var(--focus)" in CSS and "min-height: 44px" in CSS
    assert "[hidden] { display: none !important; }" in CSS and "serviceWorker" not in HTML + APP


def test_settings_stay_on_the_device():
    settings = (GAME_DIR / "settings.js").read_text(encoding="utf-8")
    assert "localStorage" in settings and "getState" not in settings and "pyodide" not in settings


def test_no_audio_files_and_the_favicon_is_code_drawn():
    assert not [p for p in GAME_DIR.rglob("*") if p.suffix in (".mp3", ".wav", ".ogg", ".m4a")]
    svg = (GAME_DIR.parent.parent / "icons" / "favicon-material-match.svg").read_text(encoding="utf-8")
    assert svg.startswith("<svg") and "<image" not in svg and "data:" not in svg


def test_sources_json_lists_every_page_a_figure_fact_or_note_comes_from():
    assert SOURCES["game"] == "material-match" and date.fromisoformat(SOURCES["updated"])
    urls = {e["url"] for e in SOURCES["research"]}
    assert {s["url"] for s in materials.SOURCES.values()} <= urls
    for entry in SOURCES["research"]:
        assert date.fromisoformat(entry["read"]) and entry["url"].startswith("https://") and entry["by"] and entry["note"]
    assert [i["title"] for i in SOURCES["inspiration"]] == [t for t, _n in info.INSPIRATION]
    assert info.SUMMARY["url"] in urls


def test_the_about_page_can_look_for_every_wikipedia_figure():
    about = info.about()
    looked_for = sum(len(p["values"]) for p in about["checks"])
    stored = sum(1 for m in materials.ALL for v in m["values"].values() if materials.SOURCES[v["src"]]["publisher"] == "Wikipedia")
    assert looked_for == stored > 0
    assert all("origin=*" in p["api"] and p["api"].startswith("https://en.wikipedia.org/w/api.php?") for p in about["checks"])
    assert sum(len(p["pages"]) for p in about["publishers"]) == len(materials.SOURCES)
