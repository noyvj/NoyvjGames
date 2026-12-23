"""FY-28: a short preparation step before a storm, with small optional costs."""
import copy

from .test_compare_runs import _Click


def _quiet(state):
    state.advance_round(rng=lambda: 1.0, age_rng=lambda: 1.0)


def _to_storm(game_env, ahead=1):
    """A state `ahead` rounds before the first storm (round 6), with units of every type on any track."""
    s = game_env.state
    s.storm_enabled = True
    s.funds = 1000
    for plant in ("coal", "gas", "nuclear", "solar", "wind", "hydro"):
        s.plant_counts[plant] = 3
        s.plant_age[plant] = 5
    s.round_number = 6 - ahead
    return s


def test_closed_until_a_storm_is_one_round_away_and_off_without_storm_season(game_env):
    s = game_env.state
    assert s.prep_open() is None and not s.prep_pending() and not s.buy_prep("parts")
    s = _to_storm(game_env, ahead=2)
    assert s.prep_open() is None and not s.prep_pending()
    s.round_number = 5
    assert s.prep_open()["round"] == 6 and s.prep_pending()


def test_buying_costs_a_little_once_and_skipping_costs_nothing(game_env):
    s = _to_storm(game_env)
    assert s.buy_prep("parts") and s.funds == 980
    assert not s.buy_prep("parts") and not s.buy_prep("nonsense")
    assert s.buy_prep("crews") and s.buy_prep("backup") and s.funds == 940
    assert not s.prep_pending() and not s.skip_prep()
    s.storm_prep = {"round": 0, "items": []}
    assert s.skip_prep() and s.funds == 940 and not s.prep_pending()


def test_crews_and_backup_cut_the_lost_output(game_env):
    s = _to_storm(game_env, ahead=0)
    storm = s.storm_this_round()
    hits, lost = s.storm_hits(storm), s.storm_lost_output(storm)
    s.buy_prep("crews")
    assert s.storm_hits(storm) == {t: n - 1 for t, n in hits.items() if n > 1}
    s.storm_prep = {"round": 0, "items": []}
    s.buy_prep("backup")
    assert s.storm_lost_output(storm) == lost - 10 and s.storm_lost_output() == lost - 10


def test_spare_parts_halve_the_repair_bill(game_env):
    s = _to_storm(game_env, ahead=0)
    plain = copy.deepcopy(s)
    _quiet(plain)
    s.buy_prep("parts")
    _quiet(s)
    bill = plain.lifetime_disruption_spend
    assert bill > 0 and s.lifetime_disruption_spend == bill / 2


def test_preparation_saves_loads_and_is_cleaned(game_env):
    g = game_env.module
    s = _to_storm(game_env)
    assert "storm_prep" not in g.get_state()
    s.buy_prep("crews")
    saved = copy.deepcopy(g.get_state())
    g.load_state(saved)
    assert game_env.state.storm_prep == {"round": 6, "items": ["crews"]}
    saved["storm_prep"] = {"round": -3, "items": ["crews", "bogus", 4]}
    g.load_state(saved)
    assert game_env.state.storm_prep == {"round": 0, "items": ["crews"]}
    saved["storm_prep"] = "x"
    g.load_state(saved)
    assert game_env.state.storm_prep == {"round": 0, "items": []}


def test_auto_advance_waits_for_the_preparation_step(game_env):
    g = game_env.module
    s = _to_storm(game_env, ahead=3)
    sure = {"rng": lambda: 1.0, "age_rng": lambda: 1.0, "weather_rng": lambda: 0.5}
    played, message = g.auto_advance(**sure)
    assert played == 2 and "storm is close" in message
    assert g.auto_advance(**sure) == (0, g.STORM_PREP_WAITING)
    g.render()
    assert game_env.elements["auto-advance-button"].disabled is True
    s.skip_prep()
    played, _message = g.auto_advance(**sure)
    assert played >= 1, _message


def test_the_panel_offers_the_three_buys_and_skip(game_env):
    g = game_env.module
    s = _to_storm(game_env)
    g.render()
    box = game_env.elements["storm-prep"]
    for text in ("Spare parts (20)", "Standby crews (25)", "Rented backup (15)", "Skip preparation"):
        assert text in box.innerHTML
    assert "prepare now" in game_env.elements["storm-summary"].innerText
    box.dispatch("click", _Click("prep-backup"))
    assert s.storm_prep["items"] == ["backup"] and "Rented backup: bought" in box.innerHTML
    assert "Skip preparation" not in box.innerHTML
    box.dispatch("click", _Click("unrelated"))
    assert s.funds == 985
