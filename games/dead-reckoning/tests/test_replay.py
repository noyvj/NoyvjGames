"""FY-D4: Dead Reckoning's replay (dr_replay.py on shared/replay.py): the schema, every step equals what the player saw, the sandbox
restores the player's state, refusals (a daily not yet finished, a hostile record, the par plan) and the share code."""
import json

import pytest

import charts
import dr_replay
import game
import replay as shared_replay

TODAY = "2026-12-24"


def _record(seed, inputs, mode="plan", result=None):
    return {"v": 1, "game": "dead-reckoning", "seed": seed, "mode": mode, "inputs": inputs, "result": result}


def _run(record, today=TODAY):
    return json.loads(game.replay_run(json.dumps(record), today))


def _named(legs):
    return [{"action": "add_named", "h": leg["heading"], "s": int(leg["speed"] * 2), "t": int(leg["hours"] * 2)} for leg in legs]


def _par_record(chart_id="open-01"):
    return _record(chart_id, _named(charts.par_legs(chart_id)) + [{"action": "sail"}])


def _live(g, to_request_inputs, chart_id):
    """The views the player would have seen, step by step, through the real handle (a fresh unlocked game)."""
    g.call("reset")
    g.call("start", chart_id=chart_id)
    views = [g.call("open")]
    for item in to_request_inputs:
        views.append(g.call(**dr_replay.to_request(item, g)))
    return views


def test_schema_is_valid_and_every_action_makes_an_engine_request(g):
    assert shared_replay._schema_ok(dr_replay.SCHEMA)
    samples = {"add_named": {"h": 90, "s": 10, "t": 4}, "nudge_heading": {"i": 0, "d": 1005}, "nudge_speed": {"i": 0, "d": 1001},
               "nudge_hours": {"i": 0, "d": 999}, "remove_leg": {"i": 0}, "allow": {"v": 0}, "helper": {"k": 1, "g": 1},
               "point": {"x": 105, "y": 77}, "set_mode": {"m": 1}, "select_ship": {"s": 1}}
    g.call("start", chart_id="open-01")
    for action in dr_replay.SCHEMA["actions"]:
        item = dict(samples.get(action, {}), action=action)
        if action == "take_fix":
            continue                                   # needs a reading in sight: test_watch_by_watch_with_a_fix
        request = dr_replay.to_request(item, g)
        known = {"add_leg", "add_wait", "nudge", "remove_leg", "undo", "clear", "allow", "helper", "point", "clear_point", "sail", "set_mode",
                 "anchor", "select_ship"}
        assert request is not None and request["action"] in known
    assert "use_par" not in dr_replay.SCHEMA["actions"] and "show_par" not in dr_replay.SCHEMA["actions"]


def test_the_encoded_requests_are_what_the_engine_takes(g):
    item = {"action": "nudge_speed", "i": 2, "d": 1001}
    assert dr_replay.to_request(item, g) == {"action": "nudge", "i": 2, "field": "speed", "delta": 0.5}
    assert dr_replay.to_request({"action": "nudge_heading", "i": 0, "d": 995}, g)["delta"] == -5
    assert dr_replay.to_request({"action": "add_named", "h": 53, "s": 11, "t": 7}, g) == {"action": "add_leg", "heading": 53, "speed": 5.5, "hours": 3.5}
    assert dr_replay.to_request({"action": "point", "x": 105, "y": 77}, g) == {"action": "point", "x": 10.5, "y": 7.7}
    assert dr_replay.to_request({"action": "set_mode", "m": 9}, g)["mode"] is None


def test_every_step_equals_what_the_player_saw(g):
    inputs = _named(charts.par_legs("open-02")) + [{"action": "nudge_heading", "i": 0, "d": 1002}, {"action": "undo"}, {"action": "add_wait"},
                                                   {"action": "remove_leg", "i": 1}, {"action": "allow", "v": 0}, {"action": "sail"}]
    live = _live(g, inputs, "open-02")
    out = _run(_record("open-02", inputs))
    assert out["ok"] and out["steps"] == len(inputs) and out["rejected"] == 0
    for frame, view in zip(out["frames"], live):
        got = frame["view"]
        assert got["legs"] == view["legs"] and got["phase"] == view["phase"] and got["allow"] == view["allow"]
        if got["svg"] is not None:
            assert got["svg"] == view["svg"]
        assert (got["reveal"] or {}).get("stars_text") == (view.get("reveal") or {}).get("stars_text")
    assert out["frames"][-1]["view"]["reveal"]["stars_text"].endswith("stars")


