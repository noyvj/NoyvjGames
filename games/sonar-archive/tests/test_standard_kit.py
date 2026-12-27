"""The standard kit: module list, script order, tutorial, settings and effects, What's New, keyboard help, confirms, light theme, accessibility."""

import json
import re
from datetime import date
from pathlib import Path

import info

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
SETTINGS = (GAME_DIR / "settings.js").read_text(encoding="utf-8")
CHANGELOG = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
IDS = set(re.findall(r'(?<![-\w])id="([^"]+)"', HTML))
EFFECTS = ("ping", "glow", "sway", "wobble", "snow")


def test_every_engine_module_the_page_loads_exists_and_every_one_is_loaded():
    block = (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8").split("ENGINE_MODULES: [")[1].split("]")[0]
    listed = re.findall(r'"([^"]+\.py)"', block)
    for name in listed:
        assert (GAME_DIR / name).exists(), name
    mine = {p.name for p in GAME_DIR.glob("*.py")} - {"game.py"}
    assert mine == {n for n in listed if "/" not in n} and "../../shared/seed.py" in listed
    modules = {n.split("/")[-1][:-3] for n in listed}
    seen = set()
    for name in listed:                     # dependencies first: a module only imports modules already written to Pyodide's disk
        text = (GAME_DIR / name).read_text(encoding="utf-8")
        for other in re.findall(r"^(?:import|from) (\w+)", text, re.M):
            assert other not in modules or other in seen, (name, other)
        seen.add(name.split("/")[-1][:-3])


def test_the_scripts_load_in_order_with_the_opening_screen_and_save_widget():
    tail = HTML[HTML.index("pyodide.js"):]
    order = ["shared/tutorial.js", "shared/hub-auth.js", "shared/save-widget.js", "shared/opening-screen.js", "shared/confirm-dialog.js",
             'src="app-1-core.js"', 'src="app.js"', "shared/whats-new-banner.js", "shared/keyboard-shortcuts.js"]
    positions = [tail.index(n) for n in order]
    assert positions == sorted(positions)


def test_every_id_the_scripts_look_up_exists():
    used = set(re.findall(r'\$\("([^"]+)"\)', APP))
    assert used and not used - IDS, used - IDS


def test_the_tutorial_is_skippable_reopenable_and_points_at_real_elements():
    assert "tutorial-restart-button" in IDS
    block = APP.split("var TUTORIAL_STEPS = [")[1].split("];")[0]
    selectors = re.findall(r'selector: "([^"]+)"', block)
    assert len(selectors) >= 5
    for selector in selectors:
        assert selector[1:] in IDS, selector
    for text in re.findall(r'text: "([^"]+)"', block):
        assert len(text) < 300
    assert "Skip any time" in block


def test_whats_new_has_a_panel_a_changelog_and_the_shared_banner():
    assert len(CHANGELOG) >= 3
    for e in CHANGELOG:
        assert date.fromisoformat(e["date"]) and 40 < len(e["entry"]) < 900
    assert "window.CHANGELOG_JSON = text" in APP and "changelog-entries" in IDS


def test_the_keyboard_help_lists_every_panel_toggle():
    block = HTML.split("KeyboardShortcuts.init(")[1].split("</script>")[0]
    pairs = re.findall(r'toggle: "([^"]+)", panel: "([^"]+)"', block)
    for toggle, panel in pairs:
        assert re.search(r'id="%s"[^>]*aria-controls="%s"' % (toggle, panel), HTML)
    assert {p for _t, p in pairs} == set(re.findall(r'<section id="([^"]+-panel)"[^>]*\bhidden\b', HTML))
    for key_text in ("Arrows", "C marks", "P sends", "Esc"):
        assert key_text in block


def test_starting_over_and_swapping_jobs_ask_first():
    assert "ConfirmDialog.ask" in APP and "allowSkip: false" in APP
    for key in ("sonar-archive-reset", "sonar-archive-new-game", "sonar-archive-swap"):
        assert key in APP
    assert "It asks first." in HTML


def test_every_effect_has_a_switch_and_reduced_motion_stills_it():
    assert 'var EFFECTS = ["ping", "glow", "sway", "wobble", "snow"]' in SETTINGS
    for name in EFFECTS:
        assert "fx-%s-checkbox" % name in IDS and 'html[data-fx-%s="off"]' % name in CSS
    for rule in (".snow", ".ripple", ".sea.wobble", ".catalogue-card.seen.creature .portrait"):
        assert 'html[data-reduced-motion="true"] ' + rule in CSS, rule
    assert 'name !== "off"' not in APP and 'getAttribute("data-reduced-motion") !== "true"' in APP
    assert "NoyvjSfx" in APP


def test_the_light_theme_has_its_own_value_for_every_colour_and_a_switch():
    dark = CSS.split(":root {")[1].split("}")[0]
    light = CSS.split('html[data-theme="light"] {')[1].split("}")[0]
    assert set(re.findall(r"(--[\w-]+):", dark)) == set(re.findall(r"(--[\w-]+):", light))
    assert "theme-setting-button" in IDS and "shared/theme-light-games.css" in HTML and "shared/theme.js" in HTML


def _luminance(colour):
    channels = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def test_text_colours_contrast_in_both_themes():
    pairs = (("--text", "--surface"), ("--muted", "--surface"), ("--text", "--btn"), ("--muted", "--btn"), ("--on-primary", "--btn-primary"),
             ("--accent", "--surface"), ("--warn", "--panel"), ("--ok", "--panel"), ("--ok", "--btn"), ("--ink", "--echo"),
             ("--accent", "--sea"), ("--accent", "--sea-water"), ("--muted", "--sea-water"))
    for block in (CSS.split(":root {")[1].split("}")[0], CSS.split('html[data-theme="light"] {')[1].split("}")[0]):
        c = dict(re.findall(r"(--[\w-]+): (#[0-9a-f]{6})", block))
        for fg, bg in pairs:
            hi, lo = sorted((_luminance(c[fg]), _luminance(c[bg])), reverse=True)
            assert (hi + 0.05) / (lo + 0.05) >= 4.5, (fg, bg, c[fg], c[bg])


def test_accessibility_labels_focus_and_targets():
    assert 'class="skip-link" href="#table-panel"' in HTML and 'role="status" aria-live="polite"' in HTML and 'id="announce"' in HTML
    for panel in re.findall(r'<section id="([^"]+-panel)"', HTML):
        assert re.search(r'<section id="%s"[^>]*aria-label(?:ledby)?="[^"]+"' % panel, HTML), panel
    for m in re.finditer(r'<input type="checkbox" id="([^"]+)"', HTML):
        assert re.search(r'<label[^>]*>\s*<input type="checkbox" id="%s"' % m.group(1), HTML)
    for m in re.finditer(r"<button\b([^>]*)>([^<]*)</button>", HTML):
        assert 'type="button"' in m.group(1) or 'type="submit"' in m.group(1), m.group(1)
    assert '<label for="drift-input">' in HTML
    assert "outline: 3px solid var(--focus)" in CSS and "data-high-contrast" in CSS and "[hidden] { display: none !important; }" in CSS


def test_the_pledge_is_true():
    text = " ".join(info.PLEDGE).lower()
    for claim in ("nothing is timed", "nothing is lost", "no luck", "free", "no sound unless", "nothing attacks"):
        assert claim in text
    for path in GAME_DIR.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "import random" not in source and "import time" not in source and "import datetime" not in source


def test_the_page_has_no_image_or_audio_files():
    for pattern in ("*.mp3", "*.wav", "*.ogg", "*.png", "*.jpg", "*.gif"):
        assert not list(GAME_DIR.rglob(pattern)), pattern
    assert "favicon-sonar-archive.svg" in HTML
