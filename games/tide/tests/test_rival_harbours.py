"""GD-6 Rival neighbour towns: three computer-run settlements on fixed plans, played on the real engine under the
player's own scenario and coastline; beating one at season 10 unlocks its opening as a starting preset."""
import copy
import json

import pytest

from .test_reef_builder import click


@pytest.fixture
def store(game_env, monkeypatch):
    values = {}
    monkeypatch.setattr(game_env.module, "_read_local_storage_item", lambda key: values.get(key))
    monkeypatch.setattr(game_env.module, "_write_local_storage_item", lambda key, value: values.__setitem__(key, value))
    return values


def independent_run(m, plan, seasons, scenario, coast):
    state = m.SettlementState()
    state.sea_scenario = scenario
    state.set_coastline(coast)
    for _ in range(seasons):
        plan(state)
        state.advance_season()
    return state


def test_three_rivals_with_the_three_named_plans(game_env):
    m = game_env.module
    assert [r[0] for r in m.RIVALS] == ["industrialist", "wallbuilder", "diversifier"]
    assert [r[1] for r in m.RIVALS] == ["Greedy Industrialist", "Cautious Wall-builder", "Diversifier"]


def test_season_ten_standings_on_the_default_coast_and_scenario(game_env):
    m = game_env.module
    got = {rid: (m.rival_target(rid)["funds"], m.rival_target(rid)["population"]) for rid in m.RIVAL_IDS}
    assert got == {"industrialist": (71, 66), "wallbuilder": (30, 90), "diversifier": (21, 66)}


def test_a_rival_is_the_real_engine_not_a_formula(game_env):
    m = game_env.module
    for rid, plan in ((r[0], r[3]) for r in m.RIVALS):
        mine = independent_run(m, plan, 10, "moderate", "open")
        final = m.rival_target(rid)
        assert (final["funds"], final["population"], final["rows_dry"]) == (round(mine.funds), mine.population, mine.rows_dry_count())


def test_a_rival_does_not_depend_on_the_players_coastline_or_scenario_state(game_env):
    """The rival is built on its own SettlementState: whatever the live run looks like, the same standing comes out."""
    m = game_env.module
    game_env.state.set_coastline("delta")
    game_env.state.sea_scenario = "severe"
    for rid, plan in ((r[0], r[3]) for r in m.RIVALS):
        mine = independent_run(m, plan, 10, "severe", "delta")
        final = m.rival_target(rid)
        assert (final["funds"], final["population"]) == (round(mine.funds), mine.population)


def test_standings_follow_the_players_scenario_and_coastline(game_env):
    m = game_env.module
    open_moderate = m.rival_target("wallbuilder")
    game_env.state.sea_scenario = "severe"
    assert m.rival_target("wallbuilder")["population"] < open_moderate["population"]


def test_a_rival_replays_identically(game_env):
    m = game_env.module
    first = copy.deepcopy(m.rival_timeline("diversifier", "moderate", "open"))
    m._timelines.clear()
    assert m.rival_timeline("diversifier", "moderate", "open") == first


def test_the_timeline_runs_from_the_start_through_twenty_seasons(game_env):
    m = game_env.module
    line = m.rival_timeline("wallbuilder", "moderate", "open")
    assert len(line) == 21 and line[0]["population"] == 100 and line[0]["funds"] == 300
    assert line[0]["rows_dry"] == 6 and line[0]["flooded"] == [False] * 6
    assert line[20]["rows_dry"] <= line[10]["rows_dry"] <= line[0]["rows_dry"]


def test_a_player_who_equals_a_rival_beats_it_and_one_short_on_either_number_does_not(game_env, store):
    m = game_env.module
    t = m.rival_target("wallbuilder")
    assert m.beats("wallbuilder", {"population": t["population"], "funds": t["funds"]}) is True
    assert m.beats("wallbuilder", {"population": t["population"] - 1, "funds": t["funds"] + 500}) is False
    assert m.beats("wallbuilder", {"population": t["population"] + 50, "funds": t["funds"] - 1}) is False


def put_season_ten(game_env, population, funds):
    game_env.state.season_ledger = [{"season": 10, "funds": funds, "population": population, "acidity": 0, "fish_yield": 1,
                                     "damage": 0, "rows_dry": 6, "tier": 0, "invested": 0}]


def test_nothing_is_marked_before_season_ten_has_resolved(game_env, store):
    assert game_env.module.check_rival_wins() == []
    assert "tide-rivals-beaten" not in store


def test_beating_a_rival_at_season_ten_unlocks_it_once_and_is_kept(game_env, store):
    m = game_env.module
    put_season_ten(game_env, 90, 100)  # beats the wall-builder (90, 30) and the diversifier (66, 21), not the industrialist (66, 71... funds 100 beats too)
    newly = m.check_rival_wins()
    assert newly == ["industrialist", "wallbuilder", "diversifier"]
    assert json.loads(store["tide-rivals-beaten"]) == ["industrialist", "wallbuilder", "diversifier"]
    assert m.check_rival_wins() == []  # idempotent: no second message
    assert sum("out-ran" in line for line in game_env.state.ticker_log) == 3


def test_a_partial_win_unlocks_only_the_rivals_actually_beaten(game_env, store):
    m = game_env.module
    put_season_ten(game_env, 66, 25)  # enough for the diversifier (66, 21) only
    assert m.check_rival_wins() == ["diversifier"]
    assert m.rivals_beaten() == ["diversifier"]
    put_season_ten(game_env, 90, 80)
    assert m.check_rival_wins() == ["industrialist", "wallbuilder"]
    assert m.rivals_beaten() == ["industrialist", "wallbuilder", "diversifier"]