def test_the_par_plan_replays_to_three_stars_and_is_deterministic(g):
    first, second = _run(_par_record()), _run(_par_record())
    assert first == second and first["frames"][-1]["view"]["reveal"]["stars_text"] == "3 of 3 stars"
    assert first["frames"][0]["view"]["reveal"] is None and all(f["view"]["reveal"] is None for f in first["frames"][:-1])


def test_frames_hold_nothing_the_engine_keeps_secret_before_the_reveal(g):
    for frame in _run(_par_record())["frames"][:-1]:
        text = json.dumps(frame["view"])
        assert '"points"' not in text and "true_track" not in text and frame["view"]["reveal"] is None


def test_an_unchanged_chart_is_not_repeated_in_the_frames(g):
    frames = _run(_record("open-01", [{"action": "allow", "v": 1}, {"action": "add_leg"}]))["frames"]
    assert frames[0]["view"]["svg"] and frames[1]["view"]["svg"] is None and frames[2]["view"]["svg"]


def test_the_players_own_state_is_restored_even_when_the_replay_fails(g):
    g.call("start", chart_id="open-03")
    g.call("add_leg", heading=10, speed=4, hours=2)
    before = (json.dumps(game.get_state(), sort_keys=True), id(game.meta), id(game.run), list(game.history), game.today)
    assert _run(_par_record())["ok"]
    assert _run(_record("open-01", [{"action": "add_named", "h": 5, "s": 8, "t": 2}] * 3))["ok"]
    assert game.replay_run("not json", TODAY) and game.replay_run(json.dumps(_record("nope", [])), TODAY)
    after = (json.dumps(game.get_state(), sort_keys=True), id(game.meta), id(game.run), list(game.history), game.today)
    assert after == before and game.run["chart_id"] == "open-03" and len(game.run["legs"]) == 1


def test_the_replay_changes_no_record_star_or_achievement(g):
    state_before = json.dumps(game.get_state(), sort_keys=True)
    _run(_par_record("open-01"))
    assert json.dumps(game.get_state(), sort_keys=True) == state_before
    assert game.meta["charts"].get("open-01", {}).get("stars", 0) == 0


def test_a_step_the_engine_ignores_is_shown_as_skipped_and_the_rest_still_plays(g):
    out = _run(_record("open-01", [{"action": "remove_leg", "i": 4}] + _named(charts.par_legs("open-01")) + [{"action": "sail"}]))
    assert out["ok"] and out["rejected"] == 1 and out["frames"][1]["ok"] is False
    assert out["frames"][-1]["view"]["reveal"]["stars_text"] == "3 of 3 stars"


def test_a_locked_chapter_replays_for_anyone_without_unlocking_anything(g):
    last = charts.ORDER[-1]
    legs = charts.par_legs(last)
    out = _run(_record(last, _named(legs) + [{"action": "sail"}]))
    assert out["ok"] and out["frames"][-1]["view"]["phase"] == "reveal"
    assert game.meta["charts"].get(last, {}).get("stars", 0) == 0


def test_a_practice_chart_and_a_two_ship_chart_replay(g):
    import gen
    practice = gen.chart_id(2, 12345)
    out = _run(_record(practice, [{"action": "add_leg"}, {"action": "add_wait"}]))
    assert out["ok"] and len(out["frames"][-1]["view"]["legs"]) == 2
    two = gen.chart_id(3, 777, True)
    out = _run(_record(two, [{"action": "add_leg"}, {"action": "select_ship", "s": 1}, {"action": "add_leg"}]))
    assert out["ok"] and out["frames"][-1]["view"]["two"] is True and out["frames"][-1]["view"]["ship"] == 1


def test_watch_by_watch_with_a_fix(g):
    first = {"action": "add_named", "h": 44, "s": 12, "t": 4}          # two hours toward Cape Light: it is in sight afterwards
    out = _run(_record("fix-01", [first, {"action": "sail"}, {"action": "take_fix", "k": 0}], mode="watch"))
    assert out["ok"] and out["rejected"] == 0, out.get("message")
    assert out["frames"][1]["view"]["mode"] == "watch" and out["frames"][-1]["ok"] is True
    assert out["frames"][-1]["view"]["svg"] != out["frames"][-2]["view"]["svg"]           # the plot jumped to the fix


