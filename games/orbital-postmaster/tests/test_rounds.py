"""Every round is proved: the stored plan delivers it, no cheaper plan exists, and the sector's quirks matter."""

import copy

import maker
import network
import pytest
import rounds
import sim
import solver


@pytest.mark.parametrize("rnd", rounds.ROUNDS, ids=[r["id"] for r in rounds.ROUNDS])
def test_the_stored_plan_delivers_everything_on_the_fewest_fuel(rnd):
    frames, tug = sim.run(rnd, rnd["ref"])
    assert tug.all_done(rnd) and not any(f["fail"] for f in frames)
    assert tug.spent == rnd["par"]
    best = solver.solve(rnd)
    assert best and best["fuel"] == rnd["par"], "par is the true minimum"


def test_the_campaign_is_six_sectors_of_six():
    assert len(rounds.ROUNDS) == 36 and len({r["id"] for r in rounds.ROUNDS}) == 36 and len({r["title"] for r in rounds.ROUNDS}) == 36
    for sector, _title, _blurb in rounds.SECTORS:
        assert sum(r["sector"] == sector for r in rounds.ROUNDS) == 6
    assert {s for r in rounds.ROUNDS for s, _l in r["ref"]} == set(network.IDS), "every station can be met"


def test_each_round_is_well_formed():
    for rnd in rounds.ROUNDS:
        assert rnd["home"] in rnd["stations"] and len(set(rnd["stations"])) == len(rnd["stations"])
        for a, b, cost, _oneway in rnd["lanes"]:
            assert a in rnd["stations"] and b in rnd["stations"] and a != b and 1 <= cost <= 3
        assert len({frozenset((a, b)) for a, b, _c, _o in rnd["lanes"]}) == len(rnd["lanes"])
        for p in rnd["parcels"]:
            assert p["from"] != p["to"] and p["from"] in rnd["stations"] and p["to"] in rnd["stations"]


def test_doing_nothing_clever_is_not_enough():
    """In the first sector a plan made as if anything in the hold could be handed over must not finish the real round."""
    for rnd in [r for r in rounds.ROUNDS if r["sector"] == "s1" and r["id"] != "r1-1"]:
        loose = solver.solve(rnd, rack=True)
        frames, tug = sim.run(rnd, loose["stops"])
        assert frames[-1]["fail"] or not tug.all_done(rnd) or tug.spent > rnd["par"], rnd["id"]


@pytest.mark.parametrize("sector,kind", [("s2", "shutter"), ("s3", "drum"), ("s3", "crane"), ("s4", "quiet"), ("s4", "toll")])
def test_the_quirk_of_a_sector_changes_its_rounds(sector, kind):
    used = [r for r in rounds.ROUNDS if r["sector"] == sector and any(network.BY_ID[s]["kind"] == kind for s in r["stations"])]
    assert len(used) >= 3
    saved = dict(network.BY_ID)
    changed = 0
    for rnd in used:
        plain = copy.deepcopy(rnd)
        if kind == "quiet":
            for p in plain["parcels"]:
                p["tag"] = ""
        try:
            for sid, st in saved.items():
                if st["kind"] == kind:
                    network.BY_ID[sid] = dict(st, kind="plain")
            other = solver.solve(plain)
        finally:
            network.BY_ID.update(saved)
        if other is None:
            continue
        frames, tug = sim.run(rnd, other["stops"])
        changed += bool(frames[-1]["fail"]) or not tug.all_done(rnd) or tug.spent > rnd["par"]
    assert changed >= 3, (sector, kind, changed)


@pytest.mark.parametrize("number", [1, 2, 3, 17, 404, 999999])
def test_night_rounds_are_the_same_every_time_and_can_be_done(number):
    rnd = maker.night(number)
    assert maker.night(number) == rnd and rnd["id"] == "night-%d" % number
    _frames, tug = sim.run(rnd, rnd["ref"])
    assert tug.all_done(rnd) and tug.spent == rnd["par"]


def test_a_long_run_of_night_rounds_can_all_be_made():
    for number in range(1, 121):
        assert maker.night(number)["par"] > 0
