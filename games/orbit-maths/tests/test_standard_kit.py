"""Milestone 5, the standard kit: opening screen, tutorial, About and sources, What's New, keyboard help, confirm dialogs, light theme, accessibility."""

import json
import re
from datetime import date
from pathlib import Path

import facts
import info

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
KIT = (GAME_DIR / "app-4-kit.js").read_text(encoding="utf-8")
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
CHANGELOG = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
SOURCES = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
IDS = set(re.findall(r'(?<![-\w])id="([^"]+)"', HTML))


def test_the_opening_screen_and_story_toggle_are_wired_the_way_the_siblings_do_it():
    assert re.search(r'<script src="\.\./\.\./shared/opening-screen\.js" data-game-id="orbit-maths" data-game-name="Orbit Maths"', HTML)
    tail = HTML[HTML.index("pyodide.js"):]
    order = ["shared/tutorial.js", "shared/hub-auth.js", "shared/save-widget.js", "shared/opening-screen.js", "shared/confirm-dialog.js",
             "shared/difficulty.js", "shared/seed.js", 'src="app-1-core.js"', 'src="app.js"', "shared/whats-new-banner.js", "shared/keyboard-shortcuts.js"]
    positions = [tail.index(n) for n in order]
    assert positions == sorted(positions)
    assert 'data-story-selectors=".story-text"' in HTML
    for needed in ("sheet-ask", "sheet-givens", "hint-nudge", "sheet-reminders"):   # nothing a player needs is ever hidden by the story switch
        assert not re.search(r'id="%s"[^>]*story-text' % needed, HTML)


def test_the_tutorial_is_skippable_reopenable_and_points_at_real_elements():
    assert "tutorial-restart-button" in IDS
    block = KIT.split("var TUTORIAL_STEPS = [")[1].split("];")[0]
    selectors = re.findall(r'selector: "([^"]+)"', block)
    assert len(selectors) >= 6 and len(re.findall(r"title:", block)) >= 8
    for selector in selectors:
        assert selector[1:] in IDS, selector
    assert all(len(t) < 300 for t in re.findall(r'text: "([^"]+)"', block))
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
    assert len(pairs) >= 4
    for toggle, panel in pairs:
        assert re.search(r'id="%s"[^>]*aria-controls="%s"' % (toggle, panel), HTML)
        assert re.search(r'<section id="%s"[^>]*\bhidden\b' % panel, HTML)
    for key_text in ("Enter", "N:", "H:", "Esc", "Tab"):
        assert key_text in block


def test_destructive_actions_ask_first_through_the_shared_confirm_dialog():
    assert "ConfirmDialog.ask" in APP and "orbit-maths-reset" in APP and "orbit-maths-new-game" in APP
    assert "allowSkip: false" in APP and 'id="reset-button"' in HTML


def test_the_light_theme_has_its_own_value_for_every_colour_and_a_switch():
    dark = CSS.split(":root {")[1].split("}")[0]
    light = CSS.split('html[data-theme="light"] {')[1].split("}")[0]
    assert set(re.findall(r"(--[\w-]+):", dark)) == set(re.findall(r"(--[\w-]+):", light))
    assert "theme-setting-button" in IDS and "shared/theme-light-games.css" in HTML and "shared/theme.js" in HTML


def test_accessibility_labels_focus_and_targets():
    assert 'class="skip-link" href="#sheet-panel"' in HTML and 'id="sheet-panel"' in HTML
    assert 'role="status" aria-live="polite"' in HTML and 'id="announce"' in HTML
    for panel in re.findall(r'<section id="([^"]+)"', HTML):
        assert re.search(r'<section id="%s"[^>]*aria-label(?:ledby)?="[^"]+"' % panel, HTML), panel
    for m in re.finditer(r'<input type="checkbox" id="([^"]+)"', HTML):
        assert re.search(r'<label[^>]*>\s*<input type="checkbox" id="%s"' % m.group(1), HTML)
    for m in re.finditer(r"<button\b([^>]*)>([^<]*)</button>", HTML):
        attrs, label = m.groups()
        assert label.strip() or "aria-label" in attrs, attrs
        assert 'type="button"' in attrs or 'type="submit"' in attrs
    for m in re.finditer(r'<input type="text" id="([^"]+)"', HTML):
        assert 'for="%s"' % m.group(1) in HTML
    assert "outline: 3px solid var(--focus)" in CSS and "data-high-contrast" in CSS


def test_moving_parts_are_switchable_and_still_under_reduced_motion():
    settings = (GAME_DIR / "settings.js").read_text(encoding="utf-8")
    assert 'id="animate-checkbox"' in HTML and 'id="glow-checkbox"' in HTML and "ANIMATE_KEY" in settings
    assert 'html[data-animate="on"]:not([data-reduced-motion="true"]) .om-rocket.flown' in CSS
    assert "localStorage" in settings and "getState" not in settings and "pyodide" not in settings and "radio" not in settings


def test_the_about_page_names_its_sources_and_sources_json_matches():
    assert SOURCES["game"] == "orbit-maths" and date.fromisoformat(SOURCES["updated"])
    urls = {e["url"] for e in SOURCES["research"]}
    assert urls == {s["url"] for s in facts.SOURCES.values()}
    for e in SOURCES["research"]:
        assert date.fromisoformat(e["read"]) and e["url"].startswith("https://") and e["by"] and e["note"]
    view = info.view()
    for fact in view["facts"]:
        assert fact["source"]["url"] in urls and date.fromisoformat(fact["source"]["date_read"]) and len(fact["fact"]) > 40
    assert all(s["api"].startswith("https://en.wikipedia.org/api/rest_v1/page/summary/") for s in view["live"])
    assert "could not be read from Wikipedia" in KIT and "Read live on" in KIT
    text = " ".join(view["pledge"]).lower()
    for claim in ("nothing is timed", "nothing is lost", "no luck", "free", "no sound unless"):
        assert claim in text
    assert "shared/sfx.js" in HTML and "serviceWorker" not in HTML + APP


def test_every_file_the_page_links_exists_and_every_id_the_scripts_use():
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', HTML):
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref
    used = set(re.findall(r'\$\("([^"]+)"\)', APP))
    missing = used - IDS
    assert used and not missing, sorted(missing)


def test_the_page_loads_every_engine_module_in_import_order():
    block = (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8").split("ENGINE_MODULES: [")[1].split("]")[0]
    modules = re.findall(r'"([a-z_0-9]+)\.py"', block)
    local = {p.stem for p in GAME_DIR.glob("*.py") if p.stem != "game"}
    assert set(modules) == local and len(modules) == len(local)
    for path in GAME_DIR.glob("*.py"):
        for imported in re.findall(r"^(?:from|import)\s+([a-z_0-9]+)", path.read_text(encoding="utf-8"), flags=re.M):
            if imported in local and path.stem != "game":
                assert modules.index(imported) < modules.index(path.stem), "%s must load before %s" % (imported, path.stem)
