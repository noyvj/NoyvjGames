"""Playing the engine from a test: every helper goes through handle(), the way the page does."""

import json

import belt
import game
import parcels
import shifts


def h(action, **more):
    return json.loads(game.handle(json.dumps(dict(more, action=action))))


def fresh(speed="practice"):
    h("speed", level=speed)
    return h("reset")


def right_bin():
    return parcels.answer(game.game.shift["rules"], game.game.parcel)


def wrong_bin():
    return next(b for b in parcels.BINS if b != right_bin())


def send(correct=True):
    """Send the parcel on the belt (carrying on first if the engine is waiting)."""
    if game.game.run["waiting"]:
        assert h("next")["ok"]
    return h("sort", bin=right_bin() if correct else wrong_bin(), parcel=game.game.run["index"])


def play(shift_id, misses=()):
    """Play a whole shift, missing the parcels whose indexes are listed; returns the last view."""
    view = h("start", shift=shift_id)
    for i in range(belt.PER_SHIFT):
        view = send(i not in misses)
    return view


def play_all():
    view = None
    for shift in shifts.SHIFTS:
        view = play(shift["id"])
    return view
