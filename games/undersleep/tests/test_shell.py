"""The page is plain files with no build step, so catch the easy mistakes: a module it forgets to load or an id the script expects."""

import json
import re
from pathlib import Path

import achievements

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parents[1]
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
LAZY = {"checkin"}          # loaded by app-checkin.js only after the player turns the check-in on
LOCAL = {p.stem for p in GAME_DIR.glob("*.py") if p.stem != "game"} - LAZY


def test_the_page_loads_every_engine_module():
    block = APP.split("ENGINE_MODULES: [")[1].split("]")[0]
    modules = re.findall(r'"([a-z_0-9]+)\.py"', block)
    assert set(modules) == LOCAL and len(modules) == len(set(modules))


def test_every_id_the_scripts_use_exists_and_ids_are_unique():
    ids = re.findall(r'(?<![-\w])id="([^"]+)"', HTML)
    assert len(ids) == len(set(ids))
    used = set(re.findall(r'\$\("([^"]+)"\)', APP))
    assert used and used <= set(ids), sorted(used - set(ids))


def test_every_file_the_page_links_exists():
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', HTML):
        if ref != "pc.html":
            assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref


def test_the_shared_kit_is_wired():
    for name in ("save-widget.js", "opening-screen.js", "tutorial.js", "confirm-dialog.js", "keyboard-shortcuts.js", "whats-new-banner.js",
                 "theme.js", "lite-mode.js", "error-boundary.js", "info-footer.js", "achievement-share.js", "a11y.css", "touch-targets.css",
                 "sfx.js", "difficulty.js", "mobile-dock.js", "mobile-hud.js"):
        assert "shared/" + name in HTML, name
    assert "window.pyodide = pyodide" in APP and 'globals.get("get_state")' in APP and 'globals.get("load_state")' in APP
    assert "undersleepRefresh" in APP and "undersleepRefresh" in (GAME_DIR / "game.py").read_text(encoding="utf-8")


def test_keyboard_and_screen_reader_basics():
    assert 'class="skip-link"' in HTML and 'id="announce"' in HTML and 'aria-live="polite"' in HTML
    assert "aria-pressed" in APP and '"aria-label"' in APP
    css = (GAME_DIR / "style.css").read_text(encoding="utf-8")
    assert "min-height: 44px" in css and "[hidden] { display: none !important; }" in css and ":focus-visible" in css
    assert 'html[data-theme="light"]' in css and 'html[data-high-contrast="true"]' in css


def test_the_data_files_match_the_engine():
    listed = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in listed] == [a[:3] for a in achievements.LIST]
    changelog = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
    assert changelog and all(e["date"] and e["entry"] for e in changelog)
    svg = (ROOT / "icons" / "favicon-undersleep.svg").read_text(encoding="utf-8")
    assert svg.startswith("<svg") and "<image" not in svg and "data:" not in svg
