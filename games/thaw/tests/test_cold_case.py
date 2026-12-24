"""GG-7: the daily Cold Case: one UTC date-seeded scenario with fixed start temperatures and one twist, scored in degrees
saved (and as a percent of the day's reference plan, which is what the community comparison reads)."""

import datetime
import json

import pytest

DAY = "2026-12-24"


def _days(count):
    first = datetime.date(2027, 1, 1)
    return [(first + datetime.timedelta(days=i)).isoformat() for i in range(count)]


@pytest.fixture
def cold(game_env, monkeypatch):
    monkeypatch.setattr(game_env.module, "utc_today", lambda: DAY)
    return game_env


def _finish(env, preserve=True):
    m = env.module
    while not m.run_over:
        for r in (m.region, m.region_b, m.region_c):
            while preserve and r.invest("preserve"):
                pass
        env.advance_round()
    return m.challenge["done"]


def test_one_day_is_the_same_case_for_everyone_and_days_differ(cold):
    m = cold.module
    a, b = m.cold_case("cold:" + DAY), m.cold_case("cold:" + DAY)
    assert a is b and a["seed"].startswith("THAW-") and len(a["starts"]) == 3 and a["rounds"] == 14
    cases = [m.cold_case("cold:" + d) for d in _days(60)]
    assert len({(c["starts"], c["twist"]) for c in cases}) > 40
    assert {c["twist"] for c in cases} == {t[1] for t in m.COLD_TWISTS}
    assert all(6.0 <= t <= 11.0 for c in cases for t in c["starts"])


@pytest.mark.parametrize("bad", ["cold:", "cold:2026-13-01", "cold:2026-02-30", "cold:yesterday", "first_thaw", None, 7])
def test_a_bad_id_is_no_case(game_env, bad):
    assert game_env.module.cold_case(bad) is None


def test_every_day_has_a_par_and_medals_in_order(cold):
    m = cold.module
    for d in _days(120):
        c = m.cold_case("cold:" + d)
        bronze, silver, gold = m.medals_of(c)
        assert 0 < bronze < silver < gold <= m.par_for(c), (d, c["twist"], m.par_for(c))
    assert m.challenge is None and m.difficulty == "standard"  # working out a par leaves the game alone


def test_starting_sets_the_temperatures_and_dropping_puts_them_back(cold):
    m = cold.module
    before = [(r.funds, r.temperature) for r in (m.region, m.region_b, m.region_c, m.region_d)]
    assert m.handle_setup_action("cold:start") is True
    c = m.challenge_def()
    assert m.challenge["id"] == "cold:" + DAY and m.cold_active()
    assert (m.region.temperature, m.region_b.temperature, m.region_c.temperature) == c["starts"]
    assert m.region_d.temperature == c["starts"][0] and m.region.temperature_saved() == 0
    assert "the daily Cold Case" in m.unranked_reasons()
    assert m.handle_setup_action("cold:drop") is True
    assert m.challenge is None
    assert [(r.funds, r.temperature) for r in (m.region, m.region_b, m.region_c, m.region_d)] == before


def test_it_only_starts_on_a_fresh_plain_game(cold):
    m = cold.module
    cold.advance_round()
    assert m.start_cold_case() is False
    assert "A Cold Case starts on a fresh game" in m.start_problem("A Cold Case")
    assert 'data-action="cold:start" disabled' in m.cold_setup_html()


def test_the_case_ends_after_its_rounds_with_a_score_and_a_local_best(cold):
    m = cold.module
    assert m.start_cold_case()
    done = _finish(cold)
    c = m.challenge_def()
    assert m.region.round_number == c["rounds"] + 1 and m.run_over
    assert done["counted"] and done["score"] == m.score_of(c, done["saved"]) > 0
    assert m.cold_records()[DAY]["saved"] == done["saved"]
    state = m.get_state()
    assert state["cold_case"] == {"date": DAY, "saved": done["saved"], "score": done["score"]}
    assert state["unranked"] is True
    assert "Cold Case result" in m.cold_desk_html() and "No community comparison yet" in m.cold_desk_html()
    assert m.ladder_desk_html() == "" and m.medal_count() == 0  # the ladder's shelf is not touched


def test_an_extra_rule_means_no_score(cold):
    m = cold.module
    assert m.start_cold_case()
    m.boon_in_run = True
    done = _finish(cold)
    assert done["counted"] is False and done["medal"] == "none"
    assert "cold_case" not in m.get_state() and m.cold_records() == {}


def test_a_cold_case_never_banks_a_personal_best(cold):
    m = cold.module
    before = dict(m.personal_best)
    assert m.start_cold_case()
    _finish(cold)
    assert m.personal_best == before and m.pace_trace() is None


def test_save_and_load_bring_back_a_running_and_a_finished_case_on_a_later_day(cold, monkeypatch):
    m = cold.module
    assert m.start_cold_case()
    for _ in range(3):
        cold.advance_round()
    running = json.loads(json.dumps(m.get_state()))
    done = _finish(cold)
    finished = json.loads(json.dumps(m.get_state()))
    monkeypatch.setattr(m, "utc_today", lambda: "2027-03-01")
    assert m.load_state(running) and m.cold_active() and not m.run_over and not m.load_problems
    assert m.challenge_def()["date"] == DAY and m.region.round_number == 4
    assert m.load_state(finished) and m.run_over and m.challenge["done"] == done
    assert m.load_state({"challenge": {"id": "cold:nonsense", "done": None}}) and m.challenge is None
    assert "challenge ladder run" in m.load_problems


def test_an_old_save_loads_without_any_cold_case(cold):
    m = cold.module
    old = json.loads(json.dumps(m.get_state()))
    assert m.start_cold_case()
    assert m.load_state(old) and m.challenge is None and not m.cold_active()
    assert m.region.temperature == 0 and "cold_case" not in m.get_state()


def test_the_community_line(cold):
    m = cold.module
    assert m.start_cold_case()
    done = _finish(cold)
    m.cold_desk_html()
    assert m.set_cold_compare(done["score"] + 1, 50, 9) is False  # an answer for another score is ignored
    m.on_cold_compare(done["score"], 75.0, 12)
    assert "beats 75% of 12" in m.cold_desk_html()
    m.on_cold_compare(done["score"], None, None)
    assert "No community comparison yet" in m.cold_desk_html()


def test_normal_play_is_unchanged(cold):
    m = cold.module
    assert m.challenge_def() is None and not m.cold_active()
    cold.advance_round()
    assert m.region.temperature == pytest.approx(1.0)
