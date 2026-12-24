"""QI-54: view["ladder"], the rungs for shared/hint-ladder.js."""
import json

import charts
import game


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def test_the_answer_rung_waits_for_a_first_sail_then_is_the_par_plan():
    call(action="reset")
    v = call(action="start", chart_id="open-01")
    assert v["ladder"]["id"] == "open-01" and v["ladder"]["nudge"] and "uses 1 leg " in v["ladder"]["hint"]
    assert "answer" not in v["ladder"]
    call(action="add_leg")
    call(action="sail")
    v = call(action="retry")
    assert v["ladder"]["answer"] == "Leg 1: steer 053 at 5 kn for 3 h."
    assert call(action="show_par")["phase"] == "plan"


def test_every_campaign_chart_has_a_nudge_and_a_hint():
    for chart in charts.all_charts():
        ladder = game._ladder(chart)
        assert ladder["nudge"] and ladder["hint"], chart["id"]
