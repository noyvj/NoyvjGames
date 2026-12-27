"""The engine through handle(): planning, replay and report, re-routing, seals, suggestions, difficulty."""

import json

import game
import rounds
import state as states
from helpers import deliver, enter, fresh, h


def test_a_fresh_game_saves_as_nothing_and_offers_the_first_round():
    view = fresh()
    assert game.get_state() == {} and view["desk"] is None and view["stats"]["next_round"] == "r1-1"
    assert len(view["board"]) == 6 and view["stats"]["met"] == 0
    assert not any(c["got"] or c["note"] for s in view["album"] for c in s["cards"])
    assert not any(r["met"] or r["line"] for r in view["register"])


def test_planning_adds_cuts_and_refuses():
    fresh()
    view = h("start", round="r1-1")
    rnd = states.CAMPAIGN["r1-1"]
    assert view["desk"]["stops"][0]["station"] == rnd["home"]
    assert not h("go", station=rnd["home"])["ok"] and not h("go", station="nowhere")["ok"] and not h("undo")["ok"]
    near = view["desk"]["next"][0]["id"]
    assert h("go", station=near)["ok"] and len(game.game.bench["stops"]) == 2
    assert h("undo")["ok"] and len(game.game.bench["stops"]) == 1
    h("go", station=near)
    assert h("cut", keep=0)["ok"] and len(game.game.bench["stops"]) == 1 and not h("cut", keep=5)["ok"]
    wrong = next(p["id"] for p in rnd["parcels"] if p["from"] != rnd["home"]) if any(p["from"] != rnd["home"] for p in rnd["parcels"]) else 9
    assert not h("load", stop=0, parcel=wrong)["ok"] and not h("load", stop=4, parcel=0)["ok"]


def test_a_failed_launch_keeps_the_plan_and_says_why():
    fresh()
    h("start", round="r1-4")
    view = h("launch")
    assert view["delivered"] is False and view["desk"]["failed"] and view["replay"]["left"]
    assert all(line.startswith("The ") for line in view["replay"]["left"]) and view["done"] is None
    assert game.game.bench and not game.game.delivered
    rnd = states.CAMPAIGN["r1-4"]
    enter(rnd["ref"])
    view = h("launch")
    assert view["delivered"] and view["done"]["new"] and game.game.second
    assert "second_post" in game.get_state()["achievements_earned"]


def test_the_replay_has_a_frame_for_every_stop_flown():
    fresh()
    view = deliver("r2-6")
    frames = view["replay"]["frames"]
    assert [f["index"] for f in frames] == list(range(len(frames))) and frames[-1]["left"] == 0
    assert view["replay"]["spent"] == states.CAMPAIGN["r2-6"]["par"] and view["replay"]["fail"] is None
    assert view["desk"] is None and "Thrifty and Unaided" in " ".join(view["done"]["notes"])


def test_suggestions_alone_deliver_every_round_and_cost_only_the_unaided_seal():
    fresh()
    for rid in states.IDS:
        h("start", round=rid)
        for _ in range(80):
            if "Press Launch" in h("hint")["message"]:
                break
        assert h("launch")["delivered"], rid
    assert all(s["thrifty"] and not s["unaided"] for s in game.game.delivered.values()) and len(game.game.delivered) == 36


def test_suggestions_work_from_a_wrong_start():
    fresh()
    h("start", round="r3-5")
    view = h("start", round="r3-5")
    for station in [view["desk"]["next"][0]["id"]]:
        h("go", station=station)
    assert h("hint")["ok"] and h("hint")["ok"]
    for _ in range(80):
        if "Press Launch" in h("hint")["message"]:
            break
    assert h("launch")["delivered"]


def test_difficulty_only_changes_what_the_plan_tells():
    fresh("easy")
    h("start", round="r1-4")
    enter(states.CAMPAIGN["r1-4"]["ref"][:3])
    easy = h("open")["desk"]["stops"][2]
    assert {"hold", "events", "fuel", "hop"} <= set(easy)
    normal = h("difficulty", level="normal")["desk"]["stops"][2]
    assert "fuel" in normal and "hold" not in normal
    hard = h("difficulty", level="hard")["desk"]["stops"][2]
    assert not {"fuel", "hop", "hold", "events"} & set(hard)
    assert not h("difficulty", level="expert")["ok"] and "difficulty" not in json.dumps(game.get_state())


def test_everything_can_be_collected():
    fresh()
    for rid in states.IDS:
        view = deliver(rid)
    for number in range(1, 11):
        view = deliver("night-%d" % number)
    summary = view["achievements_summary"]
    assert summary["earned"] == summary["total"] - 1, "only Second Post needs a failed launch"
    h("start", round="r1-1")
    h("launch")
    deliver_again = h("start", round="r1-1")
    assert deliver_again["ok"]
    h("launch")
    enter(states.CAMPAIGN["r1-1"]["ref"])
    view = h("launch")
    assert view["achievements_summary"]["earned"] == view["achievements_summary"]["total"]
    assert view["stats"]["night"] == 10 and view["stats"]["met"] == 24 and not view["goals"]
    assert len(rounds.ROUNDS) == view["stats"]["delivered"]


def test_junk_requests_are_answered_not_raised():
    fresh()
    for junk in ("", "[]", "{", '{"action": 3}'):
        assert "error" in json.loads(game.handle(junk))
    h("start", round="r1-1")
    for request in ({"action": "go", "station": 4}, {"action": "load", "stop": "0", "parcel": 1}, {"action": "cut", "keep": True},
                    {"action": "start", "round": "night-0"}, {"action": "start", "round": "night-9999999"}):
        assert json.loads(game.handle(json.dumps(request)))["ok"] is False
