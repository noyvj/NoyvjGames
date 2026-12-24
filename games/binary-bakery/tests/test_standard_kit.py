"""Milestone 5, the standard kit: opening screen, tutorial, settings, About and sources, What's New, keyboard help, confirm dialogs, light theme,
accessibility."""

import json
import re
from datetime import date
from pathlib import Path

import info

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
KIT = (GAME_DIR / "app-4-kit.js").read_text(encoding="utf-8")
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
CHANGELOG = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
SOURCES = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
IDS = set(re.findall(r'(?<![-\w])id="([^"]+)"', HTML))


def test_every_engine_module_the_page_loads_exists_and_every_one_is_loaded():
    block = (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8").split("ENGINE_MODULES: [")[1].split("]")[0]
    listed = re.findall(r'"([^"]+\.py)"', block)
    for name in listed:
        assert (GAME_DIR / name).exists(), name
    mine = {p.name for p in GAME_DIR.glob("*.py")} - {"game.py"}
    assert mine == {n for n in listed if "/" not in n} and "../../shared/seed.py" in listed
    seen = set()
    for name in listed:                     # dependencies first: a module only imports modules already written to Pyodide's disk
        text = (GAME_DIR / name).read_text(encoding="utf-8")
        for other in re.findall(r"^(?:import|from) (\w+)", text, re.M):
            assert other not in {n.split("/")[-1][:-3] for n in listed} or other in seen, (name, other)
        seen.add(name.split("/")[-1][:-3])


def test_the_scripts_load_in_order_with_the_opening_screen_and_save_widget():
    tail = HTML[HTML.index("pyodide.js"):]
    order = ["shared/tutorial.js", "shared/hub-auth.js", "shared/save-widget.js", "shared/opening-screen.js", "shared/confirm-dialog.js", "shared/seed.js",
             'src="app-1-core.js"', 'src="app.js"', "shared/whats-new-banner.js", "shared/keyboard-shortcuts.js"]
    positions = [tail.index(n) for n in order]
    assert positions == sorted(positions)
    assert 'data-story-selectors=".story-text"' in HTML
    for needed in ("ask", "hint-nudge", "row-total"):
        assert not re.search(r'id="%s"[^>]*story-text' % needed, HTML)


def test_every_id_the_scripts_look_up_exists():
    used = set(re.findall(r'\$\("([^"]+)"\)', APP))
    assert used and not used - IDS, used - IDS


def test_the_tutorial_is_skippable_reopenable_and_points_at_real_elements():
    assert "tutorial-restart-button" in IDS
    block = KIT.split("var TUTORIAL_STEPS = [")[1].split("];")[0]
    selectors = re.findall(r'selector: "([^"]+)"', block)
    assert len(selectors) >= 6
    for selector in selectors:
        assert selector[1:] in IDS, selector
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
    for toggle, panel in pairs:
        assert re.search(r'id="%s"[^>]*aria-controls="%s"' % (toggle, panel), HTML)
        assert re.search(r'<section id="%s"[^>]*\bhidden\b' % panel, HTML)
    assert {p for _t, p in pairs} >= set(re.findall(r'<section id="([^"]+-panel)"[^>]*\bhidden\b', HTML)) - {"achievements-panel"}
    for key_text in ("1 to 8", "B rings", "Esc", "Tab"):
        assert key_text in block


def test_starting_over_asks_first():
    assert "ConfirmDialog.ask" in APP and "binary-bakery-reset" in APP and "binary-bakery-new-game" in APP and "allowSkip: false" in APP
    assert "It asks first." in HTML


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
    for block in (CSS.split(":root {")[1].split("}")[0], CSS.split('html[data-theme="light"] {')[1].split("}")[0]):
        c = dict(re.findall(r"(--[\w-]+): (#[0-9a-f]{6})", block))
        for fg, bg in (("--text", "--surface"), ("--muted", "--surface"), ("--text", "--btn"), ("--on-primary", "--btn-primary"), ("--accent", "--surface")):
            hi, lo = sorted((_luminance(c[fg]), _luminance(c[bg])), reverse=True)
            assert (hi + 0.05) / (lo + 0.05) >= 4.5, (fg, bg, c[fg], c[bg])


def test_accessibility_labels_focus_and_targets():
    assert 'class="skip-link" href="#counter-panel"' in HTML and 'id="counter-panel"' in HTML
    assert 'role="status" aria-live="polite"' in HTML and 'id="announce"' in HTML
    for panel in re.findall(r'<section id="([^"]+-panel)"', HTML):
        assert re.search(r'<section id="%s"[^>]*aria-label(?:ledby)?="[^"]+"' % panel, HTML), panel
    for m in re.finditer(r'<input type="checkbox" id="([^"]+)"', HTML):
        assert re.search(r'<label[^>]*>\s*<input type="checkbox" id="%s"' % m.group(1), HTML)
    for m in re.finditer(r"<button\b([^>]*)>([^<]*)</button>", HTML):
        attrs, label = m.groups()
        assert label.strip() or "aria-label" in attrs, attrs
        assert 'type="button"' in attrs
    for name in ("practice-trays", "practice-seed"):
        assert 'label for="%s"' % name in HTML
    assert "outline: 3px solid var(--focus)" in CSS and "data-high-contrast" in CSS
    assert 'btn.setAttribute("aria-pressed", String(tray.on))' in APP


def test_the_helper_settings_hide_only_helpers():
    settings = (GAME_DIR / "settings.js").read_text(encoding="utf-8")
    for name in ("sum", "binary", "sizes"):
        assert "helper-%s-checkbox" % name in IDS and 'html[data-helper-%s="off"] .helper-%s' % (name, name) in CSS
    assert 'var HELPERS = ["sum", "binary", "sizes"]' in settings


def test_the_about_page_names_its_sources_and_sources_json_matches():
    assert SOURCES["game"] == "binary-bakery" and date.fromisoformat(SOURCES["updated"])
    urls = {e["url"] for e in SOURCES["research"]}
    for fact in info.view()["facts"]:
        assert fact["source"]["url"] in urls and date.fromisoformat(fact["source"]["date_read"]) and len(fact["fact"]) > 40
    for e in SOURCES["research"]:
        assert date.fromisoformat(e["read"]) and e["url"].startswith("https://") and e["by"] and e["note"]
    assert [i["title"] for i in SOURCES["inspiration"]] == [i["title"] for i in info.INSPIRATION]
    assert all(s["api"].startswith("https://en.wikipedia.org/api/rest_v1/page/summary/") for s in info.view()["live"])
    assert "could not be read from Wikipedia" in KIT and "Read live on" in KIT


def test_the_pledge_is_true():
    text = " ".join(info.PLEDGE).lower()
    for claim in ("nothing is timed", "nothing is lost", "no luck", "free", "no sound unless"):
        assert claim in text
    for path in GAME_DIR.glob("*.py"):
        assert "import random" not in path.read_text(encoding="utf-8")
    assert "setInterval" not in APP


def test_the_page_has_no_audio_files_and_a_favicon():
    assert not list(GAME_DIR.rglob("*.mp3")) + list(GAME_DIR.rglob("*.wav")) + list(GAME_DIR.rglob("*.ogg"))
    assert (ROOT / "icons" / "favicon-binary-bakery.svg").exists() and "favicon-binary-bakery.svg" in HTML
