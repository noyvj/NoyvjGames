"""R4-PG-15/21/23: display looks, kept on this device only."""
from pathlib import Path

from .deck_helpers import press
from .pagefiles import page_text


def classes(game_env):
    return game_env.elements["game"].classList


def test_picking_a_look_changes_only_the_page(game_env):
    m = game_env.module
    funds = game_env.state.funds
    press(game_env, "looks-panel", "look-pick", "amber")
    assert "look-amber" in classes(game_env)
    press(game_env, "looks-panel", "look-pick", "green")
    assert "look-green" in classes(game_env) and "look-amber" not in classes(game_env)
    press(game_env, "looks-panel", "look-pick", "nonsense")
    assert m.current_look() == "green" and game_env.state.funds == funds and "look" not in m.get_state()
    press(game_env, "looks-panel", "look-pick", "plain")
    assert "look-green" not in classes(game_env)


def test_every_look_has_a_stylesheet_rule():
    assert "looks.css" in page_text("index.html")
    css = (Path(__file__).resolve().parents[1] / "looks.css").read_text(encoding="utf-8")
    for look in ("amber", "green", "tron", "blueprint"):
        assert f"#game.look-{look}" in css
    for plant in ("coal", "gas", "nuclear", "solar", "wind", "hydro", "battery"):
        assert f".plant-icon--{plant} {{ background" in css
