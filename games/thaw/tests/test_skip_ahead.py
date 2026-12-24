"""R4-THMO-9: Skip ahead three rounds, buying what was bought before, with one summary at the end."""

import json

import pytest

from test_phone_tabs import _phone


def test_it_plays_three_rounds_with_the_last_choices(game_env):
    m = game_env.module
    game_env.elements["preserve-invest-button"].dispatch("click")
    game_env.advance_round()
    assert m.region.last_buys == {"preserve": 1} and m.region.round_buys == {}
    assert "Region A: 1 Preservation" in m.skip_plan_text()
    start = m.region.round_number
    summary = json.loads(m.skip_ahead())
    assert summary["ran"] == 3 and summary["to"] == start + 3 == m.region.round_number
    assert m.region.capacity["preserve"] == 4
    assert summary["rows"][0]["bought"] == "3 Preservation"
    assert summary["rows"][1]["bought"] == "nothing"


def test_this_rounds_purchases_are_the_plan_and_are_not_doubled(game_env):
    m = game_env.module
    game_env.elements["b-monitor-invest-button"].dispatch("click")
    summary = json.loads(m.skip_ahead())
    assert m.region_b.capacity["monitor"] == 3
    assert summary["rows"][1]["bought"] == "2 Monitoring"


def test_skipping_matches_pressing_the_buttons_and_nothing_bought_only_advances(game_env):
    m = game_env.module
    assert "only advances" in m.skip_plan_text()
    summary = json.loads(m.skip_ahead())
    assert summary["ran"] == 3 and all(row["bought"] == "nothing" for row in summary["rows"])
    assert m.region.capacity == {"output": 0, "preserve": 0, "monitor": 0}


def test_the_save_is_unchanged_and_a_loaded_game_forgets_other_games_choices(game_env):
    m = game_env.module
    game_env.elements["preserve-invest-button"].dispatch("click")
    game_env.advance_round()
    saved = m.get_state()
    assert "last_buys" not in saved["region"] and "round_buys" not in saved["region"]
    m.load_state(saved)
    assert m.region.last_buys == {} and m.region.round_buys == {}


def test_the_button_and_the_summary_on_a_phone(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = _phone(p, base)
        page.click("#preserve-invest-button")
        assert "1 Preservation" in page.inner_text("#skip-ahead-plan")
        page.click("#skip-ahead-button")
        assert page.is_visible("#skip-sheet")
        assert page.inner_text("#skip-title") == "Skipped 3 rounds"
        assert page.locator(".skip-card").count() == 3
        assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1
        page.keyboard.press("Escape")
        assert page.is_hidden("#skip-sheet")
        assert page.evaluate("document.activeElement.id") == "skip-ahead-button"
        assert not page.page_errors, page.page_errors
        state = page.evaluate("() => JSON.stringify(window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries}))")
        page.evaluate("s => window.pyodide.globals.get('load_state')(window.pyodide.toPy(JSON.parse(s)))", state)
        assert "1 Preservation" in page.evaluate("window.pyodide.globals.get('skip_plan_text')()")  # remembered on this device
        page.set_viewport_size({"width": 1280, "height": 800})
        assert not page.is_visible("#skip-ahead-button")
        browser.close()
