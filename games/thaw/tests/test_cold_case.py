"""GG-7: the daily Cold Case."""

import sys
from datetime import date, timedelta

from thaw_coldcase import COLD_CASE_ROUNDS, COLD_CASE_TWISTS, cold_case, cold_case_for


class _Storage(dict):
    getItem = dict.get

    def setItem(self, key, value):
        self[key] = value


def _date_with(twist):
    day = date(2026, 1, 1)
    while cold_case(day.isoformat())["title"].split(": ")[1] != twist:
        day += timedelta(1)
    return day.isoformat()


def _start(game_env, monkeypatch, day):
    m = game_env.module
    monkeypatch.setattr(m, "today_utc", lambda: day)
    assert m.handle_setup_action("coldcase:start")
    m.render()
    return m


def _play(m):
    while not m.run_over:
        m.on_advance_round()


def test_the_date_fixes_the_case_and_every_twist_comes_up():
    assert cold_case("2026-12-24") == cold_case("2026-12-24")
    assert cold_case("2026-13-01") is None and cold_case_for("cold:nope") is None and cold_case_for(7) is None
    days = [(date(2026, 1, 1) + timedelta(n)).isoformat() for n in range(80)]
    assert {cold_case(d)["title"].split(": ")[1] for d in days} == {t for t, _ in COLD_CASE_TWISTS}
    assert all(t < 10 for d in days for t in cold_case(d)["start_temps"])


def test_opening_it_warms_the_regions_and_dropping_puts_them_back(game_env, monkeypatch):
    m = _start(game_env, monkeypatch, _date_with("Small crews"))
    temps = cold_case(m.today_utc())["start_temps"]
    assert (m.region.temperature, m.region_b.temperature, m.region_c.temperature) == temps
    assert m.region.counterfactual_temperature == m.region.temperature == m.region_d.temperature
    assert m.region.temperature_saved() == 0 and m.cold_case_run()
    assert "the Cold Case" in m.unranked_reasons()
    assert m.handle_setup_action("coldcase:drop")
    assert m.region.temperature == 0 and m.region.start_temperature == 0 and m.challenge is None


def test_it_runs_its_rounds_scores_and_is_remembered_but_banks_no_record(game_env, monkeypatch):
    storage = _Storage()
    monkeypatch.setattr(sys.modules["js"], "localStorage", storage, raising=False)
    day = _date_with("Thin budget")
    m = _start(game_env, monkeypatch, day)
    for _ in range(4):
        m.region.invest("preserve")
    _play(m)
    assert m.region.round_number - 1 == COLD_CASE_ROUNDS and m.challenge["done"]["saved"] > 0
    assert m.cold_records() == {day: m.challenge["done"]["saved"]}
    assert "thaw_ladder_v1" not in storage and not any("best" in k or "archive" in k or "pace" in k for k in storage)
    m.render()
    assert "Cold Cases closed on this device: 1" in m.cold_setup_html()


def test_it_saves_and_loads_and_an_ordinary_save_clears_it(game_env, monkeypatch):
    m = game_env.module
    plain = m.get_state()
    day = _date_with("Silent post")
    _start(game_env, monkeypatch, day)
    m.on_advance_round()
    saved = m.get_state()
    assert saved["challenge"]["id"] == "cold:" + day and "start_temperature" not in saved["region"]
    start = m.region.start_temperature
    m.load_state(plain)
    assert m.region.start_temperature == 0 and m.challenge is None
    m.load_state(saved)
    assert m.cold_case_run() and m.region.start_temperature == start
    assert m.invest_block_reason(m.region, "monitor")
    m.load_state(dict(saved, challenge={"id": "cold:2026-99-99", "done": None}))
    assert m.challenge is None


def test_it_needs_a_fresh_game(game_env, monkeypatch):
    m = game_env.module
    m.on_advance_round()
    assert not m.handle_setup_action("coldcase:start")
    assert "disabled" in m.cold_setup_html() and "fresh game" in m.cold_setup_html()


def test_a_finished_case_writes_its_result_for_the_community_comparison(game_env, monkeypatch):
    m = _start(game_env, monkeypatch, _date_with("Thin budget"))
    assert "cold_case" not in m.get_state()  # nothing until the case is closed
    asked = []
    monkeypatch.setattr(sys.modules["js"], "window", type("W", (), {"thawColdCompare": staticmethod(asked.append)}), raising=False)
    _play(m)
    saved = m.challenge["done"]["saved"]
    assert m.get_state()["cold_case"] == {"date": m.today_utc(), "saved": saved}
    assert "cold-compare-display" in m.ladder_desk_html() and asked[-1] == saved
    m.boon_in_run = True  # an extra rule: no comparison
    assert "cold_case" not in m.get_state() and "cold-compare-display" not in m.ladder_desk_html()
