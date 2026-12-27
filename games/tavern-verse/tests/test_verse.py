"""Singer's Verses' own rules: the shape, the flow, the notes, and a proof that every song has one order and needs every note."""

import itertools

import levels
import rules
import song


def test_every_song_has_one_order_and_needs_every_note():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            truth = list(range(len(level["lines"])))
            assert song.solutions(level, limit=3) == [truth], level["id"]
            for note in level["notes"]:
                rest = [n for n in level["notes"] if n is not note]
                assert len(song.solutions(level, rest)) == 2, (level["id"], note)
            assert sorted(level["start"]) == truth and not any(a == b for a, b in enumerate(level["start"]))
            assert len({line["text"] for line in level["lines"]}) == len(level["lines"])
            total += 1
    assert total == 20


def test_the_solver_agrees_with_trying_every_order_on_a_short_song():
    level = levels.CHAPTERS[0]["levels"][0]
    every = [list(p) for p in itertools.permutations(range(4)) if song.fits(level, list(p))]
    assert every == [[0, 1, 2, 3]]


def test_shape_flow_and_notes():
    level = {"lines": [{"text": "The lamp is lit,", "beats": 3, "rhyme": "-it"}, {"text": "so come and sit.", "beats": 2, "rhyme": "-it"},
                       {"text": "Good night.", "beats": 1, "rhyme": "-ight"}], "notes": [], "start": [2, 0, 1]}
    assert song.shape(level) == [(3, "A"), (2, "A"), (1, "B")]
    assert song.flows(level, 0, 1) and not song.flows(level, 0, 2) and song.flows(level, 1, 2)
    assert song.problems(level, [1, None, None], 0) == ["beats", "flow"]
    assert "rhyme" in song.problems(level, [0, 2, None], 1)
    assert song.note_holds(level, [0, 1, 2], ["next", 0, 1]) and not song.note_holds(level, [1, 0, 2], ["before", 0, 1])
    assert song.note_holds(level, [None, 1, 2], ["at", 0, 0]) is None
    assert "\u201clamp\u201d" in song.note_words(level, ["at", 0, 0])


def test_placing_and_refusals():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, _ = rules.move(level, work, {"do": "put", "line": 2, "slot": 0})
    moved, _ = rules.move(level, one, {"do": "put", "line": 2, "slot": 3})
    assert moved["slots"] == [None, None, None, 2] and work["slots"][0] is None
    for bad in ({"do": "put", "line": 9, "slot": 0}, {"do": "put", "line": 0, "slot": True}, {"do": "lift", "slot": 1}, {"do": "x", "slot": 0}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"slots": [1, 1, None, None]}) is None
