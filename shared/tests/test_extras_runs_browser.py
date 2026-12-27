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


# States in the shape each game's own get_state() writes, enough for its run record.
CURRENT = {
    "undersleep": {"mode": "days", "char": "you", "runs": {"days:you": {"history": [
        {"day": 1, "stars": 1, "score": 40, "mood": 55, "energy": 60}, {"day": 2, "stars": 2, "score": 62, "mood": 60, "energy": 66}]}}},
    "sol": {"total_ticks": 90, "total_manual_clicks": 5, "current_planet": "Mars", "visited_bodies": ["Earth", "Mars"], "researched_nodes": ["a"]},
    "trade-empire": {"total_sales_count": 3, "total_profit": 120, "max_profit_ever": 60, "trade_posts": [], "unlocked_research": []},
    "pocket-bazaar": {"coins": 40, "day": {"number": 2, "served": 4, "best_streak": 3}},
    "lighthouse": {"run": {"night": 4, "reputation": 2, "oil": 90}, "meta": {"ships_passed": 9}},
    "last-line": {"run": {"wave": 5, "lives": 8, "gold": 100}},
    "canopy": {"total_income": 300, "standing_value": 120, "community_relations": 60, "total_replants": 2},
}
FINISHED = {
    "heist-committee": ({"history": [{"target": "the_affineur", "attempt": 1, "seed": 5, "cls": "clean", "net": 90, "fees": 30, "gear": []}]}, None),
    "signal": ({"days": {"2026-12-01:easy": {"mode": "easy", "kind": "daily", "result": "won", "pings_used": 4, "par": 5},
                         "2026-12-02:easy": {"mode": "easy", "kind": "daily", "result": "inprogress", "pings_used": 1}}}, None),
    "dead-reckoning": ({"meta": {"charts": {"open-01": {"best_error_nm": 2.5, "stars": 2, "attempts": 3},
                                            "open-02": {"attempts": 1}}}}, None),
    "canopy": ({}, ("canopy_my_forests_v1", [{"id": 1, "name": "Fern", "standing": 80, "series": {"standing": [10, 40, 80]}}])),
    "continuum": ({}, ("continuum-archive-v1", [{"era": "iron", "seasons": 30, "peak_population": 50, "peak_score": 71, "achievements": 4}])),
}


@pytest.mark.parametrize("slug", sorted(CURRENT))
def test_the_run_being_played_in_other_games(chromium, slug):
    harness = open_demo(chromium, slug=slug, init_scripts=[FAKE % json.dumps(CURRENT[slug])])
    page = harness.page
    page.wait_for_function("window.NoyvjRuns && window.NoyvjRuns.supported()")
    current = page.evaluate("window.NoyvjRuns.read().current")
    assert current["title"] == "This run" and len(current["metrics"]) >= 3, current
    page.evaluate("window.STATE = {}")
    assert page.evaluate("window.NoyvjRuns.read().current") is None, "nothing played, nothing to report"
    assert not harness.errors
    harness.close()


@pytest.mark.parametrize("slug", sorted(FINISHED))
def test_finished_runs_in_other_games(chromium, slug):
    state, local = FINISHED[slug]
    scripts = [FAKE % json.dumps(state)]
    if local:
        scripts.append("localStorage.setItem(%s, %s)" % (json.dumps(local[0]), json.dumps(json.dumps(local[1]))))
    harness = open_demo(chromium, slug=slug, init_scripts=scripts)
    page = harness.page
    page.wait_for_function("window.NoyvjRuns && window.NoyvjRuns.supported()")
    past = page.evaluate("window.NoyvjRuns.read().past")
    assert len(past) == 1 and past[0]["metrics"], past
    assert not harness.errors
    harness.close()


def test_the_current_continuum_settlement_has_a_line_to_judge(chromium):
    harness = open_demo(chromium, slug="continuum", init_scripts=[FAKE % fixture("continuum")])
    page = harness.page
    page.wait_for_function("window.NoyvjRuns && window.NoyvjRuns.supported()")
    page.evaluate("window.STATE.current_state.city.season = 3; window.STATE.current_state.city.trajectory = [[1,0,5,40],[1,0,6,55],[1,0,7,50]]")
    assert page.evaluate("window.NoyvjRuns.read().current.series.values") == [40, 55, 50]
    harness.close()


def test_a_report_with_no_turn_record_says_so(chromium):
    harness = open_demo(chromium, slug="pocket-bazaar", init_scripts=[FAKE % json.dumps(CURRENT["pocket-bazaar"])])
    page = harness.page
    page.wait_for_function("window.NoyvjReportCard && window.NoyvjRuns.supported()")
    page.evaluate("window.NoyvjReportCard.open()")
    assert "no turn-by-turn record" in page.inner_text("dialog .noyvj-nosteps")
    assert page.locator("dialog .noyvj-best").count() == 0
    harness.close()
