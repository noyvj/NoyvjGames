"""Every chart is proved: the reasoner settles every square from its instruments alone, and a plain search finds exactly one layout."""

import charts
import logic
import maker
import seed
import shapes
import species
import waters

DRIFT = ["drift-%d" % i for i in list(range(1, 61)) + [waters.MAX_DRIFT]]


def test_every_outline_is_different_however_it_is_turned():
    seen = {}
    for sp in species.SPECIES:
        key = min(shapes.orientations(sp["shape"]))
        assert key not in seen, (sp["id"], seen.get(key))
        seen[key] = sp["id"]
        assert shapes.size(sp["shape"]) <= 6
        cells = set(shapes.cells(sp["shape"]))
        reached, todo = set(), [min(cells)]
        while todo:
            x, y = todo.pop()
            if (x, y) in cells and (x, y) not in reached:
                reached.add((x, y))
                todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        assert reached == cells, sp["id"]


def test_the_catalogue_is_twenty_four_creatures_and_twelve_wrecks():
    assert (species.TOTAL, species.CREATURES, species.WRECKS) == (36, 24, 12)
    for zone in species.ZONES:
        mine = [s for s in species.SPECIES if s["zone"] == zone["id"]]
        assert len(mine) == 6 and sum(1 for s in mine if s["kind"] == "wreck") == 2
    assert all(bool(s["log"]) == (s["kind"] == "wreck") for s in species.SPECIES)


def test_there_are_thirty_six_charts_and_every_entry_is_on_one():
    assert waters.TOTAL == len(charts.CHARTS) == 36
    met = {sp["id"] for cid in waters.IDS for sp, _m in waters.chart(cid)["contacts"]}
    assert met == set(species.IDS)


def test_contacts_are_whole_and_never_touch():
    for cid in waters.IDS + tuple(DRIFT):
        chart = waters.chart(cid)
        n, used = chart["n"], 0
        for sp, mask in chart["contacts"]:
            assert mask in [m for m, _h in shapes.placements(sp["shape"], n)], (cid, sp["id"])
            assert not shapes.grow(mask, n) & used, cid
            used |= mask
        assert used == chart["solution"] and not used & chart["buoys"], cid


def test_reasoning_alone_settles_every_chart():
    for cid in waters.IDS + tuple(DRIFT):
        chart = waters.chart(cid)
        solver = logic.Solver(chart["n"], chart["shapes"], chart["readings"])
        assert solver.solve(), cid
        assert solver.echo == chart["solution"], cid
        for cell, value, _why, _ref in solver.steps:
            assert (value == "echo") == bool(chart["solution"] >> cell & 1), (cid, cell)


def test_a_plain_search_agrees_there_is_only_one_answer():
    for cid in waters.IDS:
        chart = waters.chart(cid)
        assert logic.all_answers(chart["n"], chart["shapes"], chart["readings"]) == [chart["solution"]], cid


def test_no_instrument_is_idle_and_later_zones_use_their_new_ones():
    kinds = {}
    for cid in waters.IDS:
        chart = waters.chart(cid)
        for inst in chart["instruments"]:
            kinds.setdefault(chart["zone"], set()).add(inst[0])
            rest = [r for r in chart["readings"] if r[0] != inst]
            solver = logic.Solver(chart["n"], chart["shapes"], rest)
            assert not solver.solve(), (cid, inst)
    assert kinds[1] == kinds[2] == {"s"} and "d" not in kinds[3] | kinds[4]
    assert kinds[3] & {"r", "c"} and "d" in kinds[5] and "d" in kinds[6]


def test_the_maker_is_the_same_every_time_and_drift_charts_load():
    a = maker.make(seed.Rng("x"), 7, ["tee", "p5", "w5"], ("s", "line"))
    assert a == maker.make(seed.Rng("x"), 7, ["tee", "p5", "w5"], ("s", "line"))
    assert waters._build("drift-7") == waters.chart("drift-7")


def test_chart_ids():
    for good in ("c1-1", "c6-6", "drift-1", "drift-999999"):
        assert waters.known(good), good
    for bad in ("c7-1", "drift-0", "drift-01", "drift-1000000", "drift-", "drift--1", "drift-²", None, 3, ["c1-1"]):
        assert not waters.known(bad), bad
