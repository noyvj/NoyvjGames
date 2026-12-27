"""Frost Cloths' own rules: where a sheet can lie, the fewest-sheet solver, the stored beds, laying and lifting and the suggestions."""

import itertools

import frost
import levels
import rules


def _all():
    return [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_the_solver_matches_trying_every_set():
    plot, stock = ["tt.x", "ttkt", ".t.t"], {"square": 2, "pair": 3}
    spots = [(k, t, r, c) for k in stock for t in frost.turns(k) for r in range(3) for c in range(4) if frost.lies(plot, (k, t, r, c))]
    want = set(frost.tender(plot))
    brute = next(n for n in range(1, 6) for combo in itertools.combinations(spots, n)
                 if want <= {cell for s in combo for cell in frost.cells(s)} and all(sum(s[0] == k for s in combo) <= v for k, v in stock.items()))
    assert len(frost.fewest(plot, stock)) == brute


def test_every_bed_has_a_proved_fewest_covering():
    for level in _all():
        done = rules.answer(level, rules.start(level))
        assert rules.solved(level, done) and rules.clean(level, done) == done, level["id"]
        assert len(frost.fewest(level["map"], level["stock"])) == len(level["solution"]), level["id"]


def test_canes_hardy_plants_the_shed_and_the_edges():
    level = levels.CHAPTERS[2]["levels"][0]
    plot = level["map"]
    blocked = next((r, c) for r, row in enumerate(plot) for c, ch in enumerate(row) if ch in "kx")
    assert rules.move(level, rules.start(level), {"do": "lay", "kind": "pair", "turn": 0, "r": blocked[0], "c": blocked[1]})[0] is None \
        or blocked[1] == len(plot[0]) - 1
    level = levels.CHAPTERS[0]["levels"][0]
    work = rules.move(level, rules.start(level), {"do": "lay", "kind": "square", "turn": 1, "r": 4, "c": 4})[0]
    assert work == {"sheets": [["square", 0, 3, 3]]}, "a sheet tapped at the edge slides back inside"
    assert rules.move(level, work, {"do": "lay", "kind": "square", "r": 3, "c": 3})[0] is None, "the same sheet twice"
    assert rules.move(level, work, {"do": "lift", "r": 4, "c": 4})[0] == {"sheets": []}
    assert rules.move(level, work, {"do": "lift", "r": 0, "c": 0})[0] is None
    assert rules.move(level, work, {"do": "lay", "kind": "wide", "r": 0, "c": 0})[0] is None


def test_the_suggestions_finish_even_after_a_stray_sheet():
    for level in (levels.CHAPTERS[1]["levels"][2], levels.CHAPTERS[3]["levels"][4]):
        work = rules.start(level)
        for r in range(len(level["map"])):
            new = rules.move(level, work, {"do": "lay", "kind": "strip", "turn": 0, "r": r, "c": 0})[0]
            if new:
                work = new
                break
        for _ in range(30):
            if rules.solved(level, work):
                break
            step = rules.hint(level, work)
            if step["hint"].startswith("Take"):
                r, c = step["marks"]["cells"][0]
                work = rules.move(level, work, {"do": "lift", "r": r, "c": c})[0]
            else:
                kind, turn, r, c = next(s for s in level["solution"] if s not in work["sheets"])
                work = rules.move(level, work, {"do": "lay", "kind": kind, "turn": turn, "r": r, "c": c})[0]
        assert rules.solved(level, work), level["id"]
