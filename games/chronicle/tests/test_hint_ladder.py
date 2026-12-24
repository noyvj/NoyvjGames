"""QI-54: view["ladder"], the timeline rungs for shared/hint-ladder.js."""
import json

import game


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def test_the_ladder_names_one_place_and_goes_when_the_puzzle_is_done(g):
    assert g.SETS
    v = call(action="boot")["view"]
    ladder, puz = v["ladder"], v["puzzle"]
    assert ladder["id"] == puz["id"] + ":0" and ladder["nudge"]
    first = ladder["hint"].split("\u201c")[1].split("\u201d")[0]
    assert "place 1 of %d" % puz["size"] in ladder["hint"]
    assert first in [c["title"] for c in puz["cards"].values()]
    done = call(action="show_answer")["view"]
    assert done["ladder"] is None and done["puzzle"]["status"] == "revealed"
