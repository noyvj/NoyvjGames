"""The proofs: every valley can be completed and fully charted by the walker, from a fresh start and from any part-way position."""

import importlib.util
from pathlib import Path

import landmarks
import planner
import pytest
import seed as seeds
import terrain
import world

GAME_DIR = Path(__file__).resolve().parent.parent


def complete(valley, result):
    _moves, found, mapped, _lamps = result
    return found == {m["id"] for m in valley["marks"]} and mapped & terrain.mappable(valley) == terrain.mappable(valley)


def scramble(valley, seed):
    """A random legal part-way position: lanterns set and lifted anywhere the rules allow."""
    rng, lamps = seeds.Rng(seed), []
    free = list(terrain.bits(terrain.standable(valley)))
    for _ in range(rng.below(60)):
        light = terrain.lit(valley, lamps)
        spots = [c for c in free if light >> c & 1 and c not in lamps]
        if lamps and (len(lamps) == valley["lanterns"] or rng.chance(0.3)):
            lamps.remove(rng.choice(lamps))
        elif spots:
            lamps.append(rng.choice(spots))
    return lamps


def test_the_valleys_file_is_what_the_tool_builds():
    spec = importlib.util.spec_from_file_location("build_valleys", GAME_DIR / "tools" / "build_valleys.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    assert tool.build() == (GAME_DIR / "valleys.py").read_text(encoding="utf-8")


def test_the_book_has_forty_eight_landmarks_four_to_a_valley_and_no_repeats():
    assert landmarks.TOTAL == 48 and len(landmarks.BY_ID) == 48 and world.TOTAL == 12
    used = [m["id"] for v in world.IDS for m in world.CAMPAIGN[v]["marks"]]
    assert used == list(landmarks.IDS)
    assert [landmarks.count(r) for r in ("plain", "tall", "wide", "twin", "faint")] == [12, 12, 8, 8, 8]
    assert len({r[4] for r in landmarks.ROWS}) == 48


@pytest.mark.parametrize("vid", world.IDS)
def test_a_valley_is_sound(vid):
    valley = world.CAMPAIGN[vid]
    n = valley["n"]
    assert len(valley["ground"]) == n * n and valley["ground"][valley["gate"]] == "G" and valley["lanterns"] >= 4
    assert terrain.reach(valley) == terrain.standable(valley), "no open ground is cut off"
    for mark in valley["marks"]:
        assert not terrain.seen_by_rule(valley, (), mark), "nothing is found by standing at the gate"
        goals = planner.finals(valley, mark)
        assert goals is not None and 0 < len(goals) <= 2 and terrain.seen_by_rule(valley, goals, mark)


@pytest.mark.parametrize("vid", world.IDS)
def test_the_walker_completes_it_from_the_start_and_from_anywhere(vid):
    valley = world.CAMPAIGN[vid]
    assert complete(valley, planner.solve(valley))
    for k in range(25):
        lamps = scramble(valley, "%s-%d" % (vid, k))
        assert complete(valley, planner.solve(valley, lamps)), lamps


@pytest.mark.parametrize("vid", world.IDS)
def test_the_light_step_mark_can_be_met(vid):
    assert planner.sets_needed(world.CAMPAIGN[vid]) <= world.CAMPAIGN[vid]["par"]


def test_night_walks_are_fixed_by_number_and_all_completable():
    for code in range(1, 120):
        valley = world.valley("n-%d" % code)
        assert len(valley["marks"]) == world.WALK_MARKS and complete(valley, planner.solve(valley)), code
    first = dict(world.valley("n-5"))
    world._walks.clear()
    assert world.valley("n-5") == first
    for bad in ("n-0", "n-1000000", "n-05", "n-x", "v13", "", None, 3):
        assert not world.known(bad)
