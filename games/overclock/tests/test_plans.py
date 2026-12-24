"""Every medal of every sector is reachable with the starting ship and modules, on every difficulty, with no luck."""

import pytest
from helpers import PLANS, fresh, play_plan, send

from content import CONTENT

SECTORS = [s["id"] for s in CONTENT.sector_rows]
STARTERS = {m["id"] for m in CONTENT.module_rows if m["starter"]}


def test_there_is_a_plan_for_every_sector():
    assert sorted(PLANS) == sorted(SECTORS)
    for sector in SECTORS:
        for kind in ("quick", "cool"):
            assert len(PLANS[sector][kind]) == len(CONTENT.sectors[sector]["fights"])
            assert all(set(f["ring"]) <= STARTERS and len(f["ring"]) == 6 for f in PLANS[sector][kind])


@pytest.mark.parametrize("sector", SECTORS)
@pytest.mark.parametrize("level", ["easy", "normal", "hard"])
def test_the_stored_plans_earn_every_medal(sector, level):
    fresh(level)
    for kind, medal in (("quick", "quick"), ("cool", "cool")):
        view = play_plan(sector, kind, level)
        assert view["phase"] == "cleared", view["message"]
        assert view["result"]["medals"][0]["earned"]
        assert [m for m in view["result"]["medals"] if m["id"] == medal][0]["earned"], view["result"]
        view = send("chart")
    have = [s for r in view["map"]["regions"] for s in r["sectors"] if s["id"] == sector][0]["medals"]
    assert [m["earned"] for m in have] == [True, True, True]


@pytest.mark.parametrize("sector", SECTORS)
def test_doing_nothing_but_firing_does_not_win(sector):
    """The default ring with no swaps and no overclock is not enough past the first fight: the puzzle is real."""
    fresh()
    view = send("start", sector=sector)
    for _fight in range(3):
        view = send("engage")
        for _ in range(60):
            if view["phase"] != "fight":
                break
            view = send("fire")
        if view["phase"] != "refit":
            break
    assert view["phase"] == "lost"
