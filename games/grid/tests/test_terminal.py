"""R4-PG-1: typed commands as a second way to play."""
from .deck_helpers import body, send


def run(game_env, line):
    send(game_env, "terminal-panel", "input", line, field="command")
    send(game_env, "terminal-panel", action="terminal-run")
    return body(game_env, "terminal-panel")


def test_parsing(game_env):
    m = game_env.module
    assert m.parse_command("build solar 2") == ("build", "solar", 2)
    assert m.parse_command("ADVANCE 3") == ("advance", None, 3)
    assert m.parse_command("build batteries")[1] == "battery"
    for bad in ("", "fly", "build", "build fusion", "build solar two", "advance 0"):
        assert m.parse_command(bad)[0] is None


def test_commands_build_and_advance(game_env):
    text = run(game_env, "build solar 2")
    assert game_env.state.plant_counts["solar"] == 2 and "Built Solar x2" in text
    run(game_env, "advance 3")
    assert game_env.state.round_number == 4
    assert "&lt;b&gt;" in run(game_env, "<b>")


def test_a_command_that_cannot_work_says_so(game_env):
    game_env.state.funds = 0
    assert "Could not build coal" in run(game_env, "build coal")
    assert "Could not retire wind" in run(game_env, "retire wind")
