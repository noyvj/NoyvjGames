"""R4-PX-1: the machine world's instruction set can be worked out, and every job has a program."""
import itertools
import json

import game
import room_machine as m


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def test_only_one_meaning_of_the_signs_gives_the_recorded_runs():
    records = [m.run(p) for p in m.EXAMPLES]
    assert not any(r[3] for r in records)
    fitting = [c for c in itertools.permutations(m.OPS) if all(m.run(p, c) == r for p, r in zip(m.EXAMPLES, records))]
    assert fitting == [m.CODE]
    assert len(set(m.SHAPES)) == len(m.CODE) == 8


def test_every_job_has_a_program_within_its_limit():
    for _text, want, limit, reference in m.JOBS:
        strip, _store, _spare, early = m.run(reference)
        assert tuple(strip) == want and len(reference) <= limit <= m.MAX_PROGRAM and not early


def test_a_loop_that_never_ends_is_stopped():
    forever = [m.CODE.index(n) for n in ("up", "copy", "show", "again")]
    assert m.run(forever)[3] is True


def test_running_a_right_program_finishes_the_job_and_meanings_wait_for_all():
    game.state.contact["pulse"] = True
    room = call(action="room", room="machine")["room"]
    assert "meanings" not in room and "CODE" not in json.dumps(room) and len(room["records"]) == 5
    for index, (_text, _want, _limit, reference) in enumerate(m.JOBS):
        out = call(action="room", room="machine", op="run", program=list(reference), job="job%d" % (index + 1))
        assert out["result"]["met"], index
    assert len(out["room"]["meanings"]) == 8
    for junk in ({"program": [9]}, {"program": "01"}, {"program": [0] * 40}):
        assert call(action="room", room="machine", op="run", **junk)["result"] is None
