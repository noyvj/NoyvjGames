"""Playing the engine from a test: every helper goes through handle(), the way the page does."""

import json

import game
import jobs
import solver


def h(action, **more):
    return json.loads(game.handle(json.dumps(dict(more, action=action))))


def fresh(level="normal"):
    h("difficulty", level=level)
    return h("reset")


def sort_all():
    job = game.game.job
    for i, item in enumerate(job["pile"]):
        if i not in game.game.run["sorted"]:
            assert h("sort", item=i, to="keep" if item["part"] else "scrap")["ok"]


def play(jid, slip=False, hint=False):
    """Restore one job; `slip` makes one refused move, `hint` asks for one suggestion."""
    assert h("start", job=jid)["ok"]
    job = game.game.job
    if slip:
        stray = next(i for i, item in enumerate(job["pile"]) if not item["part"])
        assert not h("sort", item=stray, to="keep")["ok"]
    if hint:
        h("hint")
    sort_all()
    view = None
    for part in solver.solution(job["needs"], job["follow"]):
        view = h("fit", part=part)
        assert view["ok"], view["message"]
    return view


def play_all(**how):
    for job in jobs.JOBS:
        play(job["id"], **how)
