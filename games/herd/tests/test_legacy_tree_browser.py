"""GF-2 in the real page: the legacy tree is drawn with the shared skill-tree component and buying a node works."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import open_game  # noqa: E402

LOAD = """(() => {
  const state = window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries});
  state.generation = 2; state.legacy_points = 3;
  const d = window.pyodide.toPy(state);
  window.pyodide.globals.get('load_state')(d);
})()"""


def test_legacy_tree_draws_nine_nodes_and_buying_lowers_the_points(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate(LOAD)
        page.wait_for_selector("#succession-panel", state="visible")
        page.wait_for_function("document.querySelectorAll('#legacy-tree .noyvj-st-node').length === 9")
        assert "Legacy points: 3" in page.inner_text("#succession-display")
        page.click("#perk-family-savings-button")
        page.wait_for_function("document.getElementById('succession-display').innerText.includes('Legacy points: 2')")
        page.wait_for_function("document.querySelectorAll('#legacy-tree .noyvj-st-node--owned').length === 1")
        assert page.errors == []
        browser.close()
