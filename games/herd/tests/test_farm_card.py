"""F-4: the shareable farm card. farm_card_json() holds what farm-card.js draws; the browser test saves the picture."""
import json

import pytest


def card(env):
    return json.loads(env.module.farm_card_json())


def test_the_card_carries_the_gauge_trend_score_levers_and_achievements(game_env):
    for _ in range(3):
        game_env.grow_herd()
    game_env.invest_decoupling("feed")
    for _ in range(4):
        game_env.advance_round()
    data = card(game_env)
    farm = game_env.farm
    assert data["round"] == farm.round_number and data["herd"] == 3
    assert data["coupling"] == farm.coupling_ratio() < data["base_coupling"]
    assert data["history"][0] == 0 and data["history"][-1] == farm.methane
    assert data["score"] == farm.score() and data["baseline"] == farm.counterfactual_score()
    assert ["Feed additives", 1] in data["levers"] and len(data["levers"]) == 8
    earned, total = data["achievements"]
    assert 0 < earned < total
    assert data["note"] == ""


def test_a_long_history_is_thinned_and_keeps_its_last_point(game_env):
    game_env.farm.methane_history = [float(i) for i in range(451)]
    history = card(game_env)["history"]
    assert len(history) <= game_env.module.FARM_CARD_HISTORY_POINTS + 1 and history[-1] == 450.0


def test_a_blind_run_keeps_the_baseline_off_the_card(game_env):
    game_env.elements["blind-run-checkbox"].checked = True
    game_env.elements["blind-run-checkbox"].dispatch("click", None)
    assert card(game_env)["baseline"] is None


def test_the_report_card_has_the_save_button(game_env):
    game_env.toggle_report_card()
    html = game_env.elements["report-card-panel"].innerHTML
    assert "data-farm-card" in html and 'id="farm-card-status"' in html


def test_the_button_saves_a_png_in_the_browser(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    from browser_helpers import open_game
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("#grow-herd-button")
        page.evaluate("document.getElementById('report-card-toggle-button').click()")
        page.wait_for_selector("[data-farm-card]", state="attached")
        with page.expect_download() as info:
            page.evaluate("document.querySelector('[data-farm-card]').click()")
        download = info.value
        assert download.suggested_filename == "herd-farm-card-round-1.png"
        assert open(download.path(), "rb").read(8) == b"\x89PNG\r\n\x1a\n"
        assert page.errors == []
        browser.close()
