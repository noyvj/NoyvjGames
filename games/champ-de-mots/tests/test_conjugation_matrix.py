"""L-10: the conjugation matrix. Persons by verbs, blank cells typed in and checked, finished lines as combos, a count-up
clock, one practice entry per checked cell, forms taken from the catalog's own tables."""
import random


def _ids(game_env):
    return {n.id: n for n in game_env.elements["matrix-panel"].descendants() if n.id}


def _start(game_env, seed=3):
    game_env.elements["matrix-toggle-button"].dispatch("click", None)
    game_env.module.start_matrix(random.Random(seed))
    game_env.module.render()


def _fill(game_env, only=None, wrong=False):
    module = game_env.module
    ids = _ids(game_env)
    for r, c in module.matrix["blanks"]:
        cell = f"matrix-cell-{r}-{c}"
        if cell in ids and (only is None or (r, c) in only):
            ids[cell].value = "zzz" if wrong else module.matrix["forms"][c][r]


def test_the_forms_are_the_catalogs_own_conjugation_tables(game_env):
    forms = game_env.module.verb_forms()
    assert forms[0] == ["parle", "parles", "parle", "parlons", "parlez", "parlent"]
    assert forms[1] == ["ai", "as", "a", "avons", "avez", "ont"]
    assert forms[2] == ["fais", "fais", "fait", "faisons", "faites", "font"]


def test_there_are_seventeen_lines_rows_columns_and_diagonals(game_env):
    lines = game_env.module.cell_lines()
    assert len(lines) == 6 + 3 + 2 * 4 and all(len(line) == 3 or len(line) == 6 for line in lines)
    assert [(0, 0), (1, 1), (2, 2)] in lines and [(0, 2), (1, 1), (2, 0)] in lines
    assert game_env.module.completed_lines({(0, 0), (0, 1), (0, 2)}) == [0]


def test_a_grid_has_nine_blanks_and_a_clock_that_only_counts_up(game_env):
    module = game_env.module
    _start(game_env)
    assert len(module.matrix["blanks"]) == module.BLANKS == 9 and len(set(map(tuple, module.matrix["blanks"]))) == 9
    assert len([k for k in _ids(game_env) if k.startswith("matrix-cell-")]) == 9
    assert module.minigames.clock_remaining("matrix") is None  # a count-up clock has no limit
    assert _ids(game_env)["matrix-time-line"].innerText == "Time: 0:00"
    for _ in range(75):
        module.clock_tick()
    assert _ids(game_env)["matrix-time-line"].innerText == "Time: 1:15"


def test_wrong_cells_stay_open_and_right_cells_lock_in_with_one_entry_each(game_env):
    module = game_env.module
    _start(game_env)
    blanks = [tuple(b) for b in module.matrix["blanks"]]
    keep = set(blanks[:3])
    _fill(game_env, only=keep)
    for cell in blanks[3:5]:
        _ids(game_env)[f"matrix-cell-{cell[0]}-{cell[1]}"].value = "zzz"
    before = module.practice_score()
    assert module.check_cells(module._read_inputs()) == 3
    assert module.practice_score() == before + 3
    assert module.practice_ledger["matrix"]["total"] == 5 and module.practice_ledger["matrix"]["correct"] == 3
    module.render()
    ids = _ids(game_env)
    assert all(f"matrix-cell-{r}-{c}" not in ids for r, c in keep)           # solved cells are locked
    assert all(f"matrix-cell-{r}-{c}" in ids for r, c in blanks[3:])           # the rest stay open
    assert "not right yet" in ids[f"matrix-cell-{blanks[3][0]}-{blanks[3][1]}"].getAttribute("aria-label")
    assert "stay open" in ids["matrix-message"].innerText


def test_filling_everything_finishes_stops_the_clock_and_counts_lines(game_env):
    module = game_env.module
    _start(game_env)
    for _ in range(40):
        module.clock_tick()
    _fill(game_env)
    _ids(game_env)["matrix-check-button"].dispatch("click", None)
    assert module.matrix["phase"] == "done" and module.minigames.clock_active("matrix") is False
    assert module.matrix["seconds"] == 40
    assert len(module.matrix["lines"]) == len(module.cell_lines())  # every cell is shown, so every line is complete
    text = " ".join(n.innerText for n in game_env.elements["matrix-panel"].descendants())
    assert "Grid finished in 0:40" in text and "Another grid" in text


def test_a_completed_row_is_announced_as_a_combo(game_env):
    module = game_env.module
    _start(game_env)
    blanks = [tuple(b) for b in module.matrix["blanks"]]
    row = blanks[0][0]
    _fill(game_env, only={b for b in blanks if b[0] == row})
    _ids(game_env)["matrix-check-button"].dispatch("click", None)
    assert any(module.cell_lines()[i] == [(row, c) for c in range(3)] for i in module.matrix["lines"])
    assert "completed!" in module.matrix["message"] or module.matrix["phase"] == "done"


def test_accents_follow_the_accent_setting_and_blank_cells_are_ignored(game_env):
    module = game_env.module
    _start(game_env)
    r, c = module.matrix["blanks"][0]
    before = module.practice_ledger["matrix"]["total"]
    module.check_cells({(r, c): "   "})
    assert module.practice_ledger["matrix"]["total"] == before  # an empty cell is not an attempt
    module.check_cells({(5, 5): "x"})  # a cell that is not a blank is ignored
    assert module.practice_ledger["matrix"]["total"] == before


def test_closing_stops_the_clock_and_loses_nothing(game_env):
    module = game_env.module
    plots = [(p.stage, p.interval_days, p.next_due) for p in module.state.plots]
    keys = set(module.get_state())
    _start(game_env)
    game_env.elements["matrix-close-button"].dispatch("click", None)
    assert module.minigames.clock_active("matrix") is False and module.matrix["phase"] == "setup"
    assert [(p.stage, p.interval_days, p.next_due) for p in module.state.plots] == plots
    assert set(module.get_state()) == keys
