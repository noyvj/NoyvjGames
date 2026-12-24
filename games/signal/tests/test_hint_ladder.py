"""QI-54: the engine's three rungs for shared/hint-ladder.js."""


def _cells(puzzle, board):
    return {"ABCDEFGHIJKLMNOP"[t % board.n] + str(t // board.n + 1) for t in puzzle.transmitters}


def _start(game, kind):
    game.reset_engine()
    game.handle_dict({"action": "boot"})
    if kind == "practice":
        assert game.handle_dict({"action": "practice", "mode": "easy"})["ok"]
    return game.handle_dict({"action": "ladder"})["ladder"]


def test_practice_gives_three_rungs_and_the_whole_answer(game):
    ladder = _start(game, "practice")
    puzzle, board = game._cur["puzzle"], game.board_for("easy")
    assert ladder["nudge"] and ladder["hint"]
    assert all(cell in ladder["answer"] for cell in _cells(puzzle, board))


def test_todays_daily_answer_names_only_one_transmitter(game):
    ladder = _start(game, "daily")
    cells = _cells(game._cur["puzzle"], game.board_for("easy"))
    assert sum(1 for cell in cells if cell in ladder["answer"]) == 1


def test_the_hint_is_true_after_a_ping_and_reading_the_ladder_changes_nothing(game):
    _start(game, "practice")
    puzzle, board = game._cur["puzzle"], game.board_for("easy")
    near = puzzle.transmitters[0]
    game.handle_dict({"action": "ping", "r": near // board.n, "c": near % board.n})
    before = game.handle_dict({"action": "view"})["view"]
    ladder = game.handle_dict({"action": "ladder"})["ladder"]
    assert ladder["id"].endswith(":1") and "0 steps" in ladder["hint"]
    assert game.handle_dict({"action": "view"})["view"] == before


def test_a_finished_puzzle_has_no_ladder(game):
    _start(game, "practice")
    game.handle_dict({"action": "give_up"})
    assert game.handle_dict({"action": "ladder"})["ladder"] is None
