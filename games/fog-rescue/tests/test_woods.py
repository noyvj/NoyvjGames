"""The proofs: every wood is well formed, can be finished, and its stored par is the fewest lanterns that do it."""

import pytest

import cast
import solver
import wood
import woods

LETTERS = set("#.H*@") | set(wood.LETTERS)


def kinds_of(data):
    return [wood.LETTERS[ch] for row in data["map"] for ch in row if ch in wood.LETTERS]


def test_forty_woods_in_five_chapters_of_eight():
    assert woods.TOTAL == 40 and len(woods.BY_ID) == 40
    assert [len(c["woods"]) for c in woods.CHAPTERS] == [8] * 5
    assert woods.ORDER == tuple("c%dw%d" % (c, n) for c in range(1, 6) for n in range(1, 9))
    assert len({w["name"] for w in woods.ALL}) == 40
    assert len({w["map"] for w in woods.ALL}) == 40


@pytest.mark.parametrize("data", woods.ALL, ids=woods.ORDER)
def test_a_wood_is_well_formed(data):
    rows = data["map"]
    assert len({len(r) for r in rows}) == 1 and 5 <= len(rows[0]) <= 7 and 4 <= len(rows) <= 7
    text = "".join(rows)
    assert set(text) <= LETTERS and text.count("H") == 1 and text.count("@") == 1
    assert kinds_of(data).count("traveller") == len(data["names"])
    assert set(data["names"]) <= set(cast.TRAVELLERS) and len(set(data["names"])) == len(data["names"])
    wd = wood.Wood(data)
    assert len(wd.dist[wd.cabin]) == len(wd.open), "some ground is cut off"
    reached, todo = {wd.start}, [wd.start]
    while todo:
        for j in wd.links[todo.pop()]:
            if j not in reached:
                reached.add(j)
                todo.append(j)
    assert len(reached) == len(wd.lanterns) <= 10
    assert all(p != wd.cabin for p in wd.starts)


@pytest.mark.parametrize("data", woods.ALL, ids=woods.ORDER)
def test_every_wood_is_solvable_and_par_is_the_fewest_lanterns(data):
    wd = wood.Wood(data)
    route = solver.solve(wd)
    assert route is not None, "nobody can finish this wood"
    assert len(route) == data["par"] >= 3
    assert wd.home(wd.play(route))
    assert len(solver.reachable(wd)) < 20000, "too big for the page to search"


def test_the_chapters_bring_in_their_creatures():
    by_chapter = [[kinds_of(w) for w in c["woods"]] for c in woods.CHAPTERS]
    assert all(set(k) <= {"fawn", "traveller"} for k in by_chapter[0])
    assert all("owl" in k and set(k) <= {"fawn", "traveller", "owl"} for k in by_chapter[1])
    assert all(set(k) <= {"fawn", "traveller", "owl"} for k in by_chapter[2])
    assert all("fox" in k or "lamb" in k for k in by_chapter[3])
    assert all(set(k) == set(wood.KINDS) for k in by_chapter[4])


def test_the_bog_has_a_short_reach():
    assert all(w["reach"] <= 3 for w in woods.CHAPTERS[2]["woods"])
    assert all(w["glow"] <= 3 for w in woods.CHAPTERS[2]["woods"])


def test_all_twelve_travellers_are_somewhere_in_the_forest():
    assert len(cast.TRAVELLERS) == 12
    assert {name for w in woods.ALL for name in w["names"]} == set(cast.TRAVELLERS)


def test_dead_ends_exist_but_restore_always_gets_out():
    stuck = 0
    for data in woods.ALL:
        wd = wood.Wood(data)
        dead = solver.dead_states(wd)
        stuck += bool(dead)
        assert wd.first_state() not in dead
    assert stuck >= 8, "Waiting Patiently needs somewhere to happen"


def test_the_dead_end_check_agrees_with_the_search():
    wd = wood.Wood(woods.BY_ID["c2w1"])
    dead = set(solver.dead_states(wd))
    for state in solver.reachable(wd):
        assert (solver.solve(wd, state) is None) == (state in dead)
