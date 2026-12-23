"""GC-20 R&D lab: escalating odds, a guaranteed breakthrough after four dead ends, half the spend back on a dead end, a
permanent faster cost curve, seeded (the same seed gives the same tries), saves."""
import copy
import json
from pathlib import Path

from .pagefiles import page_text


def test_nothing_changes_before_any_research_and_nothing_is_saved(game_env):
    s = game_env.state
    assert s.rnd_levels == {"solar": 0, "wind": 0, "hydro": 0} and s.rnd_attempts == 0
    assert s.rnd_decay_bonus("solar") == 0
    assert not {"rnd_levels", "rnd_dead_ends", "rnd_attempts", "rnd_message"} & set(game_env.module.get_state())
    assert round(s.plant_cost("solar")) == 80


def test_odds_rise_with_each_dead_end_and_become_certain(game_env):
    s = game_env.state
    s.funds = 5000
    odds = []
    for _ in range(4):
        odds.append(round(s.rnd_odds("solar"), 2))
        assert s.invest_rnd("solar", roll=0.999) == "dead_end"
    assert odds == [0.25, 0.45, 0.65, 0.85]
    assert s.rnd_odds("solar") == 1.0 and s.rnd_tries_to_guarantee("solar") == 0
    assert s.invest_rnd("solar", roll=0.999) == "breakthrough"  # even the worst roll lands
    assert s.rnd_levels["solar"] == 1 and s.rnd_dead_ends["solar"] == 0
    assert s.rnd_odds("solar") == 0.25


def test_a_dead_end_gives_half_back_and_a_breakthrough_does_not(game_env):
    s = game_env.state
    s.funds = 1000
    assert s.invest_rnd("wind", roll=0.9) == "dead_end"
    assert s.funds == 1000 - 80 + 40
    assert "Dead end for Wind: 40 of the 80 came back" in s.rnd_message
    assert s.invest_rnd("wind", roll=0.0) == "breakthrough"
    assert s.funds == 960 - 80
    assert s.rnd_message.startswith("Breakthrough! Wind research")


def test_a_breakthrough_speeds_the_cost_curve_for_good_and_costs_escalate(game_env):
    s = game_env.state
    s.funds = 5000
    s.cumulative_built["solar"] = 10
    before = s.plant_cost("solar")
    s.invest_rnd("solar", roll=0.0)
    assert s.rnd_cost("solar") == 120
    assert s.plant_cost("solar") < before
    assert round(s.plant_cost("solar"), 2) == round(80 * max(0.4, (0.95 - 0.015) ** 10), 2)
    other = game_env.module.GridState()
    other.cumulative_built["wind"] = 10
    assert round(other.plant_cost("wind"), 2) == round(70 * 0.95 ** 10, 2)  # wind untouched by solar research


def test_retiring_still_refunds_less_than_building_after_research(game_env):
    s = game_env.state
    s.funds = 5000
    for _ in range(3):
        s.invest_rnd("solar", roll=0.0)
    for _ in range(12):
        s.build_plant("solar")
    cost = s.plant_cost("solar")
    funds = s.funds
    s.retire_plant("solar")
    assert s.funds - funds < cost


def test_a_type_stops_at_level_three_and_a_poor_grid_cannot_try(game_env):
    s = game_env.state
    s.funds = 100000
    for _ in range(3):
        assert s.invest_rnd("hydro", roll=0.0) == "breakthrough"
    assert s.can_invest_rnd("hydro") is False and s.invest_rnd("hydro") is None
    s.funds = 10
    assert s.invest_rnd("solar") is None and s.funds == 10 and s.rnd_attempts == 3


def test_the_same_seed_gives_the_same_tries(game_env):
    def tries(seed):
        s = game_env.module.GridState()
        s.seed = seed
        s.funds = 100000
        return [s.invest_rnd("solar") for _ in range(6)]
    assert tries("GRID-BCDFG") == tries("GRID-BCDFG")


