"""R4-PX-11: the translator pair. The watcher's examples settle the language; the scribe never sees them."""
import json

import game
import room_pair as p


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def room(**more):
    return call(action="room", room="pair", **more)


def test_every_job_is_settled_by_its_examples():
    for i in range(150):
        code = "T-AB%s%s%s" % ("ABCDEFGHJK"[i % 10], "LMNPQRSTUV"[i // 10 % 10], "23456789"[i % 8])
        examples, asked = p.job(code)
        lang = p.language(code)
        assert p.candidates(examples, sorted(lang[0] + lang[1])) == [lang], code
        assert len(asked) == 2 and not {(t, q) for _w, t, q in examples} & set(asked)


def test_each_seat_sees_only_its_half():
    watcher = room(op="seat", code="t-4k7q2", seat="w")["result"]
    scribe = room(op="seat", code="T-4K7Q2", seat="s")["result"]
    assert "examples" in watcher and "wanted" not in watcher
    assert "wanted" in scribe and "examples" not in scribe
    assert room(op="seat", code="T-4K7Q2", seat="w")["result"] == watcher


def test_the_right_reply_counts_and_is_saved():
    code = "T-4K7Q2"
    lang = p.language(code)
    words = [p.say(lang, t, q) for t, q in p.job(code)[1]]
    assert room(op="send", code=code, words=[words[0], words[0]])["result"]["right"] == 1
    assert "rooms" not in game.get_state()
    out = room(op="send", code=code, words=words)
    assert out["result"]["right"] == 2 and out["room"]["solved"] == 1
    saved = json.loads(json.dumps(game.get_state()))
    call(action="reset")
    game.load_state(saved)
    assert room(op="seat", code=code, seat="s")["result"]["done"] is True
    assert "error" in room(op="seat", code="nope")["result"]
    call(action="reset")
    game.load_state({"rooms": {"pair": {"done": ["T-4K7Q2", "x", 3]}}})
    assert game.get_state()["rooms"]["pair"] == {"done": ["T-4K7Q2"]}