def test_a_fix_with_no_reading_is_skipped(g):
    out = _run(_record("fix-01", [{"action": "take_fix", "k": 3}], mode="watch"))
    assert out["ok"] and out["rejected"] == 1


def test_a_daily_chart_follows_the_signal_rules(g):
    cid = "daily-2026-12-20"
    ok = _run(_record(cid, [{"action": "add_leg"}]))
    assert ok["ok"]
    future = _run(_record("daily-2026-12-30", [{"action": "add_leg"}]))
    assert future["ok"] is False and future["error"] == "future"
    today = _run(_record("daily-" + TODAY, [{"action": "add_leg"}]))
    assert today["ok"] is False and today["error"] == "today"
    game.meta["daily_days"][TODAY] = {"stars": 1, "miss_nm": 2.0, "arrived": True}
    try:
        assert _run(_record("daily-" + TODAY, [{"action": "add_leg"}]))["ok"]
    finally:
        game.meta["daily_days"].pop(TODAY, None)
    assert _run(_record(cid, [{"action": "add_leg"}]), today=None)["ok"] is False        # no date known: nothing dated is shown
    assert _run(_record("daily-2026-09-01", []))["ok"] is False                         # before the first chart


def test_hostile_records_are_refused_before_the_engine_runs(g):
    for bad in (_record("open-01", [{"action": "use_par"}]), _record("open-01", [{"action": "show_par"}]),
                _record("open-01", [{"action": "reset"}]), _record("open-01", [{"action": "start", "chart_id": "open-02"}]),
                _record("open-01", [{"action": "add_named", "h": "90", "s": 1, "t": 1}]), _record("open-01", [{"action": "add_named", "h": 1}]),
                _record("open-01", [{"action": "add_leg"}] * 121), _record("../x", []), dict(_record("open-01", []), game="signal")):
        out = _run(bad)
        assert out["ok"] is False and out["message"], bad
    assert _run(_record("nope-01", []))["error"] == "seed"
    assert json.loads(game.replay_run("x" * 40000, TODAY))["ok"] is False
    assert json.loads(game.replay_run(None, TODAY))["ok"] is False


def test_the_par_plan_cannot_be_reached_through_a_replay(g):
    out = _run(_record("open-01", [{"action": "add_leg"}, {"action": "sail"}]))
    assert out["ok"] and out["frames"][-1]["view"]["reveal"] and "par" not in json.dumps(out["frames"][-1]["view"]["reveal"])


def test_needs_names_the_packs_a_chart_needs(g):
    assert json.loads(game.replay_needs(json.dumps(_record("open-01", [])))) == []
    assert json.loads(game.replay_needs(json.dumps(_record(charts.ORDER[-1], [])))) == charts.packs_for(charts.ORDER[-1])
    assert json.loads(game.replay_needs(json.dumps(_record("nope", [])))) == [] and game.replay_needs("junk") == "[]"


def test_the_share_code_round_trips_and_checks_its_typing(g):
    record = _par_record()
    code = shared_replay.encode(record, dr_replay.SCHEMA)
    assert code.startswith("REPLAY-DEADRECKONIN-") and len(code) < 200
    decoded = shared_replay.decode(code, dr_replay.SCHEMA)
    assert decoded["ok"] and decoded["record"] == record and decoded["verified"] is False
    assert shared_replay.decode(code[:-1] + ("0" if code[-1] != "0" else "1"), dr_replay.SCHEMA)["ok"] is False
    assert _run(decoded["record"])["frames"][-1]["view"]["reveal"]["stars_text"] == "3 of 3 stars"


@pytest.mark.parametrize("chart_id", ["open-01", "wind-01"])
def test_the_helpers_work_the_same_for_every_viewer(g, chart_id):
    inputs = [{"action": "helper", "k": 1, "g": 0}, {"action": "sail"}]
    out = _run(_record(chart_id, inputs))
    assert out["ok"] and out["rejected"] == 0       # the current-allowing helper is on in the sandbox, whatever the viewer has cleared
