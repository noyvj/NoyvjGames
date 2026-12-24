"""Milestone 5, the standard kit: opening screen, tutorial, About and sources, What's New, keyboard help, confirm dialogs, light theme, accessibility."""

import json
import re
from datetime import date
from pathlib import Path

import info

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
KIT = (GAME_DIR / "app-4-kit.js").read_text(encoding="utf-8")
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
CSS2 = (GAME_DIR / "style-archive.css").read_text(encoding="utf-8")
CHANGELOG = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
SOURCES = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
IDS = set(re.findall(r'(?<![-\w])id="([^"]+)"', HTML))


def test_the_engine_modules_listed_for_the_browser_are_all_the_modules():
    listed = re.search(r"ENGINE_MODULES: \[(.*?)\]", APP, re.S).group(1)
    names = re.findall(r'"([\w]+\.py)"', listed)
    assert sorted(names) == sorted(p.name for p in GAME_DIR.glob("*.py") if p.name != "game.py")
    assert 'loadPackage("sqlite3")' in APP


def test_the_opening_screen_and_shared_scripts_are_wired_the_way_the_siblings_do_it():
    assert re.search(r'<script src="\.\./\.\./shared/opening-screen\.js" data-game-id="query-the-archive" data-game-name="Query the Archive"', HTML)
    tail = HTML[HTML.index("pyodide.js"):]
    order = ["shared/tutorial.js", "shared/hub-auth.js", "shared/save-widget.js", "shared/opening-screen.js", "shared/confirm-dialog.js",
             'src="app-1-core.js"', 'src="app.js"', "shared/whats-new-banner.js", "shared/keyboard-shortcuts.js"]
    positions = [tail.index(n) for n in order]
    assert positions == sorted(positions)
    assert "settings-toggle-button" in IDS and "info-page-toggle-button" in IDS
    assert 'data-story-selectors=".story-text"' in HTML
    for needed in ("slip-ask", "slip-wants", "verdict-text"):                 # nothing a player needs is hidden by the story switch
        assert not re.search(r'id="%s"[^>]*story-text' % needed, HTML) and not re.search(r'story-text[^>]*id="%s"' % needed, HTML)


def test_every_id_the_scripts_look_up_exists():
    used = set(re.findall(r'\$\("([^"]+)"\)', APP))
    assert used and not sorted(used - IDS)


def test_the_tutorial_is_skippable_reopenable_and_points_at_real_elements():
    assert "tutorial-restart-button" in IDS
    block = KIT.split("var TUTORIAL_STEPS = [")[1].split("];")[0]
    selectors = re.findall(r'selector: "([^"]+)"', block)
    assert len(selectors) >= 6 and len(re.findall(r"title:", block)) >= 8
    for selector in selectors:
        assert selector[1:] in IDS, selector
    for text in re.findall(r'text: "([^"]+)"', block):
        assert len(text) < 300
    assert "Skip any time" in block


def test_whats_new_has_a_panel_a_changelog_and_the_shared_banner():
    assert len(CHANGELOG) >= 3
    for e in CHANGELOG:
        assert date.fromisoformat(e["date"]) and 40 < len(e["entry"]) < 900
    dates = [e["date"] for e in CHANGELOG]
    assert dates == sorted(dates, reverse=True)
    assert "window.CHANGELOG_JSON = text" in KIT and "changelog-entries" in IDS


def test_the_keyboard_help_lists_every_panel_toggle():
    block = HTML.split("KeyboardShortcuts.init(")[1].split("</script>")[0]
    pairs = re.findall(r'toggle: "([^"]+)", panel: "([^"]+)"', block)
    assert len(pairs) == 6
    for toggle, panel in pairs:
        assert re.search(r'id="%s"[^>]*aria-controls="%s"' % (toggle, panel), HTML)
        assert re.search(r'<section id="%s"[^>]*\bhidden\b' % panel, HTML)
    for key_text in ("Ctrl or Cmd", "Esc", "Tab"):
        assert key_text in block


def test_destructive_actions_ask_first_through_the_shared_confirm_dialog():
    assert "ConfirmDialog.ask" in APP and "query-the-archive-reset" in APP and "query-the-archive-new-game" in APP
    assert "allowSkip: false" in APP and 'id="reset-button"' in HTML and "Erases your filed slips" in HTML


def test_the_light_theme_has_its_own_value_for_every_colour_and_a_switch():
    dark = CSS.split(":root {")[1].split("}")[0]
    light = CSS.split('html[data-theme="light"] {')[1].split("}")[0]
    assert set(re.findall(r"(--[\w-]+):", dark)) == set(re.findall(r"(--[\w-]+):", light))
    assert set(re.findall(r"var\((--[\w-]+)", CSS2)) <= set(re.findall(r"(--[\w-]+):", dark))
    assert "theme-setting-button" in IDS and "shared/theme-light-games.css" in HTML and "shared/theme.js" in HTML
    assert "[hidden] { display: none !important; }" in CSS


def test_accessibility_labels_focus_and_targets():
    assert 'class="skip-link" href="#editor"' in HTML and 'id="editor"' in HTML
    assert 'role="status" aria-live="polite"' in HTML and 'id="announce"' in HTML
    assert '<label for="editor"' in HTML and '<label for="chips-select"' in HTML
    for panel in re.findall(r'<section id="([^"]+-panel)"', HTML):
        assert re.search(r'<section id="%s"[^>]*aria-label(?:ledby)?="[^"]+"' % panel, HTML), panel
    for m in re.finditer(r'<input type="checkbox" id="([^"]+)"', HTML):
        assert re.search(r'<label[^>]*>\s*<input type="checkbox" id="%s"' % m.group(1), HTML)
    for m in re.finditer(r"<button\b([^>]*)>([^<]*)</button>", HTML):
        attrs, label = m.groups()
        assert label.strip() or "aria-label" in attrs, attrs
        assert 'type="button"' in attrs
    assert "outline: 3px solid var(--focus)" in CSS and "data-high-contrast" in CSS and 'scope = "col"' in APP


def test_the_about_page_names_its_sources_and_sources_json_matches():
    assert SOURCES["game"] == "query-the-archive" and date.fromisoformat(SOURCES["updated"])
    urls = {e["url"] for e in SOURCES["research"]}
    for fact in info.view()["facts"]:
        assert fact["source"]["url"] in urls and date.fromisoformat(fact["source"]["date_read"]) and len(fact["fact"]) > 60
    for e in SOURCES["research"]:
        assert date.fromisoformat(e["read"]) and e["url"].startswith("https://") and e["by"] and e["note"]
    assert [i["title"] for i in SOURCES["inspiration"]] == [i["title"] for i in info.INSPIRATION]
    assert [s["title"] for s in info.view()["live"]] == ["SQL", "SQLite"]
    assert all(s["api"].startswith("https://en.wikipedia.org/api/rest_v1/page/summary/") for s in info.view()["live"])
    assert "could not be read from Wikipedia" in KIT and "Read live on" in KIT


def test_the_pledge_is_true():
    text = " ".join(info.PLEDGE).lower()
    for claim in ("nothing is timed", "nothing is lost", "nothing can be deleted", "no randomness", "free", "no sound unless"):
        assert claim in text
    assert "invented" in info.FRAMING and "shared/sfx.js" in HTML
    assert "serviceWorker" not in HTML + APP
