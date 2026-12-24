"""Every room is proved by the breadth-first solver (tools/solver.py): the listed glitches are exactly the reachable ones, each has a stored route of
shortest length, each is caused by the quirk it names, and every room can be left without breaking anything."""

import re
from pathlib import Path

import pytest

import quirks
import rooms
import rules
import solver

GAME_DIR = Path(__file__).resolve().parent.parent
IDS = [r.id for r in rooms.ALL]


def test_there_are_36_rooms_56_glitches_and_3_decoys():
    assert rooms.TOTAL == 36 and len(rooms.CHAPTERS) * rooms.PER_CHAPTER == 36
    assert rooms.TOTAL_GLITCHES == 56 and len(rooms.DECOYS) == 3
    assert len(rooms.BY_ID) == 36
    assert len({r.data["name"] for r in rooms.ALL}) == 36
    for r in rooms.ALL:
        assert 4 <= r.width <= 8 and 4 <= r.height <= 8, r.id
        assert r.tiles.count("@") == 1 and r.tiles.count("E") == 1, r.id


@pytest.mark.parametrize("rid", IDS)
def test_the_listed_glitches_are_exactly_the_reachable_ones_at_shortest_length(rid):
    room = rooms.BY_ID[rid]
    listed = {g["id"]: g for g in room.data["glitches"]}
    found = solver.explore(room)["glitches"]
    assert set(found) == set(listed)
    for event, entry in listed.items():
        assert len(entry["route"]) == len(found[event]), event
        _state, events = rules.replay(room, entry["route"])
        assert event in [e for e, _n in events], event
        assert entry["note"] and event in rules.EVENTS
        assert entry["flag"] in room.flags
        assert event not in solver.explore(room, without=entry["flag"])["glitches"], "%s is not caused by %s" % (event, entry["flag"])


@pytest.mark.parametrize("rid", IDS)
def test_normal_play_reaches_every_glitch_although_the_exit_ends_the_attempt(rid):
    room = rooms.BY_ID[rid]
    found = solver.explore(room, exit_ends=True)["glitches"]
    assert {e: len(m) for e, m in found.items()} == {g["id"]: len(g["route"]) for g in room.data["glitches"]}


@pytest.mark.parametrize("rid", IDS)
def test_every_room_can_be_left_without_a_glitch(rid):
    room = rooms.BY_ID[rid]
    route = room.data["exit_route"]
    state, events = rules.replay(room, route)
    assert not events and state.you == room.exit
    assert route == solver.clean_exit(room)


def test_all_six_quirk_families_appear_and_the_finale_holds_all_six():
    seen = {rooms.family(g) for r in rooms.ALL for g in r.data["glitches"]}
    assert seen == set(quirks.FAMILY_IDS)
    finale = rooms.BY_ID[rooms.FINALE]
    assert {rooms.family(g) for g in finale.data["glitches"]} == set(quirks.FAMILY_IDS)
    used = {f for r in rooms.ALL for f in r.flags}
    assert used == set(quirks.FLAGS)


def test_no_clock_and_no_randomness_in_the_engine():
    for path in GAME_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(?:import|from)\s+(?:time|random|datetime|secrets)\b", text, re.M), path.name


def test_no_room_file_touches_the_page_storage_or_network():
    for path in GAME_DIR.glob("rooms*.py"):
        text = path.read_text(encoding="utf-8")
        for word in ("import js", "from js", "localStorage", "fetch(", "http", "open(", "eval(", "exec("):
            assert word not in text, "%s: %s" % (path.name, word)


def test_the_room_files_match_their_generator():
    import make_rooms
    plan = {entry[0]: entry for entry in make_rooms.PLAN}
    assert list(plan) == IDS
    for r in rooms.ALL:
        data = make_rooms.room_data(*plan[r.id])
        for key, value in data.items():
            assert r.data[key] == value, (r.id, key)
