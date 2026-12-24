"""The page is plain files with no build step, so the easy mistakes are a module the page forgets to load or an id the script expects that the HTML
lacks. Catch both here."""

import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parents[1]
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP_FILES = sorted(GAME_DIR.glob("app*.js"))
APP = "\n".join(p.read_text(encoding="utf-8") for p in APP_FILES)
CORE = (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8")
LOCAL = {p.stem for p in GAME_DIR.glob("*.py") if p.stem not in ("game", "validate")}   # game runs last; validate is for tests
DYNAMIC = set()


def _list(name):
    block = CORE.split(name + ": [")[1].split("]")[0]
    return re.findall(r'"([a-z_0-9]+)\.py"', block)


def test_the_page_loads_every_engine_module_in_import_order():
    modules = _list("ENGINE_MODULES")
    assert set(modules) == LOCAL and len(modules) == len(set(modules))
    assert "SHARED_MODULES: []" in CORE
    for path in GAME_DIR.glob("*.py"):
        for imported in re.findall(r"^import\s+([a-z_0-9]+)|^from\s+([a-z_0-9]+)\s+import", path.read_text(encoding="utf-8"), flags=re.M):
            imported = imported[0] or imported[1]
            if imported in LOCAL:
                assert imported in modules, "%s imports %s" % (path.name, imported)
                if path.stem not in ("game", "validate"):
                    assert modules.index(imported) < modules.index(path.stem), "%s must load before %s" % (imported, path.stem)


def test_every_id_the_scripts_use_exists_in_the_page_and_ids_are_unique():
    ids = re.findall(r'(?<![-\w])id="([^"]+)"', HTML)
    assert len(ids) == len(set(ids))
    used = set(re.findall(r'\$\("([^"]+)"\)', APP)) - DYNAMIC
    assert used and used <= set(ids), sorted(used - set(ids))


def test_every_file_the_page_links_exists():
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', HTML):
        if ref == "pc.html":
            continue
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref


def test_the_shared_kit_is_wired():
    for name in ("save-widget.js", "opening-screen.js", "tutorial.js", "confirm-dialog.js", "keyboard-shortcuts.js", "whats-new-banner.js", "theme.js",
                 "lite-mode.js", "error-boundary.js", "info-footer.js", "achievement-share.js", "a11y.css", "touch-targets.css", "sfx.js",
                 "difficulty.js", "story-toggle.js"):
        assert "shared/" + name in HTML, name
    assert "window.pyodide = pyodide" in APP and 'globals.get("get_state")' in APP and 'globals.get("load_state")' in APP
    assert "terminalLogsRefresh" in APP and "terminalLogsRefresh" in (GAME_DIR / "game.py").read_text(encoding="utf-8")


def test_the_view_never_applies_the_rules_itself():
    for word in ("DOORS", "SCRIPTS", "ENDINGS", ".txt", ".log", ".eml"):
        assert word not in APP.replace("changelog", ""), word


def test_keyboard_and_screen_reader_basics():
    assert 'class="skip-link"' in HTML and 'id="announce"' in HTML and 'aria-live="polite"' in HTML
    assert "aria-current" in APP and "aria-disabled" in APP and '"aria-label"' in APP
    css = (GAME_DIR / "style.css").read_text(encoding="utf-8")
    assert "min-height: 44px" in css and "[hidden] { display: none !important; }" in css and ":focus-visible" in css
    assert 'html[data-theme="light"]' in css and 'html[data-high-contrast="true"]' in css


def test_the_data_files_are_well_formed():
    changelog = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
    assert changelog and all(e["date"] and e["entry"] for e in changelog)
    sources = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
    assert sources["game"] == "terminal-logs" and len(sources["research"]) >= 2 and all(r["url"].startswith("https://") for r in sources["research"])
    svg = (ROOT / "icons" / "favicon-terminal-logs.svg").read_text(encoding="utf-8")
    assert svg.startswith("<svg") and "<image" not in svg and "data:" not in svg
