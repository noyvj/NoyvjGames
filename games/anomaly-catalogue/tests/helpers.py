"""Play the engine the way the page does, through `handle`."""

import json

import game
import rooms


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


def fresh(level="normal"):
    h("difficulty", level=level)
    h("reset")
    return h("open")


def centre(rect):
    return rect[0] + rect[2] / 2, rect[1] + rect[3] / 2


def tap(anomaly, which=0):
    x, y = centre(anomaly["rects"][which])
    return h("tap", x=x, y=y)


def file_room(room_id, count=None):
    """Go to a room, tap each anomaly and name it. Returns the last view."""
    out = h("room", id=room_id)
    assert out["ok"], out["message"]
    for anomaly in rooms.anomalies(room_id)[:count]:
        if game.game.state.is_filed(room_id, anomaly["id"]):
            continue
        out = tap(anomaly)
        assert out["room"]["pending"]["id"] == anomaly["id"], (room_id, anomaly["id"], out["message"])
        out = h("file", kind=anomaly["kind"])
        assert out["ok"], out["message"]
    return out


def file_all():
    out = None
    for room_id in rooms.ORDER:
        out = file_room(room_id)
    return out
