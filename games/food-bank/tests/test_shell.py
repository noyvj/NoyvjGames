"""The page is plain files with no build step: every engine module is loaded in import order, every id the scripts use exists, the kit is wired and
sources are recorded."""

import json
import re
from pathlib import Path

import info

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parents[1]
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
CORE = (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8")
LOCAL = {p.stem for p in GAME_DIR.glob("*.py") if p.stem != "game"}


def read(name):
    return (GAME_DIR / name).read_text(encoding="utf-8")


def modules():
    return re.findall(r'"([a-z_0-9]+)\.py"', CORE.split("ENGINE_MODULES: [")[1].split("]")[0])


def test_the_page_loads_every_engine_module_in_import_order():
    listed = modules()
    assert set(listed) == LOCAL and len(listed) == len(set(listed))
    for path in GAME_DIR.glob("*.py"):
        for imported in re.findall(r"^import\s+([a-z_0-9]+)", path.read_text(encoding="utf-8"), flags=re.M):
            if imported in LOCAL and path.stem != "game":
                assert listed.index(imported) < listed.index(path.stem), "%s must load before %s" % (imported, path.stem)


def test_every_id_the_scripts_use_exists_in_the_page_and_ids_are_unique():
    ids = re.findall(r'(?<![-\w])id="([^"]+)"', HTML)
    assert len(ids) == len(set(ids))
    used = set(re.findall(r'\$\("([\w-]+)"\)', APP))
    assert used and used <= set(ids), sorted(used - set(ids))


def test_every_file_the_page_links_exists():
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', HTML):
        if ref == "pc.html":
            continue
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref


def test_the_shared_kit_is_wired():
    for name in ("save-widget.js", "opening-screen.js", "tutorial.js", "confirm-dialog.js", "keyboard-shortcuts.js", "whats-new-banner.js",
                 "theme.js", "lite-mode.js", "error-boundary.js", "info-footer.js", "achievement-share.js", "a11y.css", "touch-targets.css",
                 "sfx.js", "difficulty.js"):
        assert "shared/" + name in HTML, name
    assert "window.pyodide = pyodide" in APP and 'globals.get("get_state")' in APP and 'globals.get("load_state")' in APP
    assert "foodBankRefresh" in APP and "foodBankRefresh" in read("game.py")
    assert 'href="#week-panel"' in HTML and 'aria-live="polite"' in HTML


def test_the_page_never_judges_a_box_itself():
    for word in ("allocate(", "needs_of", "DIETS"):
        assert word not in APP, word


def test_display_settings_light_theme_and_motion():
    css = read("style.css")
    assert "min-height: 44px" in css and "[hidden] { display: none !important; }" in css and ":focus-visible" in css
    assert 'html[data-theme="light"]' in css and 'html[data-high-contrast="true"]' in css and 'data-reduced-motion="false"' in css
    settings = read("settings.js")
    for key in ("food-bank-text-scale", "food-bank-reduced-motion", "food-bank-high-contrast", "food-bank-glow", "food-bank-pop"):
        assert '"%s"' % key in settings
    for box in ("glow-checkbox", "pop-checkbox", "reduced-motion-checkbox"):
        assert box in HTML and box in settings


def test_every_fact_names_a_source_that_is_recorded():
    recorded = {s["url"] for s in json.loads(read("sources.json"))["research"]}
    view = info.view()
    assert len(view["facts"]) == 6 and all(2 <= len(c) <= 3 for c in view["facts"])
    for fact in [f for season in view["facts"] for f in season]:
        assert fact["source"]["url"] in recorded and fact["source"]["date_read"]
    for live in view["live"]:
        assert live["url"] in recorded and live["api"].startswith("https://en.wikipedia.org/api/")


def test_the_data_files_are_well_formed():
    changelog = json.loads(read("changelog.json"))["changelog"]
    assert changelog and all(e["date"] and e["entry"] for e in changelog)
    sources = json.loads(read("sources.json"))
    assert sources["game"] == "food-bank" and all(r["url"].startswith("https://") for r in sources["research"])
    assert any(o["title"] == "Generated sound (Web Audio)" for o in sources["other"])
    assert all(i["kind"] in ("book", "film", "game", "other", "show") for i in sources["inspiration"])
    svg = (ROOT / "icons" / "favicon-food-bank.svg").read_text(encoding="utf-8")
    assert svg.startswith("<svg") and "<image" not in svg and "data:" not in svg
