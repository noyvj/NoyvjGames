"""R4-HRPC-5: undo, redo and jumping through a board's history. None of it is saved."""
import json

import boards
import game


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def _draw(letter):
    path = boards.BY_ID[boards.ORDER[0]].solution[letter]
    call(action="begin", x=path[0][0], y=path[0][1])
    call(action="move", cells=[list(p) for p in path[1:]])
    return call(action="end")


def test_the_history_lists_each_change_and_marks_now():
    game.game.__init__()
    a, b = boards.BY_ID[boards.ORDER[0]].lines[:2]
    v = call(action="open")
    assert [h["current"] for h in v["history"]] == [True] and not v["can_redo"]
    _draw(a)
    v = _draw(b)
    assert [h["step"] for h in v["history"]] == [0, 1, 2] and v["history"][2]["current"]
    assert v["history"][1]["label"].startswith("Joined ") and v["history"][2]["label"].startswith("Joined ")


def test_undo_then_redo_gives_the_same_layout_back():
    game.game.__init__()
    a = boards.BY_ID[boards.ORDER[0]].lines[0]
    _draw(a)
    layout = dict(game.game.draw.paths)
    v = call(action="undo")
    assert v["can_redo"] and game.game.draw.paths == {} and len(v["history"]) == 2 and v["history"][0]["current"]
    v = call(action="redo")
    assert v["ok"] and game.game.draw.paths == layout and not v["can_redo"]
    assert call(action="redo")["ok"] is False


def test_jump_goes_to_any_step_and_a_new_change_forgets_the_rest():
    game.game.__init__()
    a, b, c = boards.BY_ID[boards.ORDER[0]].lines[:3]
    _draw(a)
    _draw(b)
    undos = call(action="open")["tally"]["undos"]
    v = call(action="jump", step=0)
    assert v["ok"] and game.game.draw.paths == {} and v["tally"]["undos"] == undos + 1
    v = call(action="jump", step=2)
    assert v["ok"] and set(game.game.draw.paths) == {a, b} and v["tally"]["undos"] == undos + 1
    for bad in (2, 3, -1, "1", True, None):
        assert call(action="jump", step=bad)["ok"] is False
    call(action="jump", step=1)
    v = _draw(c)
    assert not v["can_redo"] and len(v["history"]) == 3


def test_a_cleared_board_is_named_and_history_is_not_saved():
    game.game.__init__()
    _draw(boards.BY_ID[boards.ORDER[0]].lines[0])
    v = call(action="clear")
    assert v["history"][-1]["label"] == "Cleared the board"
    assert not {"history", "future"} & set(game.get_state())
