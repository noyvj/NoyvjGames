"""R4-HRMO-6: a drag backward from the end of a line trims it cell by cell, joined or not, with a tick for each cell."""
import json
import re
from pathlib import Path

import boards
import game

APP = (Path(__file__).resolve().parent.parent / "app.js").read_text(encoding="utf-8")


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def _joined():
    game.game.__init__()
    board = boards.BY_ID[boards.ORDER[0]]
    letter = board.lines[0]
    path = [list(p) for p in board.solution[letter]]
    call(action="begin", x=path[0][0], y=path[0][1])
    call(action="move", cells=path[1:])
    call(action="end")
    return letter, path


def test_dragging_back_from_the_far_port_of_a_joined_line_trims_it():
    letter, path = _joined()
    erased = game.game.tally["erased"]
    call(action="begin", x=path[-1][0], y=path[-1][1])
    v = call(action="move", cells=[path[-2], path[-3]])
    assert v["ok"] and game.game.draw.paths[letter] == [tuple(p) for p in path[:-2]]
    v = call(action="end")
    assert v["tally"]["erased"] == erased + 2 and game.game.draw.paths[letter] == [tuple(p) for p in path[:-2]]
    assert call(action="undo")["ok"] and game.game.draw.paths[letter] == [tuple(p) for p in path]


def test_an_unfinished_line_still_trims_from_its_end():
    letter, path = _joined()
    call(action="begin", x=path[-1][0], y=path[-1][1])
    call(action="move", cells=[path[-2]])
    call(action="end")
    call(action="begin", x=path[-2][0], y=path[-2][1])
    call(action="move", cells=[path[-3]])
    call(action="end")
    assert game.game.draw.paths[letter] == [tuple(p) for p in path[:-2]]


def test_the_page_ticks_once_for_every_cell_moved():
    assert "HR_Haptics.tick(steps.length)" in APP
    assert re.search(r"for \(var i = 1; i < Math\.min\(cells \|\| 1, 6\)", APP)
