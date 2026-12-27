"""R4-XG-14 run notes, and the run records the report card and comparison read (shared/runs.js, run-adapters.js)."""

import json

import pytest

from conftest import ROOT
from extras_support import open_demo, open_tools

# A stand-in for Pyodide: get_state() returns a saved state.
FAKE = "window.pyodide = {globals: {get: (n) => n === 'get_state' ? () => window.STATE : null}}; window.STATE = %s;"


def fixture(slug):
    return (ROOT / "shared" / "tests" / "fixtures" / "saves" / f"{slug}.json").read_text(encoding="utf-8")


@pytest.mark.parametrize("slug", ["herd", "thaw", "tide", "drift", "grid", "loop", "aftermath"])
def test_each_adapter_reads_a_real_saved_game(chromium, slug):
    harness = open_demo(chromium, slug=slug, init_scripts=[FAKE % fixture(slug)])
    page = harness.page
    page.wait_for_function("window.NoyvjRuns && window.NoyvjRuns.supported()")
    current = page.evaluate("window.NoyvjRuns.read().current")
    assert current and current["title"] == "This run" and len(current["metrics"]) >= 3, current
    assert current["series"] and len(current["series"]["values"]) >= 2, current
    page.evaluate("window.STATE = null")
    assert page.evaluate("window.NoyvjRuns.read().current") is None
    assert not harness.errors
    harness.close()


def test_finished_grid_and_loop_runs_and_kept_copies(chromium):
    state = json.loads(fixture("grid"))
    state["career"]["history"] = [{"scenario": "standard", "grade": "B", "score": 61.2, "rounds": 25, "funds": 40,
                                   "emissions": 900, "streak": 4, "brownouts": 1, "r90": None, "clean": [10, 60, 40]}]
    harness = open_demo(chromium, slug="grid", init_scripts=[FAKE % json.dumps(state)])
    page = harness.page
    page.wait_for_function("window.NoyvjRuns && window.NoyvjRuns.supported()")
    past = page.evaluate("window.NoyvjRuns.read().past")
    assert past[0]["title"].startswith("Finished run 1") and past[0]["series"]["values"] == [10, 60, 40]
    page.evaluate("window.NoyvjRuns.keep(window.NoyvjRuns.read().current)")
    page.reload()
    page.wait_for_function("window.NoyvjRuns && window.NoyvjRuns.supported()")
    assert [r["source"] for r in page.evaluate("window.NoyvjRuns.list()")] == ["now", "finished", "kept"]
    harness.close()


def test_a_note_on_a_save(chromium):
    harness = open_demo(chromium, init_scripts=["localStorage.setItem('savecode:demo', 'ABCD-2345')"], size=(360, 740))
    page = harness.page
    open_tools(harness)
    page.click("#noyvj-tool-savenote")
    page.fill("dialog .noyvj-note", "  trying   no coal ")
    page.press("dialog .noyvj-note", "Tab")
    assert page.evaluate("window.NoyvjRuns.noteForCode('ABCD-2345')") == "trying no coal"
    page.click("dialog .noyvj-close")
    open_tools(harness)
    page.click("#noyvj-tool-savenote")
    assert page.input_value("dialog .noyvj-note") == "trying no coal"
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
    harness.close()
