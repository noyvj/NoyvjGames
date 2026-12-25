"""LA-13 / R4-HRMO-3: cancel_touch puts a touch in progress back exactly (a pinch's first finger)."""
import json

import boards
import game


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def fresh():
    game.game.__init__()


def test_cancel_touch_puts_the_layout_and_the_tally_back():
    fresh()
    base = call(action="open")
    call(action="begin", x=3, y=0)
    v = call(action="move", cells=[[2, 0]])
    assert v["tally"]["laid"] == 1
    v = call(action="cancel_touch")
    assert v["ok"] is True and v["tally"] == base["tally"] and v["layer"] == base["layer"]
    assert v["can_undo"] is False and game.game.draw.paths == {} and game.game.draw.drag is None


def test_cancel_touch_mends_a_line_that_begin_cut():
    fresh()
    b = boards.ALL_BOARDS[0]
    c = b.lines[0]
    path = b.solution[c]
    call(action="begin", x=path[0][0], y=path[0][1])
    call(action="move", cells=[list(p) for p in path[1:4]])
    call(action="end")
    before = call(action="open")
    call(action="begin", x=path[1][0], y=path[1][1])      # a middle cell: begin cuts the line after it
    v = call(action="cancel_touch")
    assert game.game.draw.paths[c] == [tuple(p) for p in path[:4]]
    assert v["tally"] == before["tally"] and v["can_undo"] == before["can_undo"]
    assert game.game.draw.took_back is False


def test_cancel_touch_without_a_touch_changes_nothing_and_is_never_saved():
    fresh()
    base = call(action="open")
    v = call(action="cancel_touch")
    assert v["ok"] is True and v["tally"] == base["tally"]
    assert "touch_tally" not in json.dumps(game.get_state())
