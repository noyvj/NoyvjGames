"""Milestone 6: the data files are checked, and a bad edit says what is wrong."""

import copy

import pytest

import content
import game
import waves
from helpers import ask


def test_the_shipped_files_pass_their_checks():
    assert set(content.TOWERS) == {"thorn", "sling", "frost"} and set(content.ENEMIES) == {"beetle", "hare", "moth", "boar"}
    assert all(len(t["levels"]) == 3 for t in content.TOWERS.values())
    assert len({t["letter"] for t in content.TOWERS.values()}) == 3 and len({e["letter"] for e in content.ENEMIES.values()}) == 4
    assert len({e["shape"] for e in content.ENEMIES.values()}) == 4            # told apart by shape and letter, not colour
    assert content.WAVES["start"] == {"gold": 150, "lives": 20}


def test_upgrades_always_cost_and_always_help():
    for tower in content.TOWERS.values():
        for a, b in zip(tower["levels"], tower["levels"][1:]):
            assert b["cost"] > 0 and b["damage"] > a["damage"] and b["range"] >= a["range"] and b["cooldown"] <= a["cooldown"]


@pytest.mark.parametrize("break_it", [
    lambda d: d["towers"][0].update(letter="TT"),
    lambda d: d["towers"][0]["levels"][0].update(damage=0),
    lambda d: d["towers"][2]["levels"][0].update(slow=95),
    lambda d: d["towers"][1].update(id="thorn"),
    lambda d: d.update(towers=[]),
])
def test_a_bad_tower_file_is_refused(break_it):
    data = copy.deepcopy(content.read_json("towers.json"))
    break_it(data)
    with pytest.raises(ValueError):
        content.check_towers(data)


@pytest.mark.parametrize("break_it", [
    lambda d: d["enemies"][0].update(shape="star"),
    lambda d: d["enemies"][0].update(speed=0),
    lambda d: d["enemies"][0].update(hp=True),
])
def test_a_bad_enemy_file_is_refused(break_it):
    data = copy.deepcopy(content.read_json("enemies.json"))
    break_it(data)
    with pytest.raises(ValueError):
        content.check_enemies(data)


@pytest.mark.parametrize("break_it", [
    lambda d: d["kinds"][0].update(kind="dragon"),
    lambda d: d["kinds"][0].update(first_wave=2),
    lambda d: d["start"].update(gold=0),
])
def test_a_bad_wave_file_is_refused(break_it):
    data = copy.deepcopy(content.read_json("waves.json"))
    break_it(data)
    with pytest.raises(ValueError):
        content.check_waves(data, content.ENEMIES)


def test_endless_waves_are_deterministic_and_grow():
    a = waves.endless_wave("LASTLINE-START", 12)
    assert a == waves.endless_wave("LASTLINE-START", 12) and a != waves.endless_wave("LASTLINE-K7F2Q", 12)
    assert waves.endless_hp(20) > waves.endless_hp(10) > waves.endless_hp(1) == 100
    early = waves.contents(waves.endless_wave("LASTLINE-START", 1))
    assert [k for k, _ in early] == ["beetle"]
    spawns = waves.spawns(a, 3)
    assert [s[0] for s in spawns] == sorted(s[0] for s in spawns) and {s[2] for s in spawns} == {0, 1, 2}
    assert sum(n for _, n in waves.contents(a)) == len(spawns)


def test_erasing_everything_asks_the_engine_for_a_fresh_game():
    g = game.Game()
    ask(g, action="send")
    view = ask(g, action="reset")
    assert view["run"]["wave"] == 1 and view["best_wave"] == 0 and g.to_dict() == {}
