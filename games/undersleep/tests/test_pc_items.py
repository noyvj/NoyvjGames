"""The Desktop-view items (TODO-NEXT UNPC): the engine side of each."""

import json

import game


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def fresh():
    call(action="reset")
    return call(action="clear_plan")


def test_the_strip_draws_each_block_once_and_splits_one_that_passes_midnight():
    fresh()
    call(action="add", kind="sleep", start=1380, length=480)
    strip = call(action="add", kind="meal", start=720)["strip"]
    assert strip.count('data-i="0"') == 1 and strip.count('data-i="1"') == 1
    group = strip.split('data-i="0"')[1].split("</g>")[0]
    assert group.count("<rect") >= 4          # two pieces, each with its pattern
    assert 'id="st-waves"' in strip and 'id="us-waves"' not in strip


def test_the_hover_card_is_only_worked_out_when_asked_and_hides_hints_on_hard():
    fresh()
    call(action="add", kind="work", start=600, length=240)
    call(action="add", kind="meal", start=855)
    assert call(action="open")["cards"] == {}
    card = call(action="open", want=["cards"])["cards"]["600"]
    assert card["fit"].startswith("Fit for this hour")
    assert any(e.startswith("Output +") for e in card["effects"])
    assert "Meal" in card["neighbours"][1] and "15 min later" in card["neighbours"][1]
    hard = call(action="open", want=["cards"], level="hard")["cards"]["600"]
    assert hard["fit"] == "" and hard["effects"] == [] and hard["neighbours"]
