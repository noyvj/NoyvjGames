"""Dream Threads' own rules: crossing, knots, depth, and a proof that every dream settles in exactly one way."""

import itertools

import levels
import rules
import threads


def test_every_dream_settles_in_exactly_one_way():
    total = 0
    for chapter in levels.CHAPTERS:
        for dream in chapter["levels"]:
            assert threads.solutions(dream) == [dream["answer"]], dream["id"]
            for i in range(len(dream["knots"])):
                rest = dict(dream, knots=dream["knots"][:i] + dream["knots"][i + 1:])
                assert len(threads.solutions(rest)) == 2, (dream["id"], i)
            if dream["depth"] is not None:
                assert len(threads.solutions(dict(dream, depth=None))) == 2, dream["id"]
            assert rules.solved(dream, {"threads": dream["answer"]})
            total += 1
    assert total == 20


def pairings(places):
    if not places:
        yield []
        return
    first = places[0]
    for other in places[1:]:
        rest = [p for p in places if p not in (first, other)]
        for tail in pairings(rest):
            yield [(first, other)] + tail


def test_the_search_agrees_with_trying_everything():
    for dream in levels.CHAPTERS[0]["levels"] + levels.CHAPTERS[1]["levels"][:2]:
        brute = []
        for pairs in pairings(list(range(len(dream["signs"])))):
            if any(dream["signs"][a] != dream["signs"][b] for a, b in pairs):
                continue
            for sides in itertools.product((0, 1), repeat=len(pairs)):
                held = sorted([a, b, s] for (a, b), s in zip(pairs, sides))
                if threads.settled(dream, held):
                    brute.append(held)
        assert brute == [dream["answer"]], dream["id"]


def test_crossing_knots_depth_and_moves():
    assert threads.crosses([0, 2, 0], [1, 3, 0]) and not threads.crosses([0, 2, 0], [1, 3, 1]) and not threads.crosses([0, 3, 0], [1, 2, 0])
    dream = {"signs": ["moon", "leaf", "moon", "leaf", "key", "key"], "knots": [[0, 4]], "depth": 1}
    assert threads.knotted(dream, [4, 5, 0]) and not threads.knotted(dream, [4, 5, 1])
    assert threads.too_deep(dream, [[0, 3, 0], [1, 2, 0]]) and not threads.too_deep(dict(dream, depth=None), [[0, 3, 0], [1, 2, 0]])
    work = rules.start(dream)
    one = rules.move(dream, work, {"do": "join", "a": 2, "b": 0, "side": 0})[0]
    assert one == {"threads": [[0, 2, 0]]} and work == {"threads": []}
    two, message = rules.move(dream, one, {"do": "join", "a": 1, "b": 3, "side": 0})
    assert "cross" in message and threads.troubles(dream, two["threads"])[0] == {0, 1}
    assert rules.move(dream, two, {"do": "flip", "at": 3})[0] == {"threads": [[0, 2, 0], [1, 3, 1]]}
    assert rules.move(dream, one, {"do": "cut", "at": 2})[0] == work
    for bad in ({"do": "join", "a": 0, "b": 4, "side": 0}, {"do": "join", "a": 1, "b": 3, "side": 2}, {"do": "join", "a": 1, "b": 1, "side": 0},
                {"do": "join", "a": True, "b": 3, "side": 0}, {"do": "cut", "at": 4}, {"do": "cut", "at": 99}, {"do": "snip", "at": 0}):
        assert rules.move(dream, one, bad)[0] is None, bad
    assert rules.clean(dream, {"threads": [[2, 0, 0]]}) is None and rules.clean(dream, {"threads": [[0, 1, 0]]}) is None
    assert rules.clean(dream, {"threads": [[0, 2, 0], [0, 2, 1]]}) is None


def test_the_suggestion_cuts_a_thread_that_cannot_stay():
    seen = 0
    for chapter in rules.CHAPTERS:
        for level in chapter["levels"]:
            pairs = [t[:2] for t in level["answer"]]
            for a, b in ((a, b) for a in range(len(level["signs"])) for b in range(a + 1, len(level["signs"]))):
                if level["signs"][a] != level["signs"][b] or [a, b] in pairs:
                    continue
                seen += 1
                told = rules.hint(level, {"threads": [[a, b, 0]]})
                assert told["hint"].startswith("The thread between places %d and %d" % (a + 1, b + 1)), (level["id"], told["hint"])
    assert seen, "no dream has a wrong pairing, so this proves nothing"
