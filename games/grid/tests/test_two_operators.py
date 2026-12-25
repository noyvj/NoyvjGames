"""R4-PG-7: a two-operator case is deterministic, solvable and needs both seats."""
import random

from .deck_helpers import body, press, send


def test_cases_are_deterministic_solvable_and_split(game_env):
    m = game_env.module
    rng = random.Random(1)
    for _ in range(25):
        code = m.new_code(rng)
        case = m.build_case(code)
        assert case == m.build_case(code)
        found = m.coop_solutions(case)
        assert found and all(programmes for _supply, programmes in found)
    assert m.clean_code(" ab-cde ") == "ABCDE" and m.clean_code("abc") == ""


def test_two_seats_check_a_plan_together(game_env):
    m = game_env.module
    send(game_env, "coop-panel", "input", "HARBR", field="coop-code")
    press(game_env, "coop-panel", "coop-join")
    supply, programmes = m.coop_solutions(m.build_case("HARBR"))[0]
    press(game_env, "coop-panel", "coop-seat", "A")
    assert "gives" in body(game_env, "coop-panel") and "Peak demand" not in body(game_env, "coop-panel")
    for index in range(6):
        if supply >> index & 1:
            press(game_env, "coop-panel", "coop-toggle", str(index))
    send(game_env, "coop-panel", "input", str(programmes), field="coop-partner")
    press(game_env, "coop-panel", "coop-check")
    assert "Peak covered" in body(game_env, "coop-panel") and m.book_count("coop:") == 1
    press(game_env, "coop-panel", "coop-seat", "B")
    assert "saves" in body(game_env, "coop-panel") and "gives " not in body(game_env, "coop-panel").replace("gives half", "")
    send(game_env, "coop-panel", "input", "999", field="coop-partner")
    press(game_env, "coop-panel", "coop-check")
    assert "choice number" in body(game_env, "coop-panel")
