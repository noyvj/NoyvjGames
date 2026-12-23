"""Z-14: Signal's replay. A run is recorded as the seed plus the requests the engine accepted; feeding them back through
the engine in a sandbox gives the same board at every step, and never touches the player's own save."""

import json
from pathlib import Path

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "daily_v1.json").read_text())
LATE = 200      # play on launch day + 200, so every fixture day used below is a finished past day (an archive puzzle)


def begin(g, offset):
    """Set the clock to launch day + offset and boot the engine, like opening the page that day."""
    day = g.set_day(offset)
    assert g.call("boot")["ok"]
    return day


def play(g, requests):
    """Send requests to the live engine; return only the ones it accepted (what the page's recorder keeps)."""
    kept = []
    for req in requests:
        resp = g.call(**req)
        if resp["ok"]:
            kept.append(req)
    return kept


def record_for(seed, mode, accepted, result=None):
    inputs = [{k: v for k, v in req.items() if k != "action"} | {"action": req["action"]} for req in accepted]
    return {"v": 1, "game": "signal", "seed": seed, "mode": mode, "inputs": inputs, "result": result}


def winning_run(g, date, mode):
    truth = FIXTURE["puzzles"]["%s:%s" % (date, mode)]["t"]
    reqs = [{"action": "ping", "r": 4, "c": 4}, {"action": "ping", "r": 1, "c": 1}, {"action": "ping", "r": 4, "c": 4},
            {"action": "mark", "r": 0, "c": 0}, {"action": "mark", "r": 3, "c": 3}, {"action": "clear_marks"}]
    reqs += [{"action": "mark", "r": r, "c": c} for r, c in truth] + [{"action": "commit"}]
    assert g.call("open", date=date, mode=mode)["ok"]
    return truth, play(g, reqs)


def strip(frame_view):
    return {k: frame_view[k] for k in ("pings", "marks", "status", "pings_left", "truth", "guess", "result")}


def test_replay_matches_the_live_run_over_fixture_days(g, game):
    days = sorted({k.split(":")[0] for k in FIXTURE["puzzles"]})[3:40:5]
    assert len(days) >= 7
    for mode in ("easy", "hard"):
        for date in days:
            begin(g, LATE)
            truth, accepted = winning_run(g, date, mode)
            live = g.call("view")["view"]
            assert live["status"] == "won"
            assert accepted[2] == {"action": "mark", "r": 3, "c": 3}       # the repeated ping and the outer-ring mark were refused, so they are not recorded
            out = game.replay_record(record_for(date, mode, accepted))
            assert out["ok"] and out["rejected"] == 0 and out["steps"] == len(accepted)
            last = out["frames"][-1]["view"]
            assert strip(last) == strip(live), (date, mode)
            assert sorted(last["truth"]) == sorted(truth) and last["status"] == "won"
            first = out["frames"][0]["view"]
            assert first["pings"] == [] and first["status"] == "inprogress" and first["session"]["date"] == date


def test_every_step_matches_what_the_player_saw(g, game):
    begin(g, LATE)
    date, mode = "2026-10-05", "hard"
    assert g.call("open", date=date, mode=mode)["ok"]
    seen = [strip(g.call("view")["view"])]
    accepted = []
    for req in ({"action": "ping", "r": 4, "c": 4}, {"action": "ping", "r": 2, "c": 6}, {"action": "mark", "r": 3, "c": 3},
                {"action": "mark", "r": 3, "c": 3}, {"action": "ping", "r": 4, "c": 4}, {"action": "give_up"}):
        resp = g.call(**req)
        if resp["ok"]:
            accepted.append(req)
            seen.append(strip(resp["view"]))
    out = game.replay_record(record_for(date, mode, accepted))
    assert [strip(f["view"]) for f in out["frames"]] == seen
    assert out["frames"][-1]["view"]["status"] == "lost" and out["frames"][-1]["view"]["truth"]


def test_practice_replay_and_determinism(g, game):
    begin(g, LATE)
    for preset in ("easy", "hard", "wide"):
        resp = g.call("practice", mode=preset)
        assert resp["ok"], resp["error"]
        code = g.call("view")["view"]["session"]["code"]
        accepted = play(g, [{"action": "ping", "r": 5, "c": 5}, {"action": "ping", "r": 2, "c": 3}, {"action": "give_up"}])
        live = g.call("view")["view"]
        rec = record_for(code, preset, accepted, {"won": False, "score": 2, "stats": [live["board"]["par"]]})
        a, b = game.replay_record(rec), game.replay_record(rec)
        assert a["ok"] and json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
        assert strip(a["frames"][-1]["view"]) == strip(live)
        assert json.loads(game.replay_run(json.dumps(rec))) == json.loads(json.dumps(a))


