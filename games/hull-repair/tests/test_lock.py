"""R4-HRPC-3: a finished line can be locked, so dragging, clearing or erasing it cannot cut it. Locks are never saved."""
import json

import boards
import game


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def _fresh_with_first_line():
    game.game.__init__()
    board = boards.BY_ID[boards.ORDER[0]]
    letter = board.lines[0]
    path = board.solution[letter]
    call(action="begin", x=path[0][0], y=path[0][1])
    call(action="move", cells=[list(p) for p in path[1:]])
    call(action="end")
    return board, letter, [tuple(p) for p in path]


def test_only_a_finished_line_can_be_locked_and_it_shows():
    board, letter, path = _fresh_with_first_line()
    other = board.lines[1]
    assert call(action="lock", line=other)["ok"] is False
    assert call(action="lock", line=None)["ok"] is False
    v = call(action="lock", line=letter)
    assert v["ok"] and "locked" in v["message"]
    assert [ln["locked"] for ln in v["board"]["lines"] if ln["c"] == letter] == [True]
    assert 'class="hr-lock ' in v["layer"]
    v = call(action="lock", line=letter)
    assert v["ok"] and "unlocked" in v["message"] and 'class="hr-lock ' not in v["layer"]


def test_a_locked_line_cannot_be_picked_up_cut_or_cleared():
    board, letter, path = _fresh_with_first_line()
    call(action="lock", line=letter)
    for cell in path:
        v = call(action="begin", x=cell[0], y=cell[1])
        assert v["ok"] is False and "locked" in v["message"]
        call(action="end")
    assert game.game.draw.paths[letter] == path
    assert call(action="clear_line", line=letter)["ok"] is False
    v = call(action="clear")
    assert v["ok"] is False and "locked" in v["message"].lower()
    assert game.game.draw.paths[letter] == path


def test_dragging_another_line_into_a_locked_one_is_refused():
    game.game.__init__()
    for bid in boards.ORDER:
        board = boards.BY_ID[bid]
        draw_board = board.solution
        hit = None
        for a in board.lines:
            for b in board.lines:
                if a == b:
                    continue
                start = tuple(draw_board[b][0])
                for cell in draw_board[a][1:-1]:
                    cell = tuple(cell)
                    if abs(cell[0] - start[0]) + abs(cell[1] - start[1]) == 1 and cell in board.playable \
                            and cell not in board.bridges and cell not in board.valves:
                        hit = (a, b, start, cell)
        if hit:
            break
    a, b, start, cell = hit
    game.game._enter(bid)
    game.game.draw.load({a: [tuple(p) for p in draw_board[a]]})
    assert call(action="lock", line=a)["ok"]
    call(action="begin", x=start[0], y=start[1])
    v = call(action="move", cells=[list(cell)])
    assert v["ok"] is False and "locked" in v["message"]
    assert len(game.game.draw.paths[a]) == len(draw_board[a])


def test_locks_stay_while_you_visit_other_rooms_are_never_saved_and_undo_releases_them():
    board, letter, path = _fresh_with_first_line()
    call(action="lock", line=letter)
    assert not {"lock", "locks", "locked"} & set(game.get_state())
    call(action="pick", board=boards.ORDER[1])
    v = call(action="pick", board=board.id)
    assert [ln["locked"] for ln in v["board"]["lines"] if ln["c"] == letter] == [True]
    saved = game.get_state()
    game.game.load(saved)
    assert game.game.draw.locked == set()
    # A newly opened room has nothing to undo, so undo is checked on a line drawn and locked just now.
    board, letter, _path = _fresh_with_first_line()
    call(action="lock", line=letter)
    assert game.game.draw.locked == {letter}
    call(action="undo")
    assert game.game.draw.locked == set()


def test_undo_of_the_line_drops_its_lock():
    board, letter, path = _fresh_with_first_line()
    call(action="lock", line=letter)
    assert call(action="undo")["ok"]
    assert game.game.draw.locked == set() and letter not in game.game.draw.paths
