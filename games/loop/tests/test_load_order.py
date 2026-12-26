"""QA-4: the page paints without waiting for the CDN, and the sources download while Pyodide does."""

from pathlib import Path

GAME_DIR = Path(__file__).resolve().parents[1]
TAG = '/full/pyodide.js"></script>'


def test_the_pyodide_script_never_blocks_the_head():
    for name in ("index.html", "pc.html"):
        html = (GAME_DIR / name).read_text(encoding="utf-8")
        assert html.count(TAG) == 1
        assert html.index("<body") < html.index(TAG) < html.index('<script src="boot.js">'), name


def test_the_sources_are_asked_for_before_pyodide_has_loaded():
    boot = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
    main = boot[boot.index("async function main()"):]
    assert main.index('fetchText("game.py")') < main.index("await loadPyodide()")
    assert main.index("const sources = ") < main.index("await loadPyodide()")
