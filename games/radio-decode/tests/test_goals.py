"""The three goals: always the first three not yet done, in any order, each a number the player can see; all of them reachable."""

import goals
import messages
import toolkit
from helpers import fresh, solve_all


def facts(filed=(), decoders=0, sharp=0):
    return {"filed": list(filed), "decoders": decoders, "sharp": sharp}


def test_three_goals_show_from_the_start_and_move_on_as_they_are_done():
    first = goals.next_goals(facts())
    assert [g["id"] for g in first] == ["first", "open2", "tools-3"] and all(not g["done"] and g["need"] > 0 for g in first)
    later = goals.next_goals(facts([m["id"] for m in messages.in_band(0)][:6], decoders=2))
    assert [g["id"] for g in later] == ["tools-3", "ten", "open3"]


def test_goal_ids_are_unique_and_every_goal_can_be_finished():
    assert len(set(goals.GOAL_IDS)) == len(goals.GOAL_IDS) >= 12
    done = goals.all_goals(facts(messages.ORDER, decoders=len(toolkit.IDS), sharp=messages.TOTAL))
    assert all(g["done"] for g in done)
    assert goals.next_goals(facts(messages.ORDER, len(toolkit.IDS), messages.TOTAL)) == []


def test_playing_everything_finishes_every_goal():
    fresh()
    v = solve_all()
    assert v["goals"] == [] and v["totals"]["decoded"] == 50 and v["totals"]["bands"] == 5 and v["totals"]["decoders"] == 9
