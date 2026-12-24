"""Milestone 5, the standard kit: opening screen, tutorial, About and sources, What's New, keyboard help, confirm dialogs, light theme, accessibility."""

import json
import re
from datetime import date
from pathlib import Path

import info
import levels

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
CORE = (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8")
KIT = (GAME_DIR / "app-5-kit.js").read_text(encoding="utf-8")
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
CHANGELOG = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
SOURCES = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
IDS = set(re.findall(r'(?<![-\w])id="([^"]+)"', HTML))
CLASSES = {c for group in re.findall(r'class="([^"]+)"', HTML) for c in group.split()}


def test_the_page_loads_every_engine_module_in_an_order_that_works():
    modules = re.findall(r'"([a-z_0-9]+)\.py"', CORE.split("ENGINE_MODULES: [")[1].split("]")[0])
    local = {p.stem for p in GAME_DIR.glob("*.py") if p.stem != "game"}
    assert set(modules) == local and len(modules) == len(local)
    for path in GAME_DIR.glob("*.py"):
        for imported in re.findall(r"^(?:from|import)\s+([a-z_0-9]+)", path.read_text(encoding="utf-8"), flags=re.M):
            if imported in local and path.stem != "game":
                assert modules.index(imported) < modules.index(path.stem), "%s must load before %s" % (imported, path.stem)


def test_the_player_code_is_never_handed_to_python_or_javascript():
    """The only thing that runs a player's code is the walking interpreter."""
    for path in GAME_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"(?<![\w.])(exec|eval|compile)\(", text), path.name
    assert not re.search(r"(?<![\w.])eval\(|new Function|runPython\w*\((?!sources)", APP)
    assert APP.count("runPythonAsync") == 1 and 'writeFile(name, sources[i]' in APP


def test_every_id_the_scripts_use_exists_in_the_page_and_ids_are_unique():
    ids = re.findall(r'(?<![-\w])id="([^"]+)"', HTML)
    assert len(ids) == len(set(ids))
    used = set(re.findall(r'\$\("([^"]+)"\)', APP))
    assert used and used <= set(ids), sorted(used - set(ids))


def test_every_file_the_page_links_exists_in_this_folder_or_shared():
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', HTML):
        if ref == "pc.html":
            continue
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref


def test_shared_includes_keep_the_site_wide_order():
    head = HTML[: HTML.index("</head>")]
    order = ["shared/theme.js", "shared/lite-mode.js", "shared/error-boundary.js", "shared/perf-mark.js", "shared/site-settings.js"]
    positions = [head.index(name) for name in order]
    assert positions == sorted(positions) and head.rstrip().endswith('lite-mode.css">')
    tail = HTML[HTML.index("pyodide.js"):]
    order = ["shared/tutorial.js", "shared/hub-auth.js", "shared/save-widget.js", "shared/opening-screen.js", "shared/confirm-dialog.js",
             'src="app-1-core.js"', 'src="app.js"', "shared/whats-new-banner.js", "shared/keyboard-shortcuts.js"]
    positions = [tail.index(n) for n in order]
    assert positions == sorted(positions)


def test_the_tutorial_is_skippable_reopenable_and_points_at_real_elements():
    assert "tutorial-restart-button" in IDS
    block = KIT.split("var TUTORIAL_STEPS = [")[1].split("];")[0]
    selectors = re.findall(r'selector: "([^"]+)"', block)
    assert len(selectors) >= 6 and len(re.findall(r"title:", block)) >= 8
    for selector in selectors:
        assert selector[1:] in (IDS | CLASSES), selector
    for text in re.findall(r'text: "([^"]+)"', block):
        assert len(text) < 300
    assert "Skip any time" in block


def test_whats_new_has_a_panel_a_changelog_and_the_shared_banner():
    assert len(CHANGELOG) >= 3
    for e in CHANGELOG:
        assert date.fromisoformat(e["date"]) and 40 < len(e["entry"]) < 900
    assert [e["date"] for e in CHANGELOG] == sorted((e["date"] for e in CHANGELOG), reverse=True)
    assert "window.CHANGELOG_JSON = text" in KIT and "changelog-entries" in IDS


