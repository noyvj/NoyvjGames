"""R4-PX-13: the grammar filter."""
import json

import game
import room_filter as f


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def test_every_round_mixes_readable_and_garbled():
    for planet, messages in f.ROUNDS:
        verdicts = [f.truth(planet, m) for m in messages]
        assert len(messages) == 6 and 2 <= sum(verdicts) <= 4, (planet, messages, verdicts)
        assert len(set(messages)) == 6


def test_only_contacted_worlds_have_rounds_and_no_verdict_is_sent_early():
    game.state.contact["pulse"] = True
    rounds = call(action="room", room="filter")["room"]["rounds"]
    assert [r["planet"] for r in rounds] == ["pulse"] * 3 and "readable" not in rounds[0]
    assert call(action="room", room="filter", op="sort", round="round4", picks=[])["result"] is None


def test_a_check_counts_and_a_perfect_one_keeps_the_round():
    game.state.contact["pulse"] = True
    right = [i for i, m in enumerate(f.ROUNDS[0][1]) if f.truth("pulse", m)]
    wrong = call(action="room", room="filter", op="sort", round="round1", picks=right[1:])
    assert wrong["result"] == {"round": "round1", "right": 5, "total": 6} and "rooms" not in game.get_state()
    done = call(action="room", room="filter", op="sort", round="round1", picks=right)
    assert done["result"]["right"] == 6 and done["room"]["rounds"][0]["done"]
    assert game.get_state()["rooms"]["filter"] == {"done": ["round1"]}
