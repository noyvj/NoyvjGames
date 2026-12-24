"""GG-3: Station upgrades (research credits and the four upgrades)."""

import json
import sys

import pytest

from thaw_station import STATION_DAMPENING, STATION_STORAGE_KEY, STATION_TREE


class _Storage(dict):
    getItem = dict.get

    def setItem(self, key, value):
        self[key] = value


@pytest.fixture
def station(game_env, monkeypatch):
    storage = _Storage()
    monkeypatch.setattr(sys.modules["js"], "localStorage", storage, raising=False)
    m = game_env.module
    m.render()

    def give(earned, *owned):
        storage[STATION_STORAGE_KEY] = json.dumps({"earned": earned, "owned": list(owned)})
        m.render()

    m.give, m.storage = give, storage
    return m


def test_with_nothing_owned_normal_play_is_unchanged(station):
    m = station
    state = m.get_state()
    assert "station_dampening" not in state and "unranked" not in state
    assert m.region.feedback_dampening_fraction() == 0 and m.station_warning_html() == ""
    assert 'viewBox="0 0 120 40"' in m.mini_temp_graph_svg([0, 1, 2], "Region A")
    funds = m.region_b.funds
    m.apply_station_preset("b")
    assert m.region_b.funds == funds


def test_the_costs_are_1_2_2_3_and_all_four_fit_in_eight_credits(station):
    m = station
    assert sorted(n["cost"] for n in STATION_TREE["nodes"]) == [1, 2, 2, 3]
    assert not any(n.get("requires") for n in STATION_TREE["nodes"])
    assert not m.buy_station_node("early-warning")  # no credits yet
    m.give(8)
    for key in ("early-warning", "starter-dampening", "steady-preset", "wide-graph"):
        assert m.buy_station_node(key)
        assert not m.buy_station_node(key)
    assert m.research_credits() == 0 and not m.buy_station_node("nonsense")
    assert m.refund_station_node("wide-graph") and m.research_credits() == 3
    m.refund_station_all()
    assert m.station_state() == (8, [])


def test_damaged_or_overspent_storage_is_ignored(station):
    m = station
    for raw in ("nope", "[]", '{"earned": "9"}', '{"earned": -1, "owned": []}', '{"earned": 1, "owned": 5}'):
        m.storage[STATION_STORAGE_KEY] = raw
        assert m.station_state() == (0, [])
    m.give(2, "wide-graph", "early-warning", "made-up")
    assert m.station_state() == (2, ["early-warning"])


def test_a_finished_cold_case_and_ladder_run_each_earn_one_credit(station, monkeypatch):
    m = station
    monkeypatch.setattr(m, "today_utc", lambda: "2026-12-24")
    assert m.handle_setup_action("coldcase:start")
    m.render()
    while not m.run_over:
        m.on_advance_round()
    assert m.station_state()[0] == 1
    m.on_advance_round()
    assert m.station_state()[0] == 1


def test_a_finished_ladder_run_earns_a_credit(station):
    m = station
    key = next(iter(m.CHALLENGE_BY_KEY))
    assert m.start_challenge(key)
    m.render()
    while not m.run_over:
        m.on_advance_round()
    assert m.station_state()[0] == 1


def test_starter_dampening_starts_new_runs_and_is_unranked_and_saved(station):
    m = station
    plain = m.get_state()
    m.give(2, "starter-dampening")
    assert m.region.feedback_dampening_fraction() == STATION_DAMPENING
    assert m.region_d.feedback_dampening_fraction() == 0
    assert "a station upgrade" in m.unranked_reasons() and m.handover_problem()
    m.on_advance_round()
    saved = m.get_state()
    assert saved["station_dampening"] is True
    m.refund_station_all()
    m.render()
    assert m.region.feedback_dampening_fraction() == STATION_DAMPENING  # a run in progress keeps it
    m.load_state(plain)
    assert "station_dampening" not in m.get_state()
    m.load_state(saved)
    assert m.region.feedback_dampening_fraction() == STATION_DAMPENING


def test_buying_it_mid_run_waits_for_the_next_game_and_old_saves_load_unchanged(station):
    m = station
    m.on_advance_round()
    old = m.get_state()
    m.give(2, "starter-dampening")
    assert m.region.feedback_dampening_fraction() == 0 and "station_dampening" not in m.get_state()
    m.load_state(old)
    assert m.region.feedback_dampening_fraction() == 0
    assert "next new game" in m.station_view()["note"]


def test_the_cold_case_is_the_same_for_everyone(station, monkeypatch):
    m = station
    m.give(2, "starter-dampening")
    monkeypatch.setattr(m, "today_utc", lambda: "2026-12-24")
    assert m.handle_setup_action("coldcase:start")
    m.render()
    assert m.region.feedback_dampening_fraction() == 0 and "a station upgrade" not in m.unranked_reasons()
    assert m.handle_setup_action("coldcase:drop")
    m.render()
    assert m.region.feedback_dampening_fraction() == STATION_DAMPENING


def test_the_fourth_preset_spends_like_the_others(station):
    m = station
    m.give(2, "steady-preset")
    m.apply_station_preset("b")
    assert m.region_b.capacity["output"] and m.region_b.capacity["preserve"] and not m.region_b.capacity["monitor"]
    m.apply_station_preset("a")  # only Regions B and C have presets


def test_the_early_warning_looks_two_rounds_ahead_and_respects_hard_mode(station):
    m = station
    m.give(1, "early-warning")
    assert m.station_warning_html() == ""
    m.region.temperature = m.MELT_THRESHOLD - 1.5 * m.region.current_rise_rate()
    assert "Region A starts melting in 2 rounds" in m.station_warning_html()
    assert "Early warning" in m.desk_html()
    m.set_hard_mode(True)
    assert m.station_warning_html() == ""


def test_the_wide_graph_doubles_the_width(station):
    m = station
    m.give(3, "wide-graph")
    assert 'viewBox="0 0 240 40"' in m.mini_temp_graph_svg([0, 1, 2], "Region A")


def test_the_page_hook_gets_the_tree_and_the_preset_titles(station, monkeypatch):
    m = station
    got = []
    window = type("W", (), {"thawStation": staticmethod(got.append)})
    monkeypatch.setattr(sys.modules["js"], "window", window, raising=False)
    m.give(2, "steady-preset")
    data = json.loads(got[-1])
    assert data["owned"] == ["steady-preset"] and data["earned"] == 2 and "Preservation" in data["preset"]["b"]
