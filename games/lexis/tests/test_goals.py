"""R4-PX-5: the contact goals are visible from every planet."""
import json

import game
from pulse import say_door, say_lamps


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def test_three_goals_show_from_the_start_with_their_state():
    goals = call(action="open")["goals"]
    assert [g["planet"] for g in goals] == ["pulse", "compound", "bridge"]
    assert [g["unlocked"] for g in goals] == [True, False, False] and not any(g["contact"] for g in goals)
    assert goals[0]["goal"] == game.GOALS["pulse"] and goals[2]["goal"] == game.GOALS["bridge"]


def test_a_met_goal_stays_listed_as_done():
    call(action="speak", marks=say_door("open"))
    view = call(action="speak", marks=say_lamps(5))
    assert view["goals"][0]["contact"] is True and view["goals"][1]["unlocked"] is True
    assert call(action="open", planet="compound")["goals"] == view["goals"]
