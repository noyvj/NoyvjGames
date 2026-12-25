"""R4-CA-8: the standing forest as tonnes of CO2 stored (FAO snapshot, plus a live biomass figure)."""
import json
from pathlib import Path

from .pagefiles import page_text

DATA = json.loads((Path(__file__).resolve().parent.parent / "data" / "forest_carbon.json").read_text(encoding="utf-8"))
DENSITY = DATA["fao_fra2020"]["carbon_density_t_per_ha"]["2020"]


def test_the_numbers_follow_the_source_file(game_env):
    m = game_env.module
    assert m.standing_hectares() == len(m.plots)
    carbon, co2 = m.carbon_tonnes(10, DATA)
    assert carbon == 10 * DENSITY and abs(co2 / carbon - 3.664) < 0.001
    text = m.carbon_readout_text(DATA)
    assert "tonnes of CO2" in text and DATA["read"] in text and "dated snapshot" in text


def test_the_readout_follows_the_standing_plots(game_env):
    m = game_env.module
    m.render()
    text = game_env.elements["carbon-readout"].innerText
    assert text.startswith("Your standing forest: 36 plots") and "FAO" in text
    game_env.select(0)
    game_env.clear()
    assert game_env.elements["carbon-readout"].innerText.startswith("Your standing forest: 35 plots")


def test_a_live_figure_is_used_and_dated(game_env):
    line = game_env.module.biomass_line(10, DATA, {"value": 100, "year": 2025, "date": "2026-12-25"})
    assert "1,000 tonnes" in line and "read live on 2026-12-25" in line


def test_the_page_has_the_readout_and_reads_the_source():
    text = page_text("index.html")
    assert 'id="carbon-readout"' in text and "data/forest_carbon.json" in text and "ourworldindata.org" in text
