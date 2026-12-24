"""The page is plain files with no build step, so the easy mistakes are a module the page forgets to load or an id the script expects that
the HTML lacks. Catch both, and keep the About page, sources and changelog honest and the colours readable."""

import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = "".join((GAME_DIR / n).read_text(encoding="utf-8") for n in ("app.js", "app-case.js", "app-panels.js"))
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
LOCAL = {p.stem for p in GAME_DIR.glob("*.py") if p.stem != "game"}      # the entry point is run last


def _modules():
    block = APP.split("ENGINE_MODULES = [")[1].split("]")[0]
    return re.findall(r'"([a-z_0-9]+)\.py"', block)


def _ids():
    return set(re.findall(r'(?<![-\w])id="([^"]+)"', HTML))


def test_the_page_loads_every_engine_module_in_import_order():
    modules = _modules()
    assert set(modules) == LOCAL
    for path in GAME_DIR.glob("*.py"):
        for imported in re.findall(r"^(?:from|import)\s+([a-z_0-9]+)", path.read_text(encoding="utf-8"), flags=re.M):
            if imported in LOCAL and path.stem != "game":
                assert modules.index(imported) < modules.index(path.stem), "%s must load before %s" % (imported, path.stem)


def test_the_save_contract_the_widget_needs():
    text = (GAME_DIR / "game.py").read_text(encoding="utf-8")
    for name in ("def handle(", "def get_state(", "def load_state("):
        assert name in text
    assert "window.pyodide = pyodide" in APP and 'globals.get("get_state")' in APP and 'globals.get("load_state")' in APP
    assert "aiMistakesRefresh" in text and "window.aiMistakesRefresh" in APP
    assert '<script src="../../shared/save-widget.js" data-game-id="ai-mistakes"></script>' in HTML


def test_every_id_the_scripts_use_exists_once():
    ids = _ids()
    used = set(re.findall(r'\$\("([^"$+]+)"\)', APP))
    assert used and used <= ids, sorted(used - ids)
    for name in ("cases", "guide", "changelog", "settings", "info-page"):
        assert name + "-panel" in ids and name + "-toggle-button" in ids
    every = re.findall(r'(?<![-\w])id="([^"]+)"', HTML)
    assert len(every) == len(set(every))


def test_settings_js_finds_its_controls():
    text = (GAME_DIR / "settings.js").read_text(encoding="utf-8")
    used = set(re.findall(r'getElementById\("([^"]+)"\)', text)) | set(re.findall(r'on\("([^"]+)"', text))
    assert used and used <= _ids(), sorted(used - _ids())
    assert "ai-mistakes-" in text and "teach" not in text.lower()


def test_tutorial_steps_point_at_things_that_exist():
    selectors = re.findall(r'selector:\s*"#([^"\s]+)"', APP)
    assert len(selectors) >= 8 and set(selectors) <= _ids()


def test_every_file_the_page_links_exists_and_the_standard_includes_are_there():
    for ref in re.findall(r'(?:src|href)="((?!https?:|#)[^"]+)"', HTML):
        assert (GAME_DIR / ref.split("?")[0]).resolve().exists(), ref
    for name in ("theme.js", "lite-mode.js", "error-boundary.js", "perf-mark.js", "debug-overlay.js", "info-footer.js", "a11y.css",
                 "touch-targets.css", "lite-mode.css", "opening-screen.js", "tutorial.js", "confirm-dialog.js", "keyboard-shortcuts.js",
                 "whats-new-banner.js", "hint-ladder.js", "goals-panel.js", "last-played.js", "hub-auth.js"):
        assert "shared/" + name in HTML, name


def test_no_image_or_audio_files_and_no_dice_in_the_page():
    assert [p.name for p in GAME_DIR.rglob("*") if p.suffix.lower() in (".png", ".jpg", ".gif", ".webp", ".mp3", ".ogg", ".wav")] == []
    for banned in ("Math.random", "setInterval", "Audio(", "new Image"):
        assert banned not in APP, banned


def test_the_view_scripts_hold_no_rules():
    for banned in ("c.truth", "case.kind", "choices.indexOf", "conf >=", "conf <"):
        assert banned not in APP, banned


def test_state_is_never_told_by_colour_alone():
    for needle in ('"Removed"', '"Label changed (was "', '"Hint: look here"', '"Tried"', '"Not checked"', '"Checked: "'):
        assert needle in APP, needle
    for needle in (".tile.removed", "text-decoration: line-through", ".wall-card.filled { border: 4px double", ".tile.hinted { border: 4px dashed"):
        assert needle in CSS, needle


def test_keyboard_keys_are_wired():
    for needle in ('key === "f"', 'key === "m"', 'key === "w"', 'key === "h"', 'key === "r"', 'key === "n"', 'key === "p"', 'key <= "4"'):
        assert needle in APP, needle


def _lum(value):
    value = value.lstrip("#")
    lin = []
    for i in (0, 2, 4):
        c = int(value[i:i + 2], 16) / 255.0
        lin.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _theme(start):
    return dict(re.findall(r"(--[a-z-]+):\s*(#[0-9a-fA-F]{6})", CSS.split(start)[1].split("}")[0]))


def test_text_colours_have_enough_contrast_in_both_themes():
    for name, theme in (("dark", _theme(":root {")), ("light", _theme('html[data-theme="light"] {'))):
        for fg, bgs in (("--text", ("--bg", "--panel", "--surface", "--chip-bg", "--btn")), ("--muted", ("--bg", "--panel", "--surface", "--chip-bg")),
                        ("--accent", ("--bg", "--panel", "--surface")), ("--on-primary", ("--btn-primary",)), ("--focus", ("--bg", "--panel"))):
            for bg in bgs:
                assert _contrast(theme[fg], theme[bg]) >= 4.5, (name, fg, bg)


def test_about_facts_are_dated_and_listed_in_the_sources():
    import fieldguide
    import info
    sources = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
    listed = {s["url"] for s in sources["research"]}
    used = {f["source"]["url"] for f in info.view()["facts"]} | {s["url"] for page in fieldguide.PAGES.values() for s in page[4]}
    used.add(info.view()["live"]["url"])
    assert used <= listed, used - listed
    for item in sources["research"]:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", item["read"]) and item["url"].startswith("https://") and item["note"]
    assert sources["game"] == "ai-mistakes" and "invented" in info.view()["framing"] and "does not claim" in info.view()["framing"]


def test_changelog_and_register_are_well_formed():
    for entry in json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", entry["date"]) and len(entry["entry"]) > 40
    reg = json.loads((GAME_DIR / "register.json").read_text(encoding="utf-8"))
    assert reg["name"] == "AI Mistakes" and reg["tags"] and reg["smoke_actions"]


def test_the_register_smoke_actions_are_all_answered():
    import game
    from play import fresh
    fresh()
    for request in json.loads((GAME_DIR / "register.json").read_text(encoding="utf-8"))["smoke_actions"]:
        assert "error" not in json.loads(game.handle(json.dumps(request))), request
