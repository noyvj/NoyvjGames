"""The beat rules and Wick's four habits, each on a small net of its own."""

import plan

LINE = [("hm", "sd", "open"), ("sd", "pl", "open"), ("sd", "ct", "flaky"), ("hm", "ct", "down")]


def evening(faults=(), msgs=None, hold=2, beats=5, ignored=None):
    data = {"id": "t", "links": LINE, "hold": hold, "beats": beats, "faults": list(faults),
            "msgs": msgs or [{"id": "A", "from": "hm", "to": ["pl"], "text": ""}]}
    if ignored:
        data["ignored"] = ignored
    return plan.Evening(data)


def run(ev, *beats_):
    state, seen = plan.start(ev), []
    for lines in beats_:
        said = []
        for token in lines:
            assert plan.refusal(ev, state, said, token) == "", (token, plan.refusal(ev, state, said, token))
            said.append(token)
        state, events = plan.play(ev, state, said)
        seen.append([e["type"] for e in events])
    return state, seen


def test_a_message_hops_one_line_a_beat_and_arrives():
    ev = evening()
    state, seen = run(ev, ["s:A:hm>sd"], ["s:A:sd>pl"])
    assert plan.grade(ev, state) == "delivered" and plan.finished(ev, state)
    assert seen == [["move"], ["move", "arrive"]]


def test_the_same_message_cannot_move_twice_and_one_line_carries_one_message():
    ev = evening(msgs=[{"id": "A", "from": "hm", "to": ["pl"], "text": ""}, {"id": "B", "from": "hm", "to": ["pl"], "text": ""}], hold=3)
    state = plan.start(ev)
    assert "not there" in plan.refusal(ev, state, ["s:A:hm>sd"], "s:A:sd>pl")
    assert "already carries" in plan.refusal(ev, state, ["s:A:hm>sd"], "s:B:hm>sd")
    assert "broken" in plan.refusal(ev, state, [], "s:A:hm>ct")
    assert "no such line" in plan.refusal(ev, state, [], "s:A:hm>pl")
    assert plan.refusal(ev, state, [], "rubbish") and plan.refusal(ev, state, [], "n:hm-sd")


def test_wick_holds_only_so_many_lines():
    ev = evening(msgs=[{"id": "A", "from": "hm", "to": ["pl"], "text": ""}, {"id": "B", "from": "pl", "to": ["hm"], "text": ""}], hold=1)
    assert "only 1 line" in plan.refusal(ev, plan.start(ev), ["s:A:hm>sd"], "s:B:pl>sd")


def test_flickering_lines_work_on_odd_beats_only():
    ev = evening()
    state = plan.start(ev)
    assert plan.refusal(ev, state, [], "s:A:hm>sd") == ""
    state, _ = run(ev, ["s:A:hm>sd"])
    assert "dark" in plan.refusal(ev, state, [], "s:A:sd>ct")
    state, _ = run(ev, ["s:A:hm>sd"], [])
    assert plan.refusal(ev, state, [], "s:A:sd>ct") == ""


def test_forgetting_drops_the_first_line_unless_it_is_remember_this():
    ev = evening(["forgets"], hold=2)
    state, seen = run(ev, ["s:A:hm>sd"])
    assert seen[0] == ["lost"] and state[0][0] == ("hm",)
    state, seen = run(ev, ["r", "s:A:hm>sd"], ["s:A:sd>pl"])
    assert plan.grade(ev, state) == "delivered"
    state, seen = run(ev, ["r"], [], ["s:A:hm>sd"])
    assert seen[2] == ["lost"], "the promise holds for one more beat only"


def test_a_flicker_makes_wick_repeat_itself_and_hold_one_line_less():
    ev = evening(["echo"], msgs=[{"id": "A", "from": "sd", "to": ["ct"], "text": ""}, {"id": "B", "from": "hm", "to": ["pl"], "text": ""}], hold=1)
    state, _ = run(ev, ["s:A:sd>ct"])
    assert state[4] == 1 and plan.capacity(ev, state) == 0
    assert "repeating" in plan.refusal(ev, state, [], "s:B:hm>sd")
    state, _ = plan.play(ev, state, [])
    assert plan.capacity(ev, state) == 1


def test_an_ignored_line_needs_a_nudge_first():
    ev = evening(["ignores"], ignored="hm-sd")
    _state, seen = run(ev, ["s:A:hm>sd"])
    assert seen[0] == ["ignored"]
    state, seen = run(ev, ["n:hm-sd", "s:A:hm>sd"])
    assert seen[0] == ["move"] and state[0][0] == ("sd",)
    _state, seen = run(ev, ["s:A:hm>sd", "n:hm-sd"])
    assert seen[0] == ["ignored"], "the nudge must come first"


def test_a_shy_wick_fills_a_quiet_beat():
    ev = evening(["shy"])
    state, seen = run(ev, [])
    assert seen[0] == ["wander"] and state[0][0] == ("sd",)


def test_two_copies_reach_two_addresses():
    ev = evening(msgs=[{"id": "A", "from": "sd", "to": ["hm", "pl"], "text": ""}])
    state, _ = run(ev, ["c:A:sd>hm"], ["s:A:sd>pl"])
    assert plan.grade(ev, state) == "delivered"
    one = evening()
    assert "one address" in plan.refusal(one, plan.start(one), [], "c:A:hm>sd")


def test_a_deadline_missed_is_late_not_lost():
    ev = evening(msgs=[{"id": "A", "from": "hm", "to": ["pl"], "by": 1, "text": ""}])
    state, seen = run(ev, ["s:A:hm>sd"])
    assert plan.finished(ev, state) and plan.grade(ev, state) == "quiet"


def test_replay_refuses_what_could_not_have_happened():
    ev = evening()
    assert plan.replay(ev, [["s:A:hm>sd"]]) is not None
    assert plan.replay(ev, [["s:A:sd>pl"]]) is None
    assert plan.replay(ev, [["s:A:hm>sd"], ["s:A:sd>pl"], []]) is None, "nothing happens after the Evening is over"
    assert plan.replay(ev, [3]) is None
