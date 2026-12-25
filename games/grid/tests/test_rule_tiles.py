"""R4-PG-18: rule-tile puzzles, each proved solvable."""
from .deck_helpers import body, press


def test_every_puzzle_needs_its_words_and_can_be_solved(game_env):
    m = game_env.module
    for number in range(1, m.PUZZLE_COUNT + 1):
        puzzle = m.make_puzzle(number)
        found = m.tile_solutions(puzzle)
        assert 1 <= len(found) <= 2 and len(puzzle["tiles"]) == m.tile_count(number)
        assert not m.solved(puzzle, m.build_city(puzzle, {}))


def test_playing_one_through_the_panel(game_env):
    m = game_env.module
    puzzle = m.make_puzzle(4)
    answer = m.tile_solutions(puzzle)[0]
    press(game_env, "tiles-panel", "tiles-open", "4")
    for plant, effect in answer.items():
        index = next(i for i in m._free_tiles(puzzle) if puzzle["tiles"][i] == effect)
        press(game_env, "tiles-panel", "tiles-take", str(index))
        press(game_env, "tiles-panel", "tiles-put", plant)
    press(game_env, "tiles-panel", "tiles-run")
    assert "Goal reached!" in body(game_env, "tiles-panel") and m.book_get("tiles:4") == 1
    press(game_env, "tiles-panel", "tiles-put", next(iter(answer)))
    assert "Word tiles" in body(game_env, "tiles-panel")
