"""R4-PX-6: the listening post plays only what has already been decoded."""
import json

import game


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def lines():
    return call(action="room", room="listen")["room"]["lines"]


def test_only_received_messages_from_contacted_worlds_play():
    game.state.contact["pulse"] = True
    assert lines() == []
    call(action="next_scene")
    call(action="next_scene", planet="compound")          # no contact with planet 2 yet
    assert [x["planet"] for x in lines()] == ["Planet 1"] and "lamp" in lines()[0]["text"]


def test_hearing_counts_and_is_saved():
    for planet in ("pulse", "compound", "bridge", "tally", "turning"):
        game.state.contact[planet] = True
        for _ in range(20):
            call(action="next_scene", planet=planet)
    all_lines = lines()
    for line in all_lines:
        assert line["words"] and line["text"]
        call(action="room", room="listen", op="heard", line=line["id"])
    entry = next(r for r in call(action="room")["rooms"] if r["id"] == "listen")
    assert entry["done"] == entry["total"] == len(all_lines)
    saved = json.loads(json.dumps(game.get_state()))
    call(action="reset")
    game.load_state(saved)
    assert len(game.get_state()["rooms"]["listen"]["done"]) == len(all_lines)
    assert call(action="room", room="listen", op="heard", line="pulse:nope")["result"] is None
