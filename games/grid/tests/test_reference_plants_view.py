"""R4-PG-14: the reference plant catalogue, opened by building each kind of plant."""
from .deck_helpers import body
from .pagefiles import page_text


def test_only_grid_kinds_are_cards(game_env):
    m = game_env.module
    data = m.load_reference_plants()
    cards = m.reference_plant_cards(data)
    assert len(cards) == 17 and all(c["grid_plant_type"] in m.PLANT_TYPES for c in cards)
    assert m.reference_plant_progress(data) == (0, 17)


def test_building_opens_cards_that_stay_open_in_later_runs(game_env):
    m = game_env.module
    m.render()
    assert "???" in body(game_env, "catalogue-panel")
    game_env.build("nuclear")
    found, _total = m.reference_plant_progress(m.load_reference_plants())
    assert found >= 2 and "Sargent" in body(game_env, "catalogue-panel")
    card = next(c for c in m.reference_plant_cards(m.load_reference_plants()) if c["id"] == "ap1000")
    assert f"{card['net_capacity_mw']:g} MW" in m.reference_plant_line(card)
    assert f"${card['capital_cost_usd_per_kw']:,.0f}/kW" in body(game_env, "catalogue-panel")
    m.state = m.GridState()
    assert m.reference_plant_progress(m.load_reference_plants())[0] == found


def test_the_page_loads_the_file():
    assert "data/reference_plants.json" in page_text("index.html")
