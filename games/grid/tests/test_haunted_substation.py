"""R4-PG-29: ten odd reports at an old substation, each with an ordinary cause."""
from .deck_helpers import body, press


def test_every_case_is_complete(game_env):
    m = game_env.module
    assert len(m.CASES) == 10
    for index, (title, report, readings, causes, why) in enumerate(m.CASES):
        assert title and report and why and set(readings) == {"heat", "meter", "sound"} and len(causes) == 3
        assert sorted(i for i, _c in m.shown_causes(index)) == [0, 1, 2]
    assert {m.shown_causes(i)[0][0] for i in range(10)} == {0, 1, 2}


def test_read_first_then_explain(game_env):
    m = game_env.module
    press(game_env, "haunt-panel", "haunt-answer", "0")
    assert m.book_get("haunt:0") == 0
    press(game_env, "haunt-panel", "haunt-use", "sound")
    assert "100 hertz" in body(game_env, "haunt-panel")
    press(game_env, "haunt-panel", "haunt-answer", "1")
    assert "does not fit" in body(game_env, "haunt-panel")
    press(game_env, "haunt-panel", "haunt-answer", "0")
    assert m.book_get("haunt:0") == 1 and "Explained:" in body(game_env, "haunt-panel")
    press(game_env, "haunt-panel", "haunt-open", "3")
    assert "Footsteps" in body(game_env, "haunt-panel")
