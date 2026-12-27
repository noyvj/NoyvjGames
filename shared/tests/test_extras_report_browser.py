"""R4-XG-4 run report card, R4-XG-3 compare two runs, R4-XG-8 try next."""

import json

import pytest

from extras_support import open_demo, open_tools

FAKE = "window.pyodide = {globals: {get: (n) => n === 'get_state' ? () => window.STATE : null}}; window.STATE = %s;"
STATE = {"round_number": 6, "funds": 50, "clean_fraction_log": [0.2, 0.5, 0.4, 0.1, 0.3], "emissions": 90,
         "career": {"history": [{"scenario": "standard", "grade": "C", "score": 40, "rounds": 25, "funds": 10,
                                 "emissions": 900, "streak": 2, "brownouts": 3, "r90": None, "clean": [10, 20]}]}}


def open_grid(chromium, size=(1280, 800), extra=()):
    harness = open_demo(chromium, slug="grid", size=size, init_scripts=[FAKE % json.dumps(STATE)] + list(extra))
    harness.page.wait_for_function("window.NoyvjRuns && window.NoyvjReportCard && window.NoyvjCompare && window.NoyvjNext")
    return harness


@pytest.mark.parametrize("size", [(360, 740), (1280, 800)])
def test_the_card_names_the_best_and_worst_moment_and_choices_to_redo(chromium, size):
    harness = open_grid(chromium, size)
    page = harness.page
    open_tools(harness)
    page.click("#noyvj-tool-report")
    assert page.text_content(".noyvj-best") == "Round 1: clean share of power (%) went up from 20 to 50."
    assert page.text_content(".noyvj-worst") == "Round 3: clean share of power (%) went down from 40 to 10."
    assert page.eval_on_selector_all(".noyvj-redo li", "n => n.length") == 2
    page.wait_for_selector(".noyvj-next-link")                       # and somewhere to go next
    assert page.evaluate("document.documentElement.scrollWidth") <= size[0]
    page.click("#noyvj-keep-run")
    page.fill("dialog .noyvj-note", "no coal this time")
    page.press("dialog .noyvj-note", "Tab")
    page.click("#noyvj-compare-from-report")
    page.select_option("#noyvj-compare-a", "now")
    page.select_option("#noyvj-compare-b", label="Finished run 1: standard, grade C")
    cells = page.eval_on_selector_all("dialog table tr", "t => t.map(r => Array.from(r.cells).map(c => c.textContent))")
    funds = [row for row in cells if row[0] == "Funds"][0]
    assert funds[1:] == ["50", "\u2014", "differs"]
    best = [row for row in cells if row[0].endswith("best point")][0]
    assert best[1:] == ["50", "20", "A better by 30"]
    assert page.eval_on_selector_all("tr.noyvj-differs", "n => n.length") > 2
    assert "no coal this time" in page.text_content("#noyvj-compare-a")
    assert not harness.errors
    harness.close()


def test_a_level_series_and_a_run_with_nothing_to_redo(chromium):
    harness = open_grid(chromium)
    out = harness.page.evaluate("""[window.NoyvjReportCard.analyse({series: {label: 'Damage', step: 'event', better: 'lower',
      kind: 'level', values: [0, 30, 10]}, actions: {1: 'faced a flood'}}),
      window.NoyvjReportCard.analyse({series: {label: 'Wellbeing', step: 'round', better: 'higher', values: [1, 2, 3]}})]""")
    assert out[0]["worst"] == "Event 1: damage of 30 (you faced a flood)." and out[0]["best"] == "Event 2: damage of 10."
    assert out[1]["worst"] is None and out[1]["redo"] == []
    harness.close()


def test_a_finished_run_is_offered_once_and_the_offer_can_be_switched_off(chromium):
    harness = open_grid(chromium, (360, 740))
    page = harness.page
    page.wait_for_timeout(1200)                                      # the first look at the past runs
    page.evaluate("""window.STATE.career.history.push({scenario: 'standard', grade: 'A', score: 80, clean: [10, 90]})""")
    page.click("h1")
    page.wait_for_selector("#noyvj-report-offer-open")
    page.click("#noyvj-report-offer-open")
    assert page.eval_on_selector("#noyvj-report-run", "s => s.options[s.selectedIndex].text").startswith("Finished run 2")
    page.click("dialog .noyvj-close")
    open_tools(harness)
    page.click("#noyvj-toggle-reportoffer")
    page.click("dialog .noyvj-close")
    page.evaluate("""window.STATE.career.history.push({scenario: 'standard', grade: 'B', score: 70, clean: [10, 80]})""")
    page.click("h1")
    page.wait_for_timeout(1300)
    assert page.query_selector("#noyvj-report-offer") is None
    harness.close()


def test_a_game_without_run_records_offers_only_try_next(chromium):
    harness = open_demo(chromium, init_scripts=["localStorage.setItem('last-played:sol', '5')"])
    page = harness.page
    page.wait_for_function("!!window.NoyvjNext && !!window.NoyvjCompare && !!window.NoyvjReportCard")
    open_tools(harness)
    assert page.query_selector("#noyvj-tool-report") is None and page.query_selector("#noyvj-tool-compare") is None
    page.click("#noyvj-tool-next")
    link = page.wait_for_selector(".noyvj-next-link")
    assert link.get_attribute("href").startswith("http://harness.test/games/")
    order = page.evaluate("""window.NoyvjNext.ranked([{slug: 'a', tags: ['space', 'quick']}, {slug: 'b', tags: ['quick']},
      {slug: 'c', tags: ['space']}, {slug: 'sol', tags: ['space']}], 'a').map((r) => r.game.slug)""")
    assert order == ["c", "b", "sol"]
    assert not harness.errors
    harness.close()