def test_custom_rule_and_daily_runs_cannot_unlock_a_rival(game_env, store):
    m = game_env.module
    put_season_ten(game_env, 200, 900)
    game_env.state.workshop["funds"] = 600
    assert m.check_rival_wins() == []
    game_env.state.workshop = dict(m.WORKSHOP_DEFAULTS)
    game_env.state.chess_mode = True
    assert m.check_rival_wins() == []
    game_env.state.chess_mode = False
    game_env.state.daily = {"date": "2026-01-01", "seed": 1, "storms": [], "done": False}
    assert m.check_rival_wins() == []


@pytest.mark.parametrize("raw", ["junk", "7", '{"a": 1}', '[1]', '["nobody"]'])
def test_a_damaged_beaten_list_reads_as_none_beaten(game_env, store, raw):
    store["tide-rivals-beaten"] = raw
    assert game_env.module.rivals_beaten() == []


@pytest.mark.parametrize("coast", ["open", "delta", "headland", "atoll", "port"])
@pytest.mark.parametrize("scenario", ["conservative", "moderate", "severe"])
def test_every_rival_can_be_beaten_on_every_start(game_env, store, coast, scenario):
    """No luck and no dead end: a player who builds walls for three seasons and then lets the income pile up beats all
    three rivals at season 10, on every coastline and sea scenario."""
    m = game_env.module
    game_env.state.sea_scenario = scenario
    game_env.state.coastline = coast
    player = independent_run(m, lambda s: None, 0, scenario, coast)
    for season in range(10):
        if season < 3:
            m._wall_builder(player)
        player.advance_season()
    entry = {"population": player.population, "funds": round(player.funds)}
    assert [rid for rid in m.RIVAL_IDS if not m.beats(rid, entry)] == []


def test_the_board_shows_a_faint_strip_the_standing_and_what_it_takes(game_env, store):
    m = game_env.module
    m.render()
    html = game_env.elements["rivals-board-body"].innerHTML
    assert html.count('class="rival-card"') == 3 and html.count("rival-cell rival-cell--") == 18
    assert "After season 0: population 100, funds 300, 6 of 6 rows dry. You: population 100, funds 300." in html
    assert "population at least 90 and funds at least 30" in html
    assert 'aria-label="Rival coastline: 6 of 6 rows dry"' in html


def test_the_strip_marks_flooded_rows_with_a_pattern_as_well_as_a_colour(game_env):
    from .pagefiles import game_css
    assert "repeating-linear-gradient(45deg, #3b7aa8" in game_css().split(".rival-cell--flooded")[1][:200]
    html = game_env.module.rival_strip_html({"flooded": [True, False, False, False, False, False], "rows_dry": 5})
    assert 'title="Row 1: flooded"' in html and 'title="Row 2: dry"' in html


def test_an_unlocked_rival_offers_its_opening_and_a_locked_one_does_not(game_env, store):
    m = game_env.module
    store["tide-rivals-beaten"] = json.dumps(["wallbuilder"])
    m.render()
    html = game_env.elements["rivals-board-body"].innerHTML
    assert html.count('data-action="rival-start"') == 1 and 'id="rival-start-wallbuilder"' in html


def test_starting_from_a_beaten_rivals_opening_spends_its_first_season_and_nothing_free(game_env, store):
    m = game_env.module
    store["tide-rivals-beaten"] = json.dumps(["wallbuilder"])
    assert m.start_rival_run("wallbuilder") is True
    state = game_env.state
    assert state.season == 1
    assert state.capacity == {"output": 1, "reduction": 1, "adaptation": 2}
    assert state.funds == 300 - (20 + 25 + 30 + 30)
    assert state.keeps_records_out() is False
    assert any("opened like the Cautious Wall-builder" in line for line in state.ticker_log)


def test_a_rival_that_was_not_beaten_cannot_be_started(game_env, store):
    assert game_env.module.start_rival_run("industrialist") is False
    assert game_env.state.capacity == {"output": 0, "reduction": 0, "adaptation": 0}


def test_mid_run_the_start_button_asks_once_before_replacing_the_run(game_env, store):
    m = game_env.module
    store["tide-rivals-beaten"] = json.dumps(["diversifier"])
    game_env.state.invest("output")
    game_env.state.advance_season()
    m.render()
    played = game_env.state
    click(game_env, "rival-start", "diversifier")
    assert game_env.state is played  # the first click only arms the button
    assert "Click again to replace this run" in game_env.elements["rivals-board-body"].innerHTML
    click(game_env, "rival-start", "diversifier")
    assert game_env.state is not played and game_env.state.season == 1
    assert game_env.state.diversification == {"tourism": 1, "aquaculture": 1}


def test_an_armed_replace_button_disarms_when_the_season_moves_on(game_env, store):
    m = game_env.module
    store["tide-rivals-beaten"] = json.dumps(["diversifier"])
    game_env.state.advance_season()
    m.render()
    click(game_env, "rival-start", "diversifier")
    game_env.state.advance_season()
    m.render()
    assert "Click again" not in game_env.elements["rivals-board-body"].innerHTML


def test_a_click_on_a_locked_rival_does_nothing(game_env, store):
    m = game_env.module
    m.render()
    played = game_env.state
    click(game_env, "rival-start", "industrialist")
    assert game_env.state is played
