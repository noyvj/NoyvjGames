"""R4-PX-17: every sign-tile board is solvable, and only by changing a rule."""
import json

import game
import room_tiles as t


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def solve(rows, frozen=False, limit=80000):
    """Breadth-first search; `frozen` forbids moving any sign."""
    walls, probe, things = t.parse(rows)
    signs = {k: v for k, v in things.items() if v in t.NOUNS or v in t.PROPS}
    seen, frontier = {(probe, frozenset(things.items()))}, [(probe, things, "")]
    while frontier and len(seen) <= limit:
        nxt = []
        for p, held, path in frontier:
            for d in "UDLR":
                q, after = t.step(walls, p, held, d)
                if frozen and {k: v for k, v in after.items() if v in t.NOUNS or v in t.PROPS} != signs:
                    continue
                key = (q, frozenset(after.items()))
                if key in seen:
                    continue
                seen.add(key)
                if t.won(q, after):
                    return path + d
                nxt.append((q, after, path + d))
        frontier = nxt
    return None


def test_every_board_is_solvable_only_by_moving_signs():
    assert len(t.LEVELS) == 8
    for rows in t.LEVELS:
        assert len({len(r) for r in rows}) == 1
        assert solve(rows), rows
        assert solve(rows, frozen=True, limit=20000) is None, rows


def test_playing_a_solution_marks_the_board_done_and_saves_only_that():
    moves = solve(t.LEVELS[0])
    part = call(action="room", room="tiles", op="play", level=0, moves=moves[:-1])
    assert not part["result"]["won"] and "rooms" not in game.get_state()
    done = call(action="room", room="tiles", op="play", level=0, moves=moves + "UUUU")
    assert done["result"]["won"] and done["room"]["levels"][0]
    assert game.get_state()["rooms"] == {"tiles": {"done": ["board1"]}}


def test_rules_and_pushing():
    walls, probe, things = t.parse(("#######", "#@RSr.#", "#######"))
    assert t.rules(things) == {("r", "solid")}
    assert t.step(walls, probe, things, "R")[0] == probe          # the signs would have to push into a solid stone
    walls, probe, things = t.parse(("#########", "#@r.RL..#", "#########"))
    moved, after = t.step(walls, probe, things, "R")
    assert moved == (2, 1) and after[(3, 1)] == "r"


def test_junk_moves_are_ignored():
    for junk in ({"level": 99, "moves": "U"}, {"level": True, "moves": "U"}, {"level": 0, "moves": 5}):
        assert call(action="room", room="tiles", op="play", **junk)["result"] is None
    assert call(action="room", room="tiles", op="play", level=0, moves="xyz!")["result"]["moves"] == ""
