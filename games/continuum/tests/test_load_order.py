"""QA-4: the page paints without waiting for the CDN, and the sources download while Pyodide does."""

from .pagefiles import GAME_DIR

PYODIDE = '/full/pyodide.js"></script>'
THREE = '/three.min.js"></script>'


def test_the_cdn_scripts_never_block_the_head():
    for name in ("index.html", "pc.html"):
        html = (GAME_DIR / name).read_text(encoding="utf-8")
        for tag in (PYODIDE, THREE):
            assert html.count(tag) == 1, (name, tag)
            assert html.index("<body") < html.index(tag) < html.index('<script src="boot.js">'), (name, tag)
        assert html.index(THREE) < html.index('<script src="render3d.js">'), name


def test_the_sources_are_asked_for_before_pyodide_has_loaded():
    boot = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
    main = boot[boot.index("async function main()"):]
    load = main.index("await loadPyodide()")
    assert main.index("const sources = ") < load
    assert main.index('"game.py"') < load
