"""The solver's walk search checked against plain brute force over every walk, plus windows, habits and rooms never entered."""

import cases
import cast
import solver
from world import ALL_CAMERAS, FRAMES


def walks(case, who):
    """Every 12-frame walk allowed by the sheet, the slow obvious way (start room, doors, habit, rooms never entered)."""
    banned = set(case.banned(who))
    habit = cast.PEOPLE[who]["habit"]
    start = case.known_start(who)
    out = []

    def grow(path, stayed):
        if len(path) == FRAMES:
            out.append(path)
            return
        here = path[-1]
        if habit != "rolls":
            grow(path + [here], stayed + 1)
        if habit != "lingers" or stayed >= 2:
            for room in case.near[here]:
                if room not in banned:
                    grow(path + [room], 1)

    for room in ([start] if start else [r for r in case.rooms if r not in banned]):
        grow([room], 2)
    return out


def fits_footage(case, who, path, cams):
    for t in range(1, FRAMES + 1):
        covered = case.covered(cams, t)
        true = case.paths[who][t - 1]
        if true in covered:
            if path[t - 1] != true:
                return False
        elif path[t - 1] in covered:
            return False
    return True


def test_the_walk_search_matches_brute_force():
    checked = 0
    for case_id, who in (("c2n1", "ivo"), ("c3n1", "tug"), ("c3n2", "sunniva"), ("c1n5", "nadia"), ("c5n2", "femi")):
        case = cases.get(case_id)
        cams = tuple(case.data["key"])
        every = [p for p in walks(case, who) if fits_footage(case, who, p, cams)]
        found = solver.possible(case, who, cams)
        assert every, case_id
        for t in range(FRAMES):
            assert found[t] == {p[t] for p in every}, (case_id, who, t + 1)
        checked += 1
    assert checked == 5


def test_no_walk_gives_empty_rooms():
    case = cases.get("c2n1")
    assert solver.possible(case, "ivo", ALL_CAMERAS, pins=((2, "cage"), (3, "out"))) == [set()] * FRAMES


def test_the_window_narrows_with_a_camera_that_shows_the_thing():
    case = cases.get("c2n1")
    assert solver.window(case, 0, ())[:2] == (1, 12)
    lo, hi, lo_cam, hi_cam = solver.window(case, 0, (1,))
    assert (lo, hi) == (case.events[0]["k"] - 1, case.events[0]["k"]) and lo_cam == hi_cam == 1
