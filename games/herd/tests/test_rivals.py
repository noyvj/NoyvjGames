"""GF-4: the rival ranches. Opt-in; Barry and Olive are deterministic strategies played to your round; winnable; wins
are kept and saved only when there is something to save. The community median row is page code (browser test)."""
import json

import pytest


def turn_on(env, on=True):
    env.module.set_mode("rivals", on)
    env.module.render()


def test_off_by_default_and_the_save_is_unchanged(game_env):
    g = game_env.module
    assert game_env.farm.rivals_enabled is False
    assert g.standings() == [] and game_env.elements["rival-strip"].hidden is True
    state = g.get_state()
    assert "rivals_enabled" not in state and "rivals_beaten" not in state


def test_turning_it_on_shows_both_rivals_at_your_round(game_env):
    turn_on(game_env)
    g = game_env.module
    strip = game_env.elements["rival-strip"]
    assert strip.hidden is False
    assert "Big Ag Barry" in strip.innerHTML and "Organic Olive" in strip.innerHTML and "round 1" in strip.innerHTML
    for _ in range(6):
        game_env.advance_round()
    assert "round 7" in strip.innerHTML
    barry, olive = (row[1] for row in g.standings())
    assert barry["herd"] > olive["herd"] == g.OLIVE_HERD
    assert barry["methane"] > olive["methane"] > 0
    assert "data-act=\"toggle:rivals\" checked" in game_env.elements["rivals-box"].innerHTML


def test_rivals_are_the_same_every_time_and_ignore_the_daily_perk(game_env):
    g = game_env.module
    first = g.simulate("barry", 12)
    g.pick_daily(g.daily_pair(g.today())[0])
    g._cache.clear()
    assert g.simulate("barry", 12) == first
    assert game_env.module.daily_boon is not None


def test_a_farm_can_lead_both_rivals_and_the_win_is_kept(game_env):
    g = game_env.module
    turn_on(game_env)
    farm = game_env.farm
    for _ in range(40):
        for measure in ("feed", "caps", "capture"):
            while farm.decoupling_investment[measure] < 3 and farm.funds - farm.decoupling_cost(measure) > 40:
                farm.invest_decoupling(measure)
        while farm.herd_size < 10 and farm.funds - farm.grow_herd_cost() > 20:
            farm.grow_herd()
        while farm.plant_pivot_investment < 12 and farm.funds > 150:
            farm.invest_plant_pivot()
        farm.advance_round()
        g.render()
    assert sorted(g.rivals_beaten) == ["barry", "olive"]
    saved = json.loads(json.dumps(g.get_state()))
    assert saved["rivals_enabled"] is True and sorted(saved["rivals_beaten"]) == ["barry", "olive"]
    # a save without the keys never takes a win away
    saved.pop("rivals_beaten")
    g.load_state(saved)
    assert sorted(g.rivals_beaten) == ["barry", "olive"]


def test_custom_rules_earn_no_wins(game_env):
    g = game_env.module
    turn_on(game_env)
    game_env.farm.custom_rules_used = True
    game_env.farm.loadout = "poultry_start"
    game_env.farm.round_number = 20
    game_env.farm.funds = 100000.0
    assert g.update_rival_wins() == []


def test_bad_saved_values_are_ignored(game_env):
    g = game_env.module
    state = g.get_state()
    state["rivals_enabled"] = "yes"
    state["rivals_beaten"] = ["olive", "nobody", 3]
    g.load_state(state)
    assert game_env.farm.rivals_enabled is False and g.rivals_beaten == ["olive"]


def test_the_median_row_is_added_from_the_shared_stats(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    from browser_helpers import open_game
    body = json.dumps({"game_id": "herd", "fields": {name: {"percentiles": {"p50": value}} for name, value in
                                                     (("round_number", 11), ("funds", 500), ("methane", 100))}})
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.context.route("**/stats/games/herd", lambda route: route.fulfill(
            status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=body))
        page.evaluate("document.getElementById('modes-panel').open = true")
        page.click("#rivals-box input")
        page.wait_for_selector("#rival-median-row", state="attached")
        page.click("#advance-round-button")
        page.wait_for_function("document.querySelector('.rival-table').dataset.round === '2' && !!document.getElementById('rival-median-row')")
        cells = page.eval_on_selector("#rival-median-row", "r => Array.from(r.cells).map(c => c.textContent)")
        assert cells[:3] == ["Community median", "320", "10"]          # a tenth of the way from a new farm
        assert page.locator("#rival-median-row").count() == 1
        assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1
        assert page.errors == []
        browser.close()
