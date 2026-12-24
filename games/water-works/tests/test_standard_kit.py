"""The standard kit's quiet promises: the pieces the page names exist, sources are recorded, the display settings use the game's own keys."""

import json
import re
from pathlib import Path

import info

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")


def read(name):
    return (GAME_DIR / name).read_text(encoding="utf-8")


def test_every_id_the_page_scripts_look_up_exists():
    ids = set(re.findall(r'\bid="([\w-]+)"', HTML))
    made = set()
    for name in GAME_DIR.glob("app*.js"):
        for wanted in re.findall(r'\$\("([\w-]+)"\)', name.read_text(encoding="utf-8")):
            assert wanted in ids | made, (name.name, wanted)


def test_every_engine_module_the_page_loads_exists():
    listed = re.findall(r'"(\w+\.py)"', read("app-1-core.js"))
    on_disk = {p.name for p in GAME_DIR.glob("*.py")} - {"game.py"}
    assert set(listed) == on_disk
    assert listed.index("model.py") < listed.index("view.py")


def test_the_settings_keys_are_the_games_own():
    js = read("settings.js")
    for key in ("water-works-text-scale", "water-works-reduced-motion", "water-works-high-contrast", "water-works-glow", "water-works-flow"):
        assert '"%s"' % key in js


def test_the_kit_pieces_are_on_the_page():
    for piece in ("opening-screen.js", "tutorial.js", "confirm-dialog.js", "keyboard-shortcuts.js", "whats-new-banner.js", "save-widget.js",
                  "difficulty.js", "theme.js", "sfx.js"):
        assert "shared/" + piece in HTML, piece
    assert 'href="#table-panel"' in HTML and 'aria-live="polite"' in HTML


def test_every_fact_names_a_source_that_is_recorded():
    recorded = {s["url"] for s in json.loads(read("sources.json"))["research"]}
    view = info.view()
    assert len(view["facts"]) == 5 and all(2 <= len(c) <= 3 for c in view["facts"])
    for fact in [f for chapter in view["facts"] for f in chapter]:
        assert fact["source"]["url"] in recorded and fact["source"]["date_read"]
    for live in view["live"]:
        assert live["url"] in recorded and live["api"].startswith("https://en.wikipedia.org/api/")


def test_the_changelog_is_dated():
    entries = json.loads(read("changelog.json"))["changelog"]
    assert entries and all(re.match(r"\d{4}-\d\d-\d\d$", e["date"]) and e["entry"] for e in entries)


def test_effects_and_light_theme_are_in_the_styles():
    css = read("style.css")
    assert 'data-theme="light"' in css and 'data-reduced-motion="false"' in css and 'data-glow="on"' in css and "[hidden]" in css
