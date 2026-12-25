"""The page is plain files with no build step, so the easy mistakes are a module the page forgets to load or an id the
script expects that the HTML lacks. Catch both here, along with colour contrast and the data files."""

import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parents[1]
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
CORE = (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8")
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
LOCAL = {p.stem for p in GAME_DIR.glob("*.py") if p.stem != "game"}


def _list(name, ending):
    block = CORE.split(name + ": [")[1].split("]")[0]
    return re.findall(r'"([a-z_0-9]+)\.%s"' % ending, block)


def test_the_page_loads_every_engine_module_in_import_order():
    modules = _list("ENGINE_MODULES", "py")
    assert set(modules) == LOCAL and len(modules) == len(set(modules))
    assert _list("DATA_FILES", "json") == ["deeds"]
    for path in GAME_DIR.glob("*.py"):
        for imported in re.findall(r"^import\s+([a-z_0-9]+)", path.read_text(encoding="utf-8"), flags=re.M):
            if imported in LOCAL:
                assert imported in modules, "%s imports %s" % (path.name, imported)
                if path.stem != "game":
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
                 "lite-mode.js", "error-boundary.js", "info-footer.js", "achievement-share.js", "a11y.css", "touch-targets.css", "sfx.js", "difficulty.js"):
        assert "shared/" + name in HTML, name
    assert "window.pyodide = pyodide" in APP and 'globals.get("get_state")' in APP and 'globals.get("load_state")' in APP
    assert "sharedStationRefresh" in APP and "sharedStationRefresh" in (GAME_DIR / "game.py").read_text(encoding="utf-8")


def test_the_reading_of_other_games_never_writes_or_posts():
    assert not re.search(r"method\s*:", APP)
    for key in re.findall(r"A\.lsSet\(([^,]+),", APP):
        assert key in ("A.STORE_KEY", "A.BACKUP_KEY", "A.BEFORE_NEW_KEY"), key
    assert "localStorage.removeItem" not in APP


def test_keyboard_and_screen_reader_basics():
    assert 'class="skip-link"' in HTML and 'id="announce"' in HTML and 'aria-live="polite"' in HTML
    for field in ("visit-input", "wave-input", "card-link", "reply-link", "wave-select", "name-adjective", "name-noun"):
        assert re.search(r"<label[^>]*>[^\n]*id=\"%s\"" % field, HTML), field
    assert "min-height: 44px" in CSS and "[hidden] { display: none !important; }" in CSS and ":focus-visible" in CSS
    assert 'html[data-theme="light"]' in CSS and 'html[data-high-contrast="true"]' in CSS


def _luminance(colour):
    channels = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _ratio(a, b):
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_text_contrast_in_both_themes():
    for block in (CSS.split(":root {")[1].split("}")[0], CSS.split('html[data-theme="light"] {')[1].split("}")[0]):
        v = dict(re.findall(r"--([a-z-]+): (#[0-9a-f]{6})", block))
        pairs = [("text", "surface"), ("muted", "surface"), ("text", "btn"), ("accent", "surface"), ("warn", "surface"),
                 ("on-primary", "btn-primary"), ("room-lit-text", "room-lit"), ("text", "room-dark"), ("muted", "btn")]
        for fore, back in pairs:
            assert _ratio(v[fore], v[back]) >= 4.5, (fore, back, _ratio(v[fore], v[back]))


def test_the_data_files_are_well_formed():
    changelog = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]
    assert changelog and all(e["date"] and e["entry"] for e in changelog)
    sources = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
    assert sources["game"] == "shared-station" and all(r["url"].startswith("https://") for r in sources["research"])
    svg = (ROOT / "icons" / "favicon-shared-station.svg").read_text(encoding="utf-8")
    assert svg.startswith("<svg") and "<image" not in svg and "data:" not in svg
