"""R4-PN-10, word flow boards (champ_mine_flow.py)."""
import random


def test_every_layout_is_four_paths_that_never_cross(game_env):
    module = game_env.module
    for layout in module.LAYOUTS:
        cells = [c for path in layout for c in path]
        assert len(layout) == 4 and len(cells) == len(set(cells))
        for path in layout:
            assert all(b in module.neighbours(a) for a, b in zip(path, path[1:]))


def test_following_the_stored_solution_clears_every_board_and_waters(game_env):
    module, state = game_env.module, game_env.state
    module.show_tool("flow")
    for index, layout in enumerate(module.LAYOUTS):
        module.new_board(index, random.Random(index))
        for number, path in enumerate(layout):
            cells = list(path) if module.flow["ends"][path[0]] == (number, "fr") else list(path)[::-1]
            results = [module.tap(cell) for cell in cells]
            assert results[0] == "start" and results[-1] in ("linked", "cleared")
        assert results[-1] == "cleared"
        assert all(state.plots_by_id[p[0]].last_reviewed is not None for p in module.flow["pairs"])
    module.render()
    assert module.flow["solved"] == len(module.LAYOUTS)
    assert module.practice_ledger["flow"]["correct"] == 4 * len(module.LAYOUTS)
    assert module.get_state()["mine"]["flow"] == {"solved": len(module.LAYOUTS)}


def test_a_wrong_partner_is_counted_and_clears_that_path(game_env):
    module = game_env.module
    module.new_board(0, random.Random(1))
    french0 = next(c for c, v in module.flow["ends"].items() if v == (0, "fr"))
    module.tap(french0)
    other = next(c for c, v in module.flow["ends"].items() if v[0] != 0 and v[1] == "en")
    module.flow["paths"][0] = [french0, next(iter(module.neighbours(other)))]
    module.flow["pick"] = 0
    assert module.tap(other) == "wrong" and module.flow["paths"][0] == []
    assert module.practice_ledger["flow"]["total"] == 1
