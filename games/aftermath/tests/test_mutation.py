"""GE-19: the Mutation of the Day."""

from datetime import date, timedelta

import pytest

from aftermath_mutation import MUTATIONS, mutation_for_date
from aftermath_custom import _plain_line
from aftermath_rules import EVENT_SCHEDULE


@pytest.fixture
def high_water(game_env, monkeypatch):
    m = game_env.module
    day = next(date(2026, 1, 1) + timedelta(n) for n in range(10) if mutation_for_date(date(2026, 1, 1) + timedelta(n)) == "high_water")
    monkeypatch.setattr(m, "today_utc", lambda: day)
    return m


def _tick(game_env, on=True):
    game_env.elements["mutation-toggle"].checked = on
    game_env.module.on_run_options_change()


def test_the_date_picks_it_and_every_row_comes_round():
    start = date(2026, 12, 24)
    assert mutation_for_date(start) == mutation_for_date(start)
    assert {mutation_for_date(start + timedelta(n)) for n in range(len(MUTATIONS))} == set(MUTATIONS)
    assert all(row["event"] in EVENT_SCHEDULE for row in MUTATIONS.values())


def test_a_normal_run_is_the_default(game_env):
    m = game_env.module
    assert m.run.mutation == "" and m.run.growth_cost() == 20 and "mutation" not in m.get_state()


def test_high_water_hits_floods_and_cheapens_growth(game_env, high_water):
    m = high_water
    plain = m.run.severity_at(0)
    _tick(game_env)
    assert m.run.mutation == "high_water" and m.run.off_records and m.run.growth_cost() == 18
    assert m.run.severity_at(0) == pytest.approx(plain * 1.8)
    assert "High Water" in game_env.elements["mutation-note"].innerText
    assert "(18)" in game_env.elements["growth-invest-button"].innerText
    assert m.run.invest_growth()
    assert m.run.resources == 182
    m.run.undo_last_allocation()
    assert m.run.resources == 200
    _tick(game_env, False)
    assert m.run.mutation == "" and m.run.severity_at(0) == pytest.approx(plain)


def test_it_is_played_on_the_classic_mix_only(game_env, high_water):
    m = high_water
    game_env.elements["scenario-select"].value = "urban"
    m.on_scenario_change()
    _tick(game_env)
    assert m.run.mutation == "" and "Classic mix only" in game_env.elements["mutation-blurb"].innerText


def test_it_saves_loads_and_is_logged_without_setting_records(game_env, high_water):
    m = high_water
    old = m.get_state()
    _tick(game_env)
    saved = m.get_state()
    assert saved["mutation"] == "high_water"
    m.load_state(old)
    assert m.run.mutation == ""
    m.load_state(saved)
    assert m.run.mutation == "high_water"
    m.load_state(dict(saved, mutation="nonsense"))
    assert m.run.mutation == ""
    m.load_state(saved)
    while not m.run.is_complete():
        game_env.resolve_event()
    assert m.run_log_history[-1]["mutation"] == "high_water"
    assert m.new_record_run_indexes() == set()


def test_each_row_is_close_to_a_normal_run_for_a_plain_line(monkeypatch):
    import aftermath_custom

    def best(events, factor_event=None, factor=1.0, cost=20):
        monkeypatch.setattr(aftermath_custom, "GROWTH_COST", cost)
        monkeypatch.setitem(aftermath_custom.EVENT_BASE_DAMAGE, factor_event or events[0],
                            aftermath_custom.EVENT_BASE_DAMAGE[factor_event or events[0]] * factor)
        out = max(_plain_line(events, 200, 1.0, 8, k) for k in range(18))
        monkeypatch.undo()
        return out

    normal = best(EVENT_SCHEDULE)
    for key, row in MUTATIONS.items():
        ratio = best(EVENT_SCHEDULE, row["event"], row["severity"], row["growth_cost"]) / normal
        assert 0.95 <= ratio <= 1.08, (key, ratio)
