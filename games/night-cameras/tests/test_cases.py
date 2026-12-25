"""The fairness proofs. Every case: the walks obey the rules on the sheet; all eight cameras leave exactly the true story; the case's listed cameras are
enough, none of them is spare and no smaller set would do; from chapter two nobody is filmed doing it and no single camera is enough."""

import itertools

import pytest

import areas
import cases
import cast
import solver
from world import ALL_CAMERAS, FRAMES

IDS = list(cases.ORDER)


def test_thirty_six_cases_in_six_chapters_and_forty_notes():
    assert cases.TOTAL == 36 and len(cases.BY_ID) == 36
    assert [len(members) for _n, _b, members in cases.CHAPTERS] == [6] * 6
    assert cases.NOTES_TOTAL == 40
    assert len(cast.PEOPLE) == 14 and len(areas.AREA_ORDER) == 6
    assert {cases.BY_ID[i]["area"] for i in IDS} == set(areas.AREA_ORDER)
    for i, chapter in enumerate(cases.CHAPTERS):
        for n, data in enumerate(chapter[2]):
            assert data["id"] == "c%dn%d" % (i + 1, n + 1)


def test_every_cast_member_appears():
    seen = set()
    for i in IDS:
        seen.update(cases.get(i).causes)
    assert seen == set(cast.PEOPLE)


@pytest.mark.parametrize("area_id", areas.AREA_ORDER)
def test_areas_are_well_formed(area_id):
    area = areas.AREAS[area_id]
    assert len(area["cameras"]) == 8
    for a, b in area["doors"]:
        assert a in area["rooms"] and b in area["rooms"] and a != b
    for _name, sees, shows in area["cameras"]:
        assert set(sees) <= set(area["rooms"]) and set(shows) <= set(area["objects"])
    for room, _name, _old, _new, need in area["objects"].values():
        assert room in area["rooms"] and need in cast.NEEDS
    for who, banned in area["bans"].items():
        assert who in cast.PEOPLE and set(banned) <= set(area["rooms"])
    spots = [(col, row) for _n, col, row in area["rooms"].values()]
    assert len(spots) == len(set(spots))
    reached, todo = set(), [next(iter(area["rooms"]))]
    near = areas.neighbours(area_id)
    while todo:
        room = todo.pop()
        if room not in reached:
            reached.add(room)
            todo.extend(near[room])
    assert reached == set(area["rooms"])


@pytest.mark.parametrize("case_id", IDS)
def test_the_true_night_obeys_the_sheet(case_id):
    case = cases.get(case_id)
    for who, path in case.paths.items():
        assert len(path) == FRAMES
        assert not set(path) & set(case.banned(who)), who
        habit = cast.PEOPLE[who]["habit"]
        for a, b in zip(path, path[1:]):
            assert a == b or b in case.near[a], (who, a, b)
            if habit == "rolls":
                assert a != b, who
        if habit == "lingers":
            runs = [len(list(group)) for _room, group in itertools.groupby(path)]
            assert all(n >= 2 for n in runs[1:-1]), (who, path)
    for i, event in enumerate(case.events):
        assert event["by"] in case.causes and solver.capable(case, i, event["by"])
        assert 1 < event["k"] <= FRAMES
        if event["by"] != "draught":
            assert case.paths[event["by"]][event["k"] - 1] == case.event_room(i)
    if len(case.events) == 2:
        assert case.events[1]["k"] > case.events[0]["k"] and case.link in ("same", "after")
        if case.link == "same":
            assert case.events[0]["by"] == case.events[1]["by"]


@pytest.mark.parametrize("case_id", IDS)
def test_exactly_one_story_and_the_listed_cameras_are_the_smallest_set(case_id):
    case = cases.get(case_id)
    key = tuple(case.data["key"])
    assert solver.stories(case, ALL_CAMERAS) == [solver.truth(case)]
    assert solver.settles(case, key)
    for camera in key:
        assert not solver.settles(case, tuple(c for c in key if c != camera)), "camera %d is spare" % camera
    for size in range(len(key)):
        for smaller in itertools.combinations(ALL_CAMERAS, size):
            assert not solver.settles(case, smaller), smaller


@pytest.mark.parametrize("case_id", IDS)
def test_there_is_really_something_to_work_out(case_id):
    case = cases.get(case_id)
    blank = solver.stories(case, ())
    assert len(blank) >= 4 and len({s[0][0] for s in blank}) >= 2
    chapter = cases.CHAPTER_OF[case_id]
    if chapter == 0:
        return
    assert len(case.data["key"]) >= 2
    for camera in ALL_CAMERAS:
        assert not solver.settles(case, (camera,))
    for i, event in enumerate(case.events):
        if event["by"] != "draught":
            assert case.camera_on(case.event_room(i), event["k"], ALL_CAMERAS) is None, "somebody is filmed doing it"


def test_chapter_features():
    for data in cases.CHAPTERS[3][2]:
        case = cases.get(data["id"])
        assert any(c["partial"] for c in case.cameras)
    for data in cases.CHAPTERS[4][2]:
        case = cases.get(data["id"])
        assert any(abs(t - e["k"]) <= 1 for n in data["key"] for t in case.camera(n)["down"] for e in case.events), data["id"]
    last = [len(d["events"]) for d in cases.CHAPTERS[5][2]]
    assert sorted(last) == [1, 1, 2, 2, 2, 2]


def test_the_second_half_of_a_chain_needs_the_first():
    """In the chained nights with one and the same cause, the joint search is stricter than either half alone."""
    for case_id in ("c6n2", "c6n4"):
        case = cases.get(case_id)
        alone = len(solver.event_options(case, 0, ())) * len(solver.event_options(case, 1, ()))
        assert len(solver.stories(case, ())) < alone
