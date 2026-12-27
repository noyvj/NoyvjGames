"""Milestone 5, the standard kit: opening screen, tutorial, About, What's New, keyboard help, confirm dialogs, light theme, accessibility."""

import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
KIT = (GAME_DIR / "app-4-kit.js").read_text(encoding="utf-8")
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
CHANGELOG = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
IDS = set(re.findall(r'(?<![-\w])id="([^"]+)"', HTML))
CLASSES = {c for cl in re.findall(r'class="([^"]+)"', HTML) for c in cl.split()}


def _tail_order(names):
    tail = HTML[HTML.index("pyodide.js"):]
    positions = [tail.index(n) for n in names]
    assert positions == sorted(positions), names


def test_the_opening_screen_is_wired_the_way_the_siblings_do_it():
    assert re.search(r'<script src="\.\./\.\./shared/opening-screen\.js" data-game-id="robot-repair-shop" data-game-name="Robot Repair Shop"', HTML)
    _tail_order(["shared/tutorial.js", "shared/hub-auth.js", "shared/save-widget.js", "shared/opening-screen.js", "shared/confirm-dialog.js",
                 "shared/difficulty.js", 'src="app-1-core.js"', 'src="app.js"', "shared/whats-new-banner.js", "shared/keyboard-shortcuts.js"])
    assert "settings-toggle-button" in IDS and "info-page-toggle-button" in IDS        # the screen's Settings and Info buttons click these


def test_the_tutorial_is_skippable_reopenable_and_points_at_real_elements():
    assert "tutorial-restart-button" in IDS
    assert 'GameTutorial.init(window.robotRepairTutorialSteps ? window.robotRepairTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "robot-repair-shop" })' in KIT
    block = KIT.split("var TUTORIAL_STEPS = [")[1].split("];")[0]
    selectors = re.findall(r'selector: "([^"]+)"', block)
    assert len(selectors) >= 7 and len(re.findall(r"title:", block)) >= 9
    for selector in selectors:
        assert re.fullmatch(r"[#.][\w-]+", selector) and selector[1:] in (IDS | CLASSES), selector
    for text in re.findall(r'text: "([^"]+)"', block):
        assert len(text) < 420
    assert "Skip any time" in block


def test_whats_new_has_a_panel_a_changelog_and_the_shared_banner():
    assert len(CHANGELOG) >= 3
    for e in CHANGELOG:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["date"]) and 40 < len(e["entry"]) < 900
    dates = [e["date"] for e in CHANGELOG]
    assert dates == sorted(dates, reverse=True)
    assert "window.CHANGELOG_JSON = text" in KIT and 'data-game-id="robot-repair-shop"' in HTML.split("whats-new-banner.js")[1][:40]
    assert {"changelog-panel", "changelog-entries", "changelog-toggle-button"} <= IDS


def test_the_keyboard_help_lists_every_panel_toggle_and_the_bench_keys():
    block = HTML.split("KeyboardShortcuts.init(")[1].split("</script>")[0]
    pairs = re.findall(r'toggle: "([^"]+)", panel: "([^"]+)"', block)
    assert len(pairs) == len(re.findall(r'aria-controls="', HTML))
    for toggle, panel in pairs:
        assert toggle in IDS and panel in IDS
        assert re.search(r'id="%s"[^>]*aria-controls="%s"' % (toggle, panel), HTML)
        assert re.search(r'<section id="%s"[^>]*\bhidden\b' % panel, HTML)
    for key_text in ("keys 1 to 6", "T runs", "R takes", "N goes", "H asks", "Esc", "Tab"):
        assert key_text in block


def test_destructive_actions_ask_first_through_the_shared_confirm_dialog():
    for name in ("robot-repair-shop-reset", "robot-repair-shop-restart", "robot-repair-shop-apply-fix"):
        assert name in APP
    assert "ConfirmDialog.ask" in APP and "allowSkip: false" in APP
    assert "Erases your fixed robots" in HTML


def test_the_light_theme_has_its_own_values_for_every_colour_and_a_switch():
    dark = CSS.split(":root {")[1].split("}")[0]
    light = CSS.split('html[data-theme="light"] {')[1].split("}")[0]
    dark_vars = set(re.findall(r"(--[\w-]+):", dark))
    light_vars = set(re.findall(r"(--[\w-]+):", light))
    assert dark_vars == light_vars, dark_vars ^ light_vars
    assert "theme-setting-button" in IDS and "shared/theme-light-games.css" in HTML and "shared/theme.js" in HTML
    after_variables = CSS.split("* { box-sizing")[1]
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", after_variables), "rules use the theme variables, never a fixed colour"


def test_accessibility_labels_focus_and_targets():
    assert 'class="skip-link" href="#bench-panel"' in HTML
    assert 'role="status" aria-live="polite"' in HTML and 'id="announce"' in HTML
    for panel in re.findall(r'<section id="([^"]+-panel)"', HTML):
        assert re.search(r'<section id="%s"[^>]*aria-label(?:ledby)?="[^"]+"' % panel, HTML), panel
    for m in re.finditer(r'<input type="checkbox" id="([^"]+)"', HTML):
        assert re.search(r'<label>\s*<input type="checkbox" id="%s"' % m.group(1), HTML)
    for m in re.finditer(r"<button\b([^>]*)>([^<]*)</button>", HTML):
        attrs, label = m.groups()
        assert label.strip() or "aria-label" in attrs, attrs
        assert 'type="button"' in attrs
    assert re.search(r"button, select \{[^}]*min-height: 44px", CSS)
    assert "button:focus-visible" in CSS and "outline: 3px solid var(--focus)" in CSS
    assert "data-reduced-motion" in CSS and "data-high-contrast" in CSS


def test_the_robot_wiggle_is_switchable_and_off_under_reduced_motion():
    settings = (GAME_DIR / "settings.js").read_text(encoding="utf-8")
    assert 'id="animate-checkbox"' in HTML and "ANIMATE_KEY" in settings and "data-animate" in settings
    assert 'html[data-animate="on"]:not([data-reduced-motion="true"])' in CSS
    assert "localStorage" in settings and "getState" not in settings and "pyodide" not in settings


def test_the_difficulty_picker_is_mounted_and_the_choice_is_sent_to_the_engine_not_saved():
    assert 'id="difficulty-panel"' in HTML and 'id="difficulty-slot"' in HTML and "shared/difficulty.css" in HTML
    assert 'NoyvjDifficulty.mount("#difficulty-slot"' in KIT and 'action: "difficulty"' in KIT and 'DIFF_GAME = "robot-repair-shop"' in KIT


def test_the_page_registers_no_service_worker_and_records_play():
    assert "serviceWorker" not in HTML + APP
    # QI-58 (play tracking) added the include once the game was on the hub.
    assert 'shared/last-played.js" data-game-id="robot-repair-shop"' in HTML
