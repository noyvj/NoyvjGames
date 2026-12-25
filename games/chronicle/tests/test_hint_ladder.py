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


def open_mode(g, sample, mode):
    g.load_state({"sets": {sample.id: {"learned": list(sample.events)}}, "settings": {"set": sample.id, "mode": mode}})
    return g.handle_dict({"action": "boot"})["view"]


def test_each_board_with_a_right_answer_has_its_own_rungs(g, sample):
    for mode, show in (("web", "web_show"), ("myth", "myth_show"), ("account", "account_show")):
        v = open_mode(g, sample, mode)
        lad = v["ladder"]
        assert lad["id"].startswith(mode + ":") and lad["nudge"] and lad["hint"] and lad["answer"]
        after = g.handle_dict({"action": show})["view"]
        assert after[mode]["status"] == "revealed" and after["ladder"] is None


def test_the_review_ladder_rules_out_without_changing_anything_and_decisions_have_none(g, sample):
    v = open_mode(g, sample, "review")
    q, lad = v["review"]["question"], v["ladder"]
    answer = lad["answer"][len("The sources say: "):-1]
    assert answer in [o["label"].rstrip(".") for o in q["options"]] and answer not in lad["hint"]
    assert g.handle_dict({"action": "boot"})["view"]["ladder"] == lad
    g.handle_dict({"action": "review_answer", "key": q["key"], "choice": q["options"][0]["id"]})
    assert g.handle_dict({"action": "boot"})["view"]["ladder"] is None
    assert open_mode(g, sample, "decision")["ladder"] is None
