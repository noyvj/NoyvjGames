"""The fourteen achievements: computed from the records, never lost, each reachable (test_game.py plays the hint ladder to all of them)."""

import achievements
import game
from helpers import cmd, fresh, h


def earned():
    return {a["id"] for a in h("open")["achievements"] if a["earned"]}


def test_nothing_is_earned_at_the_start_and_the_first_file_earns_one():
    fresh()
    assert earned() == set()
    cmd("read tmp/boarding-note.txt")
    assert earned() == {"first_login"}
    assert game.get_state()["achievements_earned"] == ["first_login"]


def test_the_nearest_goals_come_first_and_every_need_is_positive():
    view = fresh()
    assert len(view["goals"]) == 3 and all(a["need"] > 0 and not a["earned"] for a in view["goals"])
    assert len(achievements.ACHIEVEMENTS) == 14 and len(set(achievements.IDS)) == 14


def test_rewinding_five_times_and_three_hint_steps():
    fresh()
    for _ in range(5):
        cmd("read crew/roster.txt")
        assert h("rewind", n=0)["ok"]
    assert "back_up" in earned() and "first_login" in earned()           # rewinding takes nothing away
    for _ in range(3):
        h("hint")
    assert "second_opinion" in earned()
    assert not h("hint")["ok"]


def test_a_fork_counts_once_in_either_direction():
    fresh()
    for command in ("read bin/garden.sh", "read crew/benedek-tray.txt", "run garden water"):
        cmd(command)
    h("rewind", n=2)
    view = cmd("run garden rest")
    assert view["totals"]["forks"] == 1 and view["totals"]["ran"] == 1
    assert {"first_script", "first_fork"} <= earned()
