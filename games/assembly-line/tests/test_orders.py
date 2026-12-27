"""The 36 orders: every one can be made, every medal target is reached by its stored design, and no better design exists."""

import pytest

import floors
import line
import orders
import parts
import solver
from build_orders import CHAPTERS, floor_of


def test_there_are_36_orders_each_for_a_different_toy():
    assert floors.TOTAL == 36 and len(orders.CHAPTERS) == 6
    assert len({o["target"] for o in orders.ORDERS}) == 36 and len({o["name"] for o in orders.ORDERS}) == 36
    assert [len(floors.chapter_ids(n)) for n in range(1, 7)] == [6] * 6


def test_orders_py_matches_the_specs():
    specs = [s for _t, _b, rows in CHAPTERS for s in rows]
    for spec, o in zip(specs, orders.ORDERS):
        floor = floor_of(spec["rows"], spec["raws"])
        assert (floor["w"], floor["h"], floor["dock"]) == (o["w"], o["h"], o["dock"]), o["id"]
        assert sorted(floor["pillars"]) == list(o["pillars"]) and list(floor["feeders"]) == list(o["feeders"])
        assert (spec["name"], spec["target"], tuple(spec["tools"])) == (o["name"], o["target"], o["tools"])
        assert o["w"] <= 7 and o["h"] <= 6


@pytest.mark.parametrize("fid", floors.IDS)
def test_every_medal_is_reached_by_its_reference_design(fid):
    o = floors.get(fid)
    for k, metric in enumerate(floors.METRICS):
        layout = floors.decode(fid, o["refs"][k])
        assert layout, (fid, metric)
        result = floors.run(fid, layout)
        assert result["ok"] and result["delivered"] == [o["target"]], (fid, metric, result["why"])
        assert not result["unused"]
        assert line.figures(layout)[k] == o["targets"][k]
        assert metric in floors.medals_of(fid, layout)


@pytest.mark.parametrize("fid", floors.IDS)
def test_no_design_beats_a_target(fid):
    """The complete search again: the targets are the true best values."""
    o = floors.get(fid)
    for k, metric in enumerate(solver.METRICS):
        layout, _branches = solver.solve(floors.floor(fid), o["tools"], o["target"], metric)
        assert line.figures(layout)[k] == o["targets"][k], (fid, metric)


def test_the_medals_pull_different_ways():
    """Only the two opening orders let one stored design take all three."""
    easy = [fid for fid in floors.IDS
            if any(len(floors.medals_of(fid, floors.decode(fid, r))) == 3 for r in floors.get(fid)["refs"])]
    assert easy == ["o1-1", "o1-2"]


def test_the_orders_between_them_make_every_shape():
    seen = set()
    for fid in floors.IDS:
        for code in floors.get(fid)["refs"]:
            result = floors.run(fid, floors.decode(fid, code))
            seen.update(parts.shape_of(item) for path in result["paths"] for _c, item in path)
    assert seen == set(parts.SHAPE_IDS)