def test_a_replay_never_touches_the_players_state(g, game):
    begin(g, LATE)
    g.call("open", date="2026-10-01", mode="easy")
    play(g, [{"action": "ping", "r": 4, "c": 4}])
    g.call("practice", mode="easy")
    play(g, [{"action": "ping", "r": 2, "c": 2}])
    before_state = json.dumps(game.get_state(), sort_keys=True)
    before = (game.S, game._cur, game._last_today, game._clock)
    truth = FIXTURE["puzzles"]["2026-10-09:easy"]["t"]
    rec = record_for("2026-10-09", "easy", [{"action": "ping", "r": 4, "c": 4}] + [{"action": "mark", "r": r, "c": c} for r, c in truth] + [{"action": "commit"}])
    out = game.replay_record(rec)
    assert out["ok"] and out["frames"][-1]["view"]["status"] == "won"
    assert json.dumps(game.get_state(), sort_keys=True) == before_state          # no day record, no stats, no achievements
    assert (game.S, game._cur, game._last_today, game._clock) == before
    assert game.S["days"].get("2026-10-09:easy") is None and game.S["practice_stats"]["easy"]["played"] == 0
    game.replay_record(dict(rec, seed="2999-01-01"))                              # a refused replay restores too
    assert game.S is before[0] and game._clock is before[3]


def test_the_sandbox_is_restored_even_when_the_engine_raises(g, game, monkeypatch):
    begin(g, LATE)
    before = (game.S, game._cur, game._clock)

    def boom(req):
        raise RuntimeError("engine fell over")

    import signal_replay
    monkeypatch.setattr(signal_replay, "handle_dict", boom)
    out = game.replay_record(record_for("2026-10-05", "easy", []))
    assert out["ok"] is False and out["error"] == "start"
    assert (game.S, game._cur, game._clock) == before


def test_future_and_unfinished_today_are_refused(g, game):
    today = begin(g, 0)
    future = game.replay_record(record_for("2026-10-30", "easy", []))
    assert future["ok"] is False and future["error"] == "future"
    peek = game.replay_record(record_for(today, "easy", [{"action": "give_up"}]))
    assert peek["ok"] is False and peek["error"] == "today"
    mine = FIXTURE["puzzles"]["%s:easy" % today]["t"]
    assert g.call("ping", r=4, c=4)["ok"]
    for r, c in mine:
        g.call("mark", r=r, c=c)
    assert g.call("commit")["ok"]
    assert game.replay_record(record_for(today, "easy", [{"action": "ping", "r": 4, "c": 4}]))["ok"] is True
    assert game.replay_record(record_for(today, "hard", []))["error"] == "today"       # the hard daily is still unfinished
    assert game.S["days"][today + ":easy"]["pings_used"] == 1


def test_seed_and_mode_must_agree_and_exist(g, game):
    begin(g, LATE)
    assert g.call("practice", mode="wide")["ok"]
    code = g.call("view")["view"]["session"]["code"]
    assert game.replay_record(record_for(code, "wide", []))["ok"]
    assert game.replay_record(record_for(code, "easy", []))["error"] == "seed"
    assert game.replay_record(record_for("2026-10-05", "wide", []))["error"] == "seed"       # wide has no daily
    assert game.replay_record(record_for("2020-01-01", "easy", []))["error"] == "seed"       # before launch
    assert game.replay_record(record_for("2026-02-31", "easy", []))["error"] == "seed"
    assert game.replay_record(record_for("P-ZZZZZZ", "easy", []))["error"] == "seed"


def test_a_stale_move_is_kept_as_a_rejected_step(g, game):
    begin(g, LATE)
    rec = record_for("2026-10-05", "easy", [{"action": "ping", "r": 4, "c": 4}, {"action": "ping", "r": 4, "c": 4},
                                            {"action": "mark", "r": 0, "c": 0}])
    out = game.replay_record(rec)
    assert out["ok"] and out["rejected"] == 2 and [f["ok"] for f in out["frames"]] == [True, True, False, False]
    assert out["frames"][2]["message"] == "You already pinged E5."
    assert out["frames"][3]["message"] == "Nothing broadcasts from the outer ring."


def test_replay_run_refuses_hostile_text_and_never_raises(g, game):
    begin(g, LATE)
    for text in ("", "not json", "[]", "null", json.dumps({"v": 1}), "x" * 31000, None, 5,
                 json.dumps(record_for("2026-10-05", "easy", [{"action": "reset"}])),
                 json.dumps(record_for("2026-10-05", "easy", [{"action": "settings", "show_streaks": 1}])),
                 json.dumps(dict(record_for("2026-10-05", "easy", []), game="tide"))):
        out = json.loads(game.replay_run(text))
        assert out["ok"] is False and out["message"], text
    assert game.S["settings"]["show_streaks"] is False


def test_assist_shading_follows_the_viewers_setting(g, game):
    begin(g, LATE)
    rec = record_for("2026-10-05", "easy", [{"action": "ping", "r": 4, "c": 4}])
    on = game.replay_record(rec)["frames"][-1]["view"]["possible"]
    assert on is not None
    assert g.call("settings", assist_shading=False)["ok"]
    assert game.replay_record(rec)["frames"][-1]["view"]["possible"] is None
