"""The three-goals strip and the loadmaster's notes."""

import json

import bays
import game
import goals
import notes


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def clear(bay_id):
    call(action="pick", bay=bay_id)
    for d in bays.BY_ID[bay_id].line:
        call(action="thrust", d=d)


def test_a_fresh_game_shows_the_first_three_goals_with_bars_at_zero():
    game.game.__init__()
    v = call(action="open")
    assert [g["id"] for g in v["goals"]] == ["first", "deck1", "bays-10"]
    assert all(g["have"] == 0 and g["done"] is False for g in v["goals"]) and v["goals_summary"] == {"done": 0, "total": len(goals.GOALS)}


def test_goals_advance_with_play_and_done_goals_drop_off_the_strip():
    game.game.__init__()
    clear("first-pallet")
    v = call(action="open")
    first = [g for g in goals.all_goals(game.game.cleared) if g["id"] == "first"][0]
    assert first["done"] and [g["id"] for g in v["goals"]] == ["deck1", "bays-10", "par-5"]
    assert v["goals"][0]["have"] == 1 and v["goals"][0]["need"] == 8


def test_every_goal_is_reachable_and_the_last_ones_need_all_the_bays_at_par():
    game.game.__init__()
    for b in bays.ALL_BAYS:
        clear(b.id)
    v = call(action="open")
    assert v["goals"] == [] and v["goals_summary"]["done"] == len(goals.GOALS) and all(g["done"] for g in goals.all_goals(game.game.cleared))


def test_goal_ids_are_unique_and_each_needs_a_visible_number():
    assert len(set(goals.GOAL_IDS)) == len(goals.GOAL_IDS)
    for g in goals.all_goals({}):
        assert g["need"] >= 1 and g["label"] and g["description"]


def test_a_slow_clear_counts_toward_bays_but_not_toward_par_goals():
    game.game.__init__()
    game.game.cleared["first-pallet"] = 9
    ids = {g["id"]: g for g in goals.all_goals(game.game.cleared)}
    assert ids["first"]["done"] and ids["par-5"]["have"] == 0


def test_every_bay_has_one_dry_note_and_no_note_is_left_over():
    assert set(notes.NOTES) == {b.id for b in bays.ALL_BAYS}
    assert all(8 < len(t) < 140 for t in notes.NOTES.values()) and len(set(notes.NOTES.values())) == len(notes.NOTES)


def test_the_note_arrives_with_the_clear_and_is_story_text():
    game.game.__init__()
    clear("first-pallet")
    assert call(action="open")["verdict"] is not None
    v = None
    call(action="restart")
    for d in bays.BY_ID["first-pallet"].line:
        v = call(action="thrust", d=d)
    assert v["verdict"]["line"] == notes.NOTES["first-pallet"]
    assert 'class="verdict-line story-text note"' in open(game.__file__.replace("game.py", "index.html"), encoding="utf-8").read()
