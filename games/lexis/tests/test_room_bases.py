"""R4-PX-16: tally crates in base 5 or 12, each settled by its own samples."""
import json

import game
import room_bases


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def test_every_crate_has_exactly_one_reading():
    for base, big, samples, targets in room_bases.LEVELS:
        assert base in (5, 12) and room_bases.fitting(samples) == [(base, big)]
        shown = {g for g, _a in samples}
        assert targets and not shown & set(targets) and all(max(g) < base for g in targets)
    assert {(b, o) for b, o, _s, _t in room_bases.LEVELS} == {(5, True), (5, False), (12, True), (12, False)}


def test_the_room_waits_for_contact_and_never_sends_the_answer():
    listed = call(action="room")["rooms"]
    assert next(r for r in listed if r["id"] == "bases")["locked"]
    assert call(action="room", room="bases")["room"] is None
    game.state.contact["pulse"] = True
    level = call(action="room", room="bases")["room"]["levels"][0]
    assert "solved" not in level and "rule" not in level


def test_checking_counts_right_readings_and_keeps_solved_crates():
    game.state.contact["pulse"] = True
    wrong = call(action="room", room="bases", op="check", level="crate1", answers=[16, 0])
    assert wrong["result"] == {"level": "crate1", "right": 1, "total": 2} and "rooms" not in game.get_state()
    good = call(action="room", room="bases", op="check", level="crate1", answers=[16, 15])
    assert good["result"]["right"] == 2 and good["room"]["levels"][0]["solved"] == [16, 15]
    saved = json.loads(json.dumps(game.get_state()))
    call(action="reset")
    game.load_state(saved)
    assert call(action="room")["rooms"][1]["done"] == 1
    for junk in ({"level": "crate9999", "answers": [1]}, {"level": "crate2", "answers": "7"}, {}):
        assert call(action="room", room="bases", op="check", **junk)["result"] is None
    call(action="reset")
    game.load_state({"rooms": {"bases": {"done": ["crate1", "nope", 4]}}})
    assert game.get_state()["rooms"] == {"bases": {"done": ["crate1"]}}
