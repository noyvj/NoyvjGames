"""Small helpers shared by the engine tests: send a request, start over, play a week's planned boxes by hand."""

import json

import game
import weeks


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def fresh(level="normal"):
    call(action="reset")
    call(action="difficulty", level=level)


def play(wid):
    """Pack the planned boxes of one week one press at a time: book each day, then add every food."""
    view = call(action="week", id=wid)
    assert view["ok"], view["message"]
    plan = weeks.BY_ID[wid]["plan"]
    for hid, box in plan.items():
        view = call(action="schedule", family=hid, day=box["day"])
        assert view["ok"], (wid, hid, view["message"])
        for item in box["items"]:
            view = call(action="add", family=hid, item=item)
            assert view["ok"], (wid, hid, item, view["message"])
    return view
