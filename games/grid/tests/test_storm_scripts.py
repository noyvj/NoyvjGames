"""R4-PG-27: IF-THEN rule scripts that survive a storm, each with a proved par."""
from itertools import combinations

from .deck_helpers import body, press, send


def answer(m, number):
    storm = m.make_storm(number)
    for chosen in combinations(range(len(m.RULES)), storm["par"]):
        if m.run_storm(storm, [m.RULES[i] for i in chosen])[0]:
            return chosen
    raise AssertionError(number)


def test_every_storm_needs_exactly_its_par(game_env):
    m = game_env.module
    for number in range(1, m.STORM_COUNT + 1):
        storm = m.make_storm(number)
        assert storm["par"] == m.wanted_par(number) == m.par_rules(storm)
        assert answer(m, number)


def test_writing_a_script_in_the_panel(game_env):
    m = game_env.module
    press(game_env, "script-panel", "script-open", "3")
    press(game_env, "script-panel", "script-run")
    assert "got through" in body(game_env, "script-panel")
    for rule in answer(m, 3):
        send(game_env, "script-panel", "change", str(rule), field="script-add")
    press(game_env, "script-panel", "script-run")
    assert "that is par" in body(game_env, "script-panel") and m.book_get("script:3") == 1
    press(game_env, "script-panel", "script-drop", "0")
    assert "Run the storm" in body(game_env, "script-panel")
