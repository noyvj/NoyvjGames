"""GG-4: optional crisis events (wildfire, sinkhole road, heatwave, funding slump) with a 2-3 round countdown."""

import json

from .test_difficulty import _Event


def _click(env, action, container="station-desk"):
    env.elements[container].dispatch("click", _Event(action))


def _first_crisis_round(m):
    n = m.CRISIS_FIRST_ROUND
    while m.event_roll("crisis", n) >= m.CRISIS_CHANCE:
        n += 1
    return n


def _play_until_warning(env):
    m = env.module
    for _ in range(80):
        if m.crises["active"]:
            return m.crises["active"][0]
        env.advance_round()
    raise AssertionError("no crisis warning in 80 rounds")


def test_off_by_default_nothing_happens_and_nothing_is_saved(game_env):
    m = game_env.module
    for _ in range(30):
        game_env.advance_round()
    assert m.crises["active"] == [] and m.crises["landed"] == 0
    assert "crises" not in m.get_state()
    assert m.unranked_reasons() == []


def test_toggle_before_round_one_only_and_unranked(game_env):
    m = game_env.module
    _click(game_env, "crises-toggle", "run-setup-body")
    assert m.crises["on"] is True
    assert "crisis events" in m.unranked_reasons()
    game_env.advance_round()
    assert m.set_crises(False) is False


def test_the_schedule_is_fixed_by_round_and_region(game_env):
    m = game_env.module
    first = _first_crisis_round(m)
    assert first == _first_crisis_round(m)
    label_a = "ABC"[int(m.event_roll("crisis-region", first) * 3)]
    m.set_crises(True)
    entry = m.maybe_start_crisis(first)
    assert entry["region"] == label_a
    assert entry["left"] in (2, 3)
    assert entry["kind"] in {k[0] for k in m.CRISIS_KINDS}


def test_no_crisis_before_the_first_round_allowed(game_env):
    m = game_env.module
    m.set_crises(True)
    assert m.maybe_start_crisis(m.CRISIS_FIRST_ROUND - 1) is None


def test_a_warning_is_visible_on_the_desk_and_announced(game_env):
    m = game_env.module
    m.set_crises(True)
    entry = _play_until_warning(game_env)
    desk = game_env.elements["station-desk"]
    assert desk.hidden is False
    assert "Crisis warnings" in desk.innerHTML and f"Region {entry['region']}" in desk.innerHTML
    assert "to defuse it" in desk.innerHTML
    assert any("crisis warning" in e["text"] for e in m.science_log)


def test_the_announcement_for_the_round_names_the_warning(game_env):
    m = game_env.module
    m.set_crises(True)
    while not m.crises["active"]:
        game_env.advance_round()
    assert "Crisis warning" in game_env.elements["sr-announcer"].innerText


def test_investing_in_the_region_defuses_it_before_it_lands(game_env):
    m = game_env.module
    m.set_crises(True)
    entry = _play_until_warning(game_env)
    r = {"A": m.region, "B": m.region_b, "C": m.region_c}[entry["region"]]
    r.funds += 200
    temperature = r.temperature
    r.invest("preserve")
    assert m.crisis_defused_now(entry)
    assert "Defused: it clears" in m.crises_desk_html()
    game_env.advance_round()
    assert entry not in m.crises["active"]
    assert m.crises["defused"] == 1 and m.crises["landed"] == 0
    assert any("defused" in e["text"] for e in m.science_log)
    assert r.temperature - temperature < 2.0  # no crisis bump on top of the normal rise


def test_an_ignored_heat_crisis_lands_a_bump_on_the_region_and_its_no_action_line(game_env):
    m = game_env.module
    m.set_crises(True)
    m.runstate.crises["active"].append({"kind": "wildfire", "region": "B", "left": 1, "base": 0, "need": 1})
    b = m.region_b
    before_t, before_c = b.temperature, b.counterfactual_temperature
    game_env.advance_round()
    rise = b.base_rise()
    assert abs(b.temperature - before_t - rise - 0.5) < 1e-9
    assert abs(b.counterfactual_temperature - before_c - rise - 0.5) < 1e-9
    assert abs(b.temperature_history[-1] - b.temperature) < 1e-9
    assert m.crises["landed"] == 1
    assert all(a["kind"] != "wildfire" or a["region"] != "B" for a in m.crises["active"])


def test_a_crisis_on_region_a_keeps_region_d_equal_to_the_no_action_line(game_env):
    m = game_env.module
    m.set_crises(True)
    m.runstate.crises["active"].append({"kind": "heatwave", "region": "A", "left": 1, "base": 0, "need": 1})
    game_env.advance_round()
    assert abs(m.region_d.temperature - m.region.counterfactual_temperature) < 1e-9


def test_a_funds_crisis_costs_a_bill_but_never_below_zero(game_env):
    m = game_env.module
    m.set_crises(True)
    m.region_c.funds = 5.0
    m.runstate.crises["active"].append({"kind": "slump", "region": "C", "left": 1, "base": 0, "need": 1})
    game_env.advance_round()
    assert m.region_c.funds >= 0.0
    assert m.crises["landed"] == 1


def test_the_countdown_runs_two_or_three_rounds(game_env):
    m = game_env.module
    m.set_crises(True)
    m.runstate.crises["active"].append({"kind": "sinkhole", "region": "B", "left": 2, "base": 0, "need": 1})
    game_env.advance_round()
    assert m.crises["active"][0]["left"] == 1
    assert "at the next Advance Round" in m.crisis_text(m.crises["active"][0])
    game_env.advance_round()
    assert all(a["kind"] != "sinkhole" for a in m.crises["active"])
    assert m.crises["landed"] >= 1


def test_never_two_warnings_on_one_region_and_at_most_the_cap(game_env):
    m = game_env.module
    m.set_crises(True)
    for _ in range(60):
        game_env.advance_round()
        regions = [a["region"] for a in m.crises["active"]]
        assert len(regions) == len(set(regions))
        assert len(regions) <= m.CRISIS_MAX_ACTIVE


def test_save_round_trip_old_save_and_corrupt_block(game_env):
    m = game_env.module
    m.set_crises(True)
    _play_until_warning(game_env)
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["crises"]["on"] is True and saved["crises"]["active"]
    expected = [dict(a) for a in m.crises["active"]]
    m.runstate.crises = m.new_crises()
    m.load_state(saved)
    assert m.crises["active"] == expected
    del saved["crises"]
    m.load_state(saved)
    assert m.crises["on"] is False
    saved["crises"] = {"on": True, "active": [{"kind": "meteor", "region": "A", "left": 2, "base": 0, "need": 1}]}
    m.load_state(saved)
    assert m.crises["on"] is False and "crisis events" in m.load_problems


def test_undo_takes_a_landed_crisis_back(game_env):
    m = game_env.module
    m.set_crises(True)
    m.runstate.crises["active"].append({"kind": "heatwave", "region": "B", "left": 1, "base": 0, "need": 1})
    before = m.region_b.temperature
    game_env.region.funds += 500
    game_env.advance_round()
    assert m.undo_last_round()
    assert m.region_b.temperature == before
    assert len(m.crises["active"]) == 1 and m.crises["active"][0]["left"] == 1


def test_the_crisis_log_lines_sort_as_tipping(game_env):
    m = game_env.module
    assert m.log_kind({"text": "crisis: the wildfire landed and added 0.5 of warming."}) == "tipping"
