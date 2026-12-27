"""Milestone 5, the standard kit: opening screen, tutorial, About, What's New, keyboard help, confirm dialogs, light theme, accessibility."""

import json
import re
from pathlib import Path

import info
import parts

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
KIT = (GAME_DIR / "app-5-kit.js").read_text(encoding="utf-8")
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
BOARD_CSS = (GAME_DIR / "board.css").read_text(encoding="utf-8")
CHANGELOG = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
IDS = set(re.findall(r'(?<![-\w])id="([^"]+)"', HTML))


def test_the_opening_screen_and_tutorial_are_wired():
    assert re.search(r'<script src="\.\./\.\./shared/opening-screen\.js" data-game-id="circuit-playground" data-game-name="Circuit Playground"', HTML)
    tail = HTML[HTML.index("pyodide.js"):]
    order = ["shared/tutorial.js", "shared/hub-auth.js", "shared/save-widget.js", "shared/opening-screen.js", "shared/confirm-dialog.js",
             'src="app.js"', "shared/whats-new-banner.js", "shared/keyboard-shortcuts.js"]
    positions = [tail.index(n) for n in order]
    assert positions == sorted(positions)
    assert {"settings-toggle-button", "info-page-toggle-button", "tutorial-restart-button"} <= IDS
    block = KIT.split("var TUTORIAL_STEPS = [")[1].split("];")[0]
    selectors = re.findall(r'selector: "([^"]+)"', block)
    assert len(selectors) >= 7
    for selector in selectors:
        assert selector[1:] in IDS, selector
    assert all(len(t) < 420 for t in re.findall(r'text: "([^"]+)"', block))


def test_whats_new_has_entries_and_the_shared_banner():
    assert len(CHANGELOG) >= 3
    for e in CHANGELOG:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["date"]) and 40 < len(e["entry"]) < 900
    assert "window.CHANGELOG_JSON = text" in KIT and {"changelog-panel", "changelog-entries"} <= IDS


def test_every_fact_has_a_dated_source_that_sources_json_lists():
    sources = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
    listed = {e["url"]: e["read"] for e in sources["research"]}
    assert len(info.FACTS) >= 4
    for fact in info.FACTS:
        assert listed[fact["source"]["url"]] == info.DATE_READ


def test_the_e12_fact_matches_the_bench_and_the_colour_bands_are_right():
    assert [v for v in parts.RESISTANCES if v < 100] == [10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82]
    assert parts.bands(330) == "orange, orange, brown"
    assert parts.bands(4700) == "yellow, violet, red"
    assert parts.bands(10) == "brown, black, black"
    assert parts.bands(100000) == "brown, black, yellow"


def test_the_keyboard_help_lists_every_panel_toggle():
    block = HTML.split("KeyboardShortcuts.init(")[1].split("</script>")[0]
    pairs = re.findall(r'toggle: "([^"]+)", panel: "([^"]+)"', block)
    assert len(pairs) == len(re.findall(r'aria-controls="', HTML))
    for toggle, panel in pairs:
        assert re.search(r'id="%s"[^>]*aria-controls="%s"' % (toggle, panel), HTML)
        assert re.search(r'<section id="%s"[^>]*\bhidden\b' % panel, HTML)


def test_destructive_actions_ask_first():
    for name in ("circuit-playground-reset", "circuit-playground-clear", "circuit-playground-place-answer"):
        assert name in APP
    assert "ConfirmDialog.ask" in APP and "allowSkip: false" in APP


def test_the_light_theme_has_a_value_for_every_colour():
    dark = CSS.split(":root {")[1].split("}")[0]
    light = CSS.split('html[data-theme="light"] {')[1].split("}")[0]
    assert set(re.findall(r"(--[\w-]+):", dark)) == set(re.findall(r"(--[\w-]+):", light))
    assert "theme-setting-button" in IDS and "shared/theme-light-games.css" in HTML and "shared/theme.js" in HTML
    for sheet in (CSS.split("* { box-sizing")[1], BOARD_CSS):
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b", sheet), "rules use the theme variables, never a fixed colour"


def test_accessibility_labels_focus_and_targets():
    assert 'class="skip-link" href="#bench-panel"' in HTML
    assert 'id="announce"' in HTML and 'aria-live="polite"' in HTML
    for panel in re.findall(r'<section id="([^"]+-panel)"', HTML):
        assert re.search(r'<section id="%s"[^>]*aria-label(?:ledby)?="[^"]+"' % panel, HTML), panel
    for m in re.finditer(r'<input type="checkbox" id="([^"]+)"', HTML):
        assert re.search(r'<label>\s*<input type="checkbox" id="%s"' % m.group(1), HTML)
    for m in re.finditer(r"<button\b([^>]*)>([^<]*)</button>", HTML):
        attrs, label = m.groups()
        assert (label.strip() or "aria-label" in attrs) and 'type="button"' in attrs, attrs
    assert re.search(r"button, select \{[^}]*min-height: 44px", CSS)
    assert "button:focus-visible" in CSS and ".cp-end:focus-visible" in BOARD_CSS and ".cp-part:focus-visible" in BOARD_CSS
    assert "data-high-contrast" in CSS


def test_effects_and_sound_are_switchable_and_never_saved():
    settings = (GAME_DIR / "settings.js").read_text(encoding="utf-8")
    assert {"glow-checkbox", "volts-checkbox", "reduced-motion-checkbox", "sound-holder"} <= IDS
    assert 'html[data-glow="on"]' in BOARD_CSS and 'html[data-volts="off"]' in BOARD_CSS
    assert "NoyvjSfx.control()" in settings and "getState" not in settings and "pyodide" not in settings


def test_the_page_registers_no_service_worker_and_records_play():
    assert "serviceWorker" not in HTML + APP
    # QI-58 (play tracking) added the include once the game was on the hub.
    assert 'shared/last-played.js" data-game-id="circuit-playground"' in HTML
