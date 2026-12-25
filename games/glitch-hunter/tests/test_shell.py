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
LOCAL = {p.stem for p in GAME_DIR.glob("*.py") if p.stem != "game"}      # the entry point is run last


def _modules():
    block = CORE.split("ENGINE_MODULES: [")[1].split("]")[0]
    return re.findall(r'"([a-z_0-9]+)\.py"', block)


def test_the_page_loads_every_engine_module_in_import_order():
    modules = _modules()
    assert set(modules) == LOCAL and len(modules) == len(set(modules))
    for path in GAME_DIR.glob("*.py"):
        for imported in re.findall(r"^import\s+([a-z_0-9]+)", path.read_text(encoding="utf-8"), flags=re.M):
            if imported in LOCAL and path.stem != "game":
                assert modules.index(imported) < modules.index(path.stem), "%s must load before %s" % (imported, path.stem)


def test_every_id_the_scripts_use_exists_in_the_page_and_ids_are_unique():
    ids = re.findall(r'(?<![-\w])id="([^"]+)"', HTML)
    assert len(ids) == len(set(ids))
    used = set(re.findall(r'\$\("([^"]+)"\)', APP))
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
    assert "glitchHunterRefresh" in APP and "glitchHunterRefresh" in (GAME_DIR / "game.py").read_text(encoding="utf-8")


def test_the_view_never_judges_a_rule_itself():
    for word in ("samestep", "offby", "solid_wall", "double_belt"):
        assert word not in APP, word


def test_keyboard_screen_reader_motion_and_effect_basics():
    assert 'class="skip-link"' in HTML and 'id="announce"' in HTML and 'aria-live="polite"' in HTML and 'id="room-describe"' in HTML
    css = (GAME_DIR / "style.css").read_text(encoding="utf-8")
    assert "min-height: 44px" in css and "[hidden] { display: none !important; }" in css and ":focus-visible" in css
    assert 'html[data-theme="light"]' in css and 'html[data-high-contrast="true"]' in css and 'data-reduced-motion="false"' in css
    settings = (GAME_DIR / "settings.js").read_text(encoding="utf-8")
    assert "glitch-hunter-text-scale" in settings and "glitch-hunter-reduced-motion" in settings
    for box in ("shift-checkbox", "stamp-checkbox", "autoplay-checkbox", "reduced-motion-checkbox"):
        assert box in HTML and box in settings


def test_the_data_files_are_well_formed():
    changelog = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
    assert changelog and all(e["date"] and e["entry"] for e in changelog)
    sources = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
    assert sources["game"] == "glitch-hunter" and all(r["url"].startswith("https://") and r["read"] for r in sources["research"])
    assert all(i["kind"] in ("book", "film", "game", "other", "show") for i in sources["inspiration"])
    assert any(o["title"] == "Generated sound (Web Audio)" for o in sources["other"])
    svg = (ROOT / "icons" / "favicon-glitch-hunter.svg").read_text(encoding="utf-8")
    assert svg.startswith("<svg") and "<image" not in svg and "data:" not in svg


def test_every_fact_on_the_about_page_has_its_source():
    import info
    sources = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
    listed = {r["url"]: r["read"] for r in sources["research"]}
    for fact in info.view()["facts"]:
        assert listed[fact["source"]["url"]] == fact["source"]["date_read"]
