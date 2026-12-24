"""Milestone 7: the campaign. Every level can be three-starred (the stored plans in plans.json are replayed, from tools/solve_campaign.py),
every fifth level brings something new, stars are kept, and a level survives a save."""

import json
from pathlib import Path

import pytest

import campaign
import game
import hedge
from helpers import ask, best_pad, fresh

PLANS = json.loads((Path(__file__).parent / "plans.json").read_text(encoding="utf-8"))


def replay_plan(g, level_id):
    ask(g, action="level", level=level_id)
    view = None
    for actions in PLANS[level_id]:
        for action, pad, kind in actions:
            reply = ask(g, action=action, pad=pad, kind=kind)
            assert reply["ok"], (level_id, reply["message"])
        view = ask(g, action="send")
    return view


@pytest.mark.parametrize("level_id", campaign.ORDER)
def test_every_level_can_be_three_starred_without_luck(level_id):
    g = fresh()
    view = replay_plan(g, level_id)
    assert view["run"]["over"] == "won" and view["campaign"]["current"]["run_stars"] == 3
    assert g.meta.stars == {level_id: 3}


def test_the_levels_have_the_shape_the_plan_asks_for():
    assert len(campaign.LEVELS) == 12 and campaign.MAX_STARS == 36
    assert [r.get("kind") for r in campaign.LEVELS][4] == "mechanic" and campaign.LEVELS[9]["kind"] == "mechanic"
    assert campaign.BY_ID["twin-gates"]["params"]["gates"] == 2 and campaign.BY_ID["high-ground"]["params"]["high"] > 0
    for row in campaign.LEVELS:
        g = fresh()
        view = ask(g, action="level", level=row["id"])
        maze = g.run.maze
        assert len(maze.gates) == row["params"].get("gates", 1) and len(maze.pads) == row["params"]["pads"], row["id"]
        assert view["wave"]["of"] == len(row["waves"]) and view["run"]["gold"] == row["gold"]
        assert all(k["count"] > 0 for k in view["wave"]["kinds"])
        for wave in range(1, len(row["waves"]) + 1):
            assert all(hedge.routes(maze, hedge.state(maze, wave)))


def test_a_level_run_survives_a_save_and_keeps_its_stars():
    g = fresh()
    ask(g, action="level", level="twin-gates")
    ask(g, action="build", pad=best_pad(ask(g, action="open"))["cell"], kind="thorn")
    ask(g, action="send")
    other = game.Game()
    other.load(json.loads(json.dumps(g.to_dict())))
    assert other.run.level == "twin-gates" and other.run.wave == 2 and ask(other, action="send") == ask(g, action="send")
    other.load({"meta": {"stars": {"first-bed": 2, "nowhere": 3, "hares-lawn": 9}}, "run": {"mode": "level", "level": "nowhere", "wave": 3}})
    assert other.meta.stars == {"first-bed": 2} and other.run.mode == "endless" and other.run.wave == 1


def test_stars_are_never_lowered_and_count_toward_the_total():
    g = fresh()
    replay_plan(g, "first-bed")
    ask(g, action="level", level="first-bed")
    while not ask(g, action="send")["run"]["over"]:
        pass
    assert g.meta.stars["first-bed"] == 3
    assert ask(g, action="open")["campaign"]["stars"] == 3


def test_stars_for_lives_left():
    assert [campaign.stars_for(n, 16) for n in (0, 1, 7, 8, 15, 16)] == [0, 1, 1, 2, 2, 3]


def test_an_unknown_level_is_refused_and_a_bad_file_is_named():
    assert not ask(fresh(), action="level", level="nope")["ok"]
    data = json.loads(json.dumps(campaign.DATA))
    data["levels"][4].pop("kind")
    with pytest.raises(ValueError, match="every fifth"):
        campaign.check_levels(data)
