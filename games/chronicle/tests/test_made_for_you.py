"""R4-CLP: the "made for you" features in the engine."""

import json

import progress
from core import S


def state_json(g):
    return json.loads(json.dumps(g.get_state()))


def reload(g, data):
    g.reset_engine()
    g.load_state(data)


# ---- CLP-27: one steady total ----------------------------------------------------------------------------------------

def test_understood_counts_finds_and_solves_and_only_goes_up(p, g):
    assert p.call("boot")["view"]["understood"]["total"] == 0
    r = p.solve()
    first = r["view"]["understood"]["total"]
    assert first == r["view"]["set"]["found"] > 0
    assert p.call("show_answer")["ok"] is False and p.call("next")["view"]["understood"]["total"] == first
    assert progress.record("logic", "x:0") and not progress.record("logic", "x:0")
    assert progress.record("dig", "d:1")
    u = p.call("boot")["view"]["understood"]
    assert u["total"] == first + 1 and u["words"] == "1 logic grid, 1 dug artefact"


def test_practice_is_saved_merged_and_hostile_values_dropped(p, g):
    assert "practice" not in g.get_state()
    progress.record("case", "a")
    saved = state_json(g)
    assert saved["practice"] == {"case": ["a"]}
    reload(g, saved)
    assert S["practice"] == {"case": {"a"}}
    g.load_state({"practice": {"case": [1, "", "x" * 200, "b"], "nope": ["z"], "logic": "no"}})
    assert S["practice"] == {"case": {"a", "b"}}
    p.call("reset")
    assert S["practice"] == {}
