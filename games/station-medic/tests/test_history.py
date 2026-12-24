"""R4-SMPC-6: the history list's engine side: rewind to any step, keep the later steps ready, run them again."""

import json

import game
import progress


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def fresh():
    game.ironman = False
    game.game.__init__()
    return call(action="open")


def _two_scans_and_a_borrow():
    """A shift with a scan on offer, three actions in: a borrow, a scan, a borrow. Returns (view, patient, scan)."""
    for sid in progress.ORDER:
        game.game.__init__()
        v = call(action="pick", shift=sid)
        for p in v["patients"]:
            for a in p["actions"]["scan"]:
                if a["ok"]:
                    call(action="borrow", item=0)
                    call(action="scan", p=p["i"], t=a["t"])
                    return call(action="borrow", item=0), p["i"], a["t"]
    raise AssertionError("no shift offers a scan")


def test_a_fresh_shift_has_an_empty_history():
    v = fresh()
    assert v["history"] == {"steps": [], "at": 0, "why": ""}


def test_rewind_keeps_the_later_steps_and_rerun_restores_the_same_state_without_counting_twice():
    fresh()
    v, p, t = _two_scans_and_a_borrow()
    assert [s["ahead"] for s in v["history"]["steps"]] == [False, False, False]
    assert v["history"]["steps"][0]["text"].startswith("Borrow one spare ")
    saved, tally = game.get_state(), v["tally"]
    back = call(action="rewind", to=1)
    assert back["ok"] and back["history"]["at"] == 1 and [s["ahead"] for s in back["history"]["steps"]] == [False, True, True]
    assert back["patients"][p]["readings"][t]["state"] == "unknown" and back["shift"]["cost"] == 1
    again = call(action="rerun", to=3)
    assert again["ok"] and again["history"]["at"] == 3 and again["tally"] == tally
    assert game.get_state() == saved and again["patients"] == v["patients"] and again["log"] == v["log"]
    start = call(action="rewind", to=0)
    assert start["ok"] and start["shift"]["cost"] == 0 and len(start["history"]["steps"]) == 3 and "run" not in game.get_state()


def test_taking_the_waiting_step_keeps_the_rest_and_a_different_one_drops_them():
    fresh()
    _v, p, t = _two_scans_and_a_borrow()
    call(action="rewind", to=0)
    same = call(action="borrow", item=0)
    assert [s["ahead"] for s in same["history"]["steps"]] == [False, True, True]
    other = call(action="borrow", item=0)          # the scan was waiting, so this is a new line
    assert [s["ahead"] for s in other["history"]["steps"]] == [False, False]


def test_undo_leaves_the_step_waiting_and_restore_and_leaving_clear_the_list():
    fresh()
    v, _p, _t = _two_scans_and_a_borrow()
    undone = call(action="undo")
    assert undone["history"]["at"] == 2 and undone["history"]["steps"][2]["ahead"]
    assert call(action="restore")["history"]["steps"] == []
    call(action="borrow", item=0)
    call(action="borrow", item=0)
    call(action="rewind", to=1)
    sid = v["shift"]["id"]
    call(action="pick", shift="1-1")
    assert call(action="pick", shift=sid)["history"] == {"steps": call(action="open")["history"]["steps"], "at": 1, "why": ""}
    assert len(call(action="open")["history"]["steps"]) == 1       # the waiting steps were for that visit only


def test_a_finished_shift_can_be_rewound_and_finished_again():
    fresh()
    done = call(action="treat", p=0, x=0)
    assert done["result"] and done["history"]["at"] == 1
    back = call(action="rewind", to=0)
    assert back["ok"] and back["result"] is None and back["totals"]["done"] == 1     # the seal already earned stays
    again = call(action="rerun", to=1)
    assert again["result"]["cost"] == done["result"]["cost"] and again["tally"]["treats"] == 1


def test_bad_steps_are_refused_and_change_nothing():
    fresh()
    call(action="borrow", item=0)
    before = json.dumps(game.get_state(), sort_keys=True)
    for req in ({"action": "rewind", "to": 1}, {"action": "rewind", "to": -1}, {"action": "rewind", "to": "0"},
                {"action": "rewind", "to": True}, {"action": "rewind"}, {"action": "rerun", "to": 2}, {"action": "rerun", "to": 1}):
        r = call(**req)
        assert r["ok"] is False and r["message"], req
    assert json.dumps(game.get_state(), sort_keys=True) == before


def test_ironman_refuses_rewind_and_rerun_and_says_why():
    fresh()
    call(action="ironman", on=True)
    call(action="borrow", item=0)
    v = call(action="borrow", item=0)
    assert v["history"]["why"] == game.IRON_REFUSAL
    assert call(action="rewind", to=0)["message"] == game.IRON_REFUSAL
    off = call(action="ironman", on=False)         # the run was started with it on, so it stays held
    assert off["history"]["why"] == game.IRON_REFUSAL and call(action="rewind", to=1)["ok"] is False
    # and steps waiting from before the switch was turned on cannot be run under it
    fresh()
    call(action="borrow", item=0)
    call(action="rewind", to=0)
    call(action="ironman", on=True)
    assert call(action="rerun", to=1)["message"] == game.IRON_REFUSAL
    call(action="ironman", on=False)


def test_an_old_save_loads_and_the_history_is_rebuilt_from_its_run():
    fresh()
    game.load_state({"run": {"1-1": ["borrow:0"]}})
    v = call(action="open")
    assert v["history"]["at"] == 1 and len(v["history"]["steps"]) == 1