def test_lab_state_round_trips_and_bad_values_fall_back(game_env):
    m = game_env.module
    s = game_env.state
    s.funds = 1000
    s.invest_rnd("solar", roll=0.0)
    s.invest_rnd("wind", roll=0.9)
    data = m.get_state()
    assert data["rnd_levels"] == {"solar": 1, "wind": 0, "hydro": 0}
    assert data["rnd_dead_ends"] == {"solar": 0, "wind": 1, "hydro": 0}
    s.rnd_levels = {"solar": 0, "wind": 0, "hydro": 0}
    for _ in range(2):
        m.load_state(copy.deepcopy(data))
        assert m.state.rnd_levels["solar"] == 1 and m.state.rnd_dead_ends["wind"] == 1 and m.state.rnd_attempts == 2
    bad = copy.deepcopy(data)
    bad.update({"rnd_levels": {"solar": 99, "wind": "x", "bogus": 1}, "rnd_dead_ends": [1], "rnd_attempts": -3})
    m.load_state(bad)
    assert m.state.rnd_levels == {"solar": 3, "wind": 0, "hydro": 0}
    assert m.state.rnd_dead_ends == {"solar": 0, "wind": 0, "hydro": 0} and m.state.rnd_attempts == 0


def test_the_buttons_and_text(game_env):
    el = game_env.elements
    game_env.module.render()
    assert el["rnd-summary"].innerText == "R&D lab"
    assert "Solar: level 0 of 3, a try costs 80, odds 25%" in el["rnd-text"].innerText
    assert "certain after 4 more dead end(s) in a row" in el["rnd-text"].innerText
    assert el["rnd-solar-button"].innerText == "Research Solar (80, 25%)"
    funds = game_env.state.funds
    el["rnd-solar-button"].dispatch("click", None)
    assert game_env.state.rnd_attempts == 1 and game_env.state.funds != funds
    assert game_env.state.rnd_message in el["rnd-text"].innerText
    game_env.state.funds = 0
    game_env.module.render()
    assert all(el[f"rnd-{t}-button"].disabled for t in ("solar", "wind", "hydro"))


def test_markup_and_pc_config():
    html = page_text("index.html")
    for id_ in ("rnd-panel", "rnd-summary", "rnd-text", "rnd-solar-button", "rnd-wind-button", "rnd-hydro-button"):
        assert f'id="{id_}"' in html
    config = json.loads((Path(__file__).resolve().parents[1] / "pc-config.json").read_text(encoding="utf-8"))
    assert any(c["id"] == "pc-rnd-panel" and "#rnd-panel" in c["members"] for c in config["composites"])


# --- FY-26: the R&D lab branch of the career upgrade tree --------------------------------------------

def test_the_lab_branch_is_a_chain_in_the_upgrade_tree(game_env):
    g = game_env.module
    nodes = {n["id"]: n for n in g.CAREER_TREE["nodes"]}
    assert [nodes[i]["branch"] for i in ("lab_bench", "lab_archive", "lab_methods")] == ["research"] * 3
    assert nodes["lab_archive"]["requires"] == ["lab_bench"] and nodes["lab_methods"]["requires"] == ["lab_archive"]
    assert g.CAREER_UNLOCKS["lab_bench"]["cost"] == 2 and g.CAREER_UNLOCKS["lab_methods"]["cost"] == 5


def test_lab_bench_makes_tries_cheaper_and_the_archive_refunds_more(game_env):
    s = game_env.state
    s.funds = 1000
    s.perks = {"lab_bench"}
    assert s.rnd_cost("solar") == 80 * 0.75
    s.perks = {"lab_bench", "lab_archive"}
    assert s.invest_rnd("solar", roll=0.99) == "dead_end"
    assert s.funds == 1000 - 60 + 45


def test_proven_methods_has_no_dead_ends_at_a_higher_price(game_env):
    s = game_env.state
    s.funds = 1000
    s.perks = {"lab_bench", "lab_archive", "lab_methods"}
    assert s.rnd_odds("wind") == 1.0 and s.rnd_tries_to_guarantee("wind") == 0
    assert round(s.rnd_cost("wind"), 2) == 96.0
    assert s.invest_rnd("wind", roll=0.999) == "breakthrough"
    assert s.rnd_levels["wind"] == 1 and round(s.funds, 2) == 904.0


def test_the_panel_names_the_tree_upgrades(game_env):
    g = game_env.module
    g.render()
    text = game_env.elements["rnd-text"].innerText
    assert "upgrade tree" in text and "Lab bench (not yet)" in text
    game_env.state.perks = {"lab_bench"}
    g.render()
    assert "Lab bench (owned)" in game_env.elements["rnd-text"].innerText