def test_the_keyboard_help_lists_every_panel_toggle():
    block = HTML.split("KeyboardShortcuts.init(")[1].split("</script>")[0]
    pairs = re.findall(r'toggle: "([^"]+)", panel: "([^"]+)"', block)
    assert len(pairs) == 5
    for toggle, panel in pairs:
        assert re.search(r'id="%s"[^>]*aria-controls="%s"' % (toggle, panel), HTML)
        assert re.search(r'<section id="%s"[^>]*\bhidden\b' % panel, HTML)
    for key_text in ("Enter", "indents", "Esc", "Tab"):
        assert key_text in block


def test_destructive_actions_ask_first():
    for needle in ("repair-the-ships-code-reset-code", "repair-the-ships-code-restart", "repair-the-ships-code-new-game", "allowSkip: false"):
        assert needle in APP, needle


def test_the_light_theme_has_its_own_value_for_every_colour():
    dark = CSS.split(":root {")[1].split("}")[0]
    light = CSS.split('html[data-theme="light"] {')[1].split("}")[0]
    assert set(re.findall(r"(--[\w-]+):", dark)) == set(re.findall(r"(--[\w-]+):", light))
    assert "theme-setting-button" in IDS and "shared/theme.js" in HTML
    for name in set(re.findall(r"var\((--[\w-]+)", CSS)) - {"--text-scale"}:
        assert name + ":" in dark, name


def test_accessibility_labels_focus_and_targets():
    assert 'class="skip-link" href="#work-panel"' in HTML and 'aria-live="polite"' in HTML
    for panel in re.findall(r'<section id="([^"]+-panel)"', HTML):
        assert re.search(r'<section id="%s"[^>]*aria-label(?:ledby)?="[^"]+"' % panel, HTML), panel
    for m in re.finditer(r'<input type="checkbox" id="([^"]+)"', HTML):
        assert re.search(r'<label[^>]*>\s*<input type="checkbox" id="%s"' % m.group(1), HTML)
    for m in re.finditer(r"<button\b([^>]*)>([^<]*)</button>", HTML):
        attrs, label = m.groups()
        assert label.strip() or "aria-label" in attrs, attrs
        assert 'type="button"' in attrs
    assert "outline: 3px solid var(--focus)" in CSS and "data-high-contrast" in CSS and re.search(r'<textarea[^>]*aria-label="', HTML)
    assert "[hidden] { display: none !important; }" in CSS


def test_the_about_page_names_its_sources_and_sources_json_matches():
    assert SOURCES["game"] == "repair-the-ships-code" and date.fromisoformat(SOURCES["updated"])
    urls = {e["url"] for e in SOURCES["research"]}
    for fact in info.view()["facts"]:
        assert fact["source"]["url"] in urls and date.fromisoformat(fact["source"]["date_read"]) and len(fact["fact"]) > 60
    for e in SOURCES["research"]:
        assert date.fromisoformat(e["read"]) and e["url"].startswith("https://") and e["by"] and e["note"]
    assert all(s["api"].startswith("https://en.wikipedia.org/api/rest_v1/page/summary/") for s in info.view()["live"])
    assert set(info.AFTERWARD) <= set(levels.BY_ID) and all(info.afterward(lid) for lid in info.AFTERWARD)
    assert "could not be read from Wikipedia" in KIT and "Read live on" in KIT


def test_the_pledge_is_true():
    text = " ".join(info.PLEDGE).lower()
    for claim in ("nothing is timed", "nothing is lost", "no randomness", "free", "no sound unless"):
        assert claim in text
    assert "shared/sfx.js" in HTML and "serviceWorker" not in HTML + APP
    for path in GAME_DIR.glob("*.py"):
        assert not re.search(r"^(?:from|import)\s+(random|time|datetime)\b", path.read_text(encoding="utf-8"), flags=re.M), path.name
