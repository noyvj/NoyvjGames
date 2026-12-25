"""R4-PG-14: the 23 real components that bring the catalogue to 40 cards."""
import json
import re
from pathlib import Path

from .deck_helpers import body, press
from .pagefiles import page_text

GAME_DIR = Path(__file__).resolve().parent.parent
DATA = json.loads((GAME_DIR / "data" / "components.json").read_text(encoding="utf-8"))


def test_forty_cards_in_all_with_sources(game_env):
    m = game_env.module
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", DATA["read"])
    assert len(DATA["cards"]) + len(m.reference_plant_cards(m.load_reference_plants())) == 40
    assert len({c["id"] for c in DATA["cards"]}) == 23
    for card in DATA["cards"]:
        assert card["source"] in DATA["sources"] and card["url"].startswith("https://") and len(card["specs"]) >= 3
    for source in DATA["sources"].values():
        assert source["url"].startswith("https://") and source["licence"]


def test_each_card_has_a_reachable_fixed_requirement(game_env):
    m = game_env.module
    for card in DATA["cards"]:
        assert 1 <= card["needs"] <= (12 if card["kind"] else len(m.PLANT_TYPES))


def test_more_plants_of_a_kind_open_more_cards(game_env):
    m = game_env.module
    data = m.load_components()
    assert m.component_progress(data) == (0, 23)
    m.state.funds = 100000
    game_env.build("solar")
    assert m.component_progress(data)[0] == 1
    for _ in range(8):
        game_env.build("solar")
    assert m.component_progress(data)[0] == 9  # six panels and three inverters
    m.state = m.GridState()  # found cards stay found in a new run
    assert m.component_progress(data)[0] == 9


def test_every_card_can_be_found(game_env):
    m = game_env.module
    m.state.funds = 100000
    for plant in ("coal", "gas", "nuclear", "hydro", "battery"):
        game_env.build(plant)
    for _ in range(10):
        game_env.build("wind")
    for _ in range(9):
        game_env.build("solar")
    assert m.component_progress(m.load_components()) == (23, 23)
    m.render()
    text = body(game_env, "catalogue-panel")
    assert "???" not in text and "Vestas V47" in text and "Check the live file" in text


def test_the_live_read_compares_with_the_card(game_env):
    m = game_env.module
    card = DATA["cards"][0]
    assert "same as the card" in m.live_line(card, "name: x\nrated_power: 225 #kW\n")
    assert "card says 225" in m.live_line(card, "rated_power: 300\n")
    assert "could not" in m.live_line(card, "")
    m.state.funds = 1000
    game_env.build("wind")
    m.render()
    press(game_env, "catalogue-panel", "catalogue-live", card["id"])  # no network in tests: it says so
    m.render()
    assert "not available" in body(game_env, "catalogue-panel")


def test_the_page_loads_the_file():
    assert "data/components.json" in (GAME_DIR / "boot.js").read_text(encoding="utf-8")
