"""R4-XG-5: a text view of boards, drawn scenes, canvases and the numbers on screen."""

import pytest

from conftest import ROOT
from extras_support import open_demo, open_tools

BODY = """<style>#plot-grid { display: grid; grid-template-columns: repeat(3, 60px); } #plot-grid button { height: 40px; }</style>
<section><h2>Forest</h2><div id="plot-grid">
<button aria-label="A1 forest">F</button><button>Bare</button><button aria-label="C1 pond"></button>
<button>a</button><button>b</button><button></button></div></section>
<svg width="200" height="100" aria-label="Harbour map"><circle cx="20" cy="20" r="9"><title>Lighthouse on the point</title></circle>
<text x="50" y="50">Old pier</text></svg>
<canvas width="200" height="100" aria-label="A chart of three colonies"></canvas>
<p id="round-display">Round 7</p>"""


@pytest.mark.parametrize("size", [(360, 740), (1280, 800)])
def test_boards_become_tables_and_drawings_become_lists(chromium, size):
    harness = open_demo(chromium, body=BODY, size=size)
    page = harness.page
    open_tools(harness)
    page.click("#noyvj-tool-textview")
    rows = page.eval_on_selector_all("dialog table tr", "t => t.map(r => Array.from(r.cells).map(c => c.textContent))")
    assert rows == [["", "Column 1", "Column 2", "Column 3"], ["Row 1", "A1 forest", "Bare", "C1 pond"], ["Row 2", "a", "b", "empty"]]
    text = page.text_content("dialog")
    for wanted in ("Forest", "Harbour map", "Lighthouse on the point", "Old pier", "A chart of three colonies", "Round 7"):
        assert wanted in text, wanted
    assert page.evaluate("document.documentElement.scrollWidth") <= size[0]
    assert not harness.errors
    harness.close()


def test_a_game_can_describe_its_own_picture(chromium):
    harness = open_demo(chromium)
    page = harness.page
    page.wait_for_function("!!window.NoyvjTextView")
    page.evaluate("window.NoyvjTextView.add(() => ({title: 'Coast', lines: ['Two houses flooded.']}))")
    assert page.evaluate("window.NoyvjTextView.describe()[0].lines[0]") == "Two houses flooded."
    harness.close()


FAKE = "window.pyodide = {globals: {get: (n) => n === 'get_state' ? () => window.STATE : null}}; window.STATE = %s;"


@pytest.mark.parametrize("slug", ["grid", "loop", "drift", "thaw", "tide", "aftermath", "trade-empire", "continuum", "sol",
                                  "last-line", "lighthouse"])
def test_scene_words_come_from_a_real_saved_game(chromium, slug):
    saved = (ROOT / "shared" / "tests" / "fixtures" / "saves" / f"{slug}.json").read_text(encoding="utf-8")
    harness = open_demo(chromium, slug=slug, init_scripts=[FAKE % saved])
    page = harness.page
    page.wait_for_function("window.NoyvjTextAdapters && window.NoyvjRuns")
    first = page.evaluate("window.NoyvjTextView.describe()[0]")
    assert first["title"] == "The scene in words" and first["lines"], first
    assert not [line for line in first["lines"] if "undefined" in line or "NaN" in line or "[object" in line], first
    page.evaluate("window.STATE = null")
    assert page.evaluate("window.NoyvjTextAdapters.describe(%r, window.NoyvjRuns.state())" % slug) is None
    assert not harness.errors
    harness.close()
