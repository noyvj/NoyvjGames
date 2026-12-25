"""R4-PT: the More to do extras (drone fleet, field missions, station log, ice cores, long winter watch)."""
import json
import sys

import pytest

from .fakes import FakeStorage


@pytest.fixture(autouse=True)
def _storage(game_env):
    sys.modules["js"].localStorage = FakeStorage()


def _state():
    import thaw_more

    return json.loads(thaw_more.more_state())


def _solve(kinds, width, height):
    """Turns found by trying every rotation of the tiles that matter (a depth-first search)."""
    import itertools

    import thaw_fieldrules as rules

    for turns in itertools.product(range(4), repeat=width * height):
        if rules.wired(kinds, list(turns), width, height):
            return list(turns)
    return None


def test_every_wiring_board_can_be_solved_and_never_starts_solved(game_env):
    import thaw_fieldrules as rules

    for seed in range(60):
        kinds, start = rules.wiring_board(seed, 3, 3)
        assert not rules.wired(kinds, start, 3, 3)
        if seed < 12:
            assert _solve(kinds, 3, 3) is not None
    for width, height in rules.BOARDS.values():
        for seed in range(40):
            kinds, start = rules.wiring_board(seed, width, height)
            assert len(kinds) == len(start) == width * height and not rules.wired(kinds, start, width, height)


def test_drones_are_built_named_and_upgraded_by_wiring(game_env):
    import thaw_more

    assert json.loads(thaw_more.drone_build())["ok"]
    assert json.loads(thaw_more.drone_rename(0, "  Puffin  "))["ok"]
    assert _state()["fleet"]["drones"] == [{"name": "Puffin", "level": 0}]
    puzzle = json.loads(thaw_more.drone_puzzle(0))
    assert not json.loads(thaw_more.drone_upgrade(0, json.dumps(puzzle["rotations"])))["ok"]
    kinds = thaw_more._puzzle_for(0, 1)[0]
    turns = _solve(kinds, 3, 3)
    assert json.loads(thaw_more.drone_tiles(0, json.dumps(turns)))["done"]
    assert json.loads(thaw_more.drone_upgrade(0, json.dumps(turns)))["ok"]
    assert _state()["fleet"]["drones"][0]["level"] == 1
    for _ in range(10):
        thaw_more.drone_build()
    assert len(_state()["fleet"]["drones"]) == 6


def test_a_broken_record_reads_as_empty_and_the_save_is_untouched(game_env):
    import thaw_more

    before = game_env.module.get_state()
    thaw_more._write_local_storage_item(thaw_more.STORE_KEY, "[not json")
    assert _state()["fleet"]["drones"] == []
    thaw_more.drone_build()
    assert game_env.module.get_state() == before


def test_every_mission_can_be_done_but_not_by_any_team(game_env):
    import itertools

    import thaw_fieldrules as rules

    everyone = list(itertools.combinations(rules.TEAM, rules.PICKS))
    loads = list(itertools.combinations(rules.KIT, rules.PICKS))
    for index in range(len(rules.MISSIONS)):
        ways = sum(1 for p in everyone for k in loads if not rules.mission_problems(index, p, k))
        assert 1 <= ways <= 8


def test_a_short_team_comes_back_and_a_good_one_is_counted_once(game_env):
    import itertools

    import thaw_fieldrules as rules
    import thaw_more

    assert not json.loads(thaw_more.mission_send(0, '["ana"]', '["probe", "planks"]'))["ok"]
    assert not json.loads(thaw_more.mission_send(99, "[]", "[]"))["ok"]
    short = json.loads(thaw_more.mission_send(0, '["dag", "cyl"]', '["medbag", "generator"]'))
    assert not short["ok"] and "needs" in short["text"]
    good = next((p, k) for p in itertools.combinations(rules.TEAM, 2) for k in itertools.combinations(rules.KIT, 2)
                if not rules.mission_problems(0, p, k))
    for _ in range(2):
        assert json.loads(thaw_more.mission_send(0, json.dumps(good[0]), json.dumps(good[1])))["ok"]
    assert _state()["missions"]["done"] == 1


def test_orlas_log_opens_with_rounds_and_comments_on_the_run(game_env):
    import thaw_fieldrules as rules

    first = _state()["orla"]
    assert [e["round"] for e in first["entries"]] == [1] and "quiet start" in first["comment"].lower()
    game_env.module.region.invest("preserve")
    assert "north pit" in _state()["orla"]["comment"]
    for _ in range(6):
        game_env.module.region.advance_round()
    later = _state()["orla"]
    assert len(later["entries"]) == 7 and later["of"] == len(rules.LOG_ENTRIES)
    melting = rules.orla_comment({"round": 9, "melting": True, "protect": 0, "output": 3, "saved": 0.0})
    assert "not too late" in melting


def test_ice_cores_open_one_per_round_and_cite_their_source(game_env):
    import thaw_fieldrules as rules
    import thaw_more

    start = _state()["ice"]
    assert start["of"] == 30 and start["open"] == 0 and "NOAA" in start["source"] and "name" not in start["cores"][0]
    for _ in range(3):
        game_env.module.region.advance_round()
    later = _state()["ice"]
    data = thaw_more._ice_data()
    assert later["open"] == 3 and later["cores"][0]["name"] == data["ice_cores"][0]["site_name"]
    assert later["cores"][0]["url"].startswith("https://www.ncei.noaa.gov/")
    assert rules.cores_open(500, 30) == 30
    after_1950 = next(c for c in data["ice_cores"] if c["dataset_newest_year_bp"] < 0)
    assert "years after 1950" in rules.core_fact(after_1950)


def test_the_long_winter_runs_a_copy_and_leaves_the_game_alone(game_env):
    import thaw_more

    game_env.module.region.invest("preserve")
    before = game_env.module.get_state()
    start = json.loads(thaw_more.winter_start())
    assert start["ok"] and "Preservation" in start["text"]
    lines = [json.loads(thaw_more.winter_step()) for _ in range(12)]
    assert lines[0]["line"].startswith("Round 2:") and not lines[-1]["done"]
    stopped = json.loads(thaw_more.winter_stop())
    assert "12 watched rounds" in stopped["text"]
    assert game_env.module.get_state() == before
    assert _state()["winter"]["watched"] == 12
    assert json.loads(thaw_more.winter_step())["done"]
