"""R4-GR-15: a note written this round is shown at the start of the next."""
from .deck_helpers import body, quiet_round, send


def keep(game_env, text):
    send(game_env, "note-panel", "input", text, field="note")
    send(game_env, "note-panel", action="note-keep")


def test_the_note_shows_next_round_only_and_is_escaped(game_env):
    m = game_env.module
    keep(game_env, "build <wind> first")
    assert "Your note" not in game_env.elements["deck-notices"].innerHTML
    quiet_round(game_env.state)
    m.render()
    assert "Your note from round 1: build &lt;wind&gt; first" in game_env.elements["deck-notices"].innerHTML
    quiet_round(game_env.state)
    m.render()
    assert "Your note" not in game_env.elements["deck-notices"].innerHTML
    assert "Last note (round 1)" in body(game_env, "note-panel")


def test_saves_and_cleans(game_env):
    m = game_env.module
    assert "note_self" not in m.get_state()
    keep(game_env, "x" * 500)
    saved = m.get_state()
    assert len(saved["note_self"]["text"]) == 120
    saved["note_self"] = {"text": 5}
    m.load_state(saved)
    assert m.state.note_self == {}
