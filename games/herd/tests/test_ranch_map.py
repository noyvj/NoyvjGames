"""GF-9 ranch expansion map: placing plots, the neighbour bonuses, the save and the page wiring."""
import types

from pagefiles import page_text


class Target:
    def __init__(self, act):
        self.act = act

    def getAttribute(self, name):
        return self.act if name == "data-act" else None


def click(m, act):
    m.on_modes_click(types.SimpleNamespace(target=Target(act)))


def test_an_empty_map_changes_nothing(game_env):
    farm = game_env.farm
    farm.herd_size, farm.poultry_size = 8, 4
    farm.certified = True
    assert farm.map_plots == {}
    assert farm.income_breakdown()["map_bonus"] == 0.0
    assert game_env.module.map_methane_cut(farm) == 0.0
    assert abs(farm.methane_this_round() - (8 * farm.coupling_ratio() + 4 * farm.poultry_coupling_ratio())) < 1e-9


def test_building_costs_funds_and_clearing_refunds_every_fund(game_env):
    m = game_env.module
    farm = game_env.farm
    funds = farm.funds
    assert m.place_plot(farm, 0, 0, "paddock") is True and farm.funds == funds - 12
    assert m.place_plot(farm, 0, 0, "pipe") is False  # occupied
    assert m.clear_plot(farm, 0, 0) is True and farm.funds == funds and farm.map_plots == {}
    assert m.clear_plot(farm, 0, 0) is False
    farm.funds = 5
    assert m.place_plot(farm, 1, 1, "paddock") is False and farm.map_plots == {}
    assert m.place_plot(farm, 9, 9, "paddock") is False and m.place_plot(farm, 0, 0, "barn") is False


def test_a_paddock_houses_six_units_and_pays_five_percent_on_them(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.herd_size = 10
    base = farm.income_breakdown()["raw"]
    m.place_plot(farm, 0, 0, "paddock")
    assert m.housed_units(farm) == (6, 0)
    assert abs(farm.income_breakdown()["raw"] - (base + 6 * 5 * 0.05)) < 1e-9
    m.place_plot(farm, 0, 1, "paddock")
    assert m.housed_units(farm) == (10, 0)


def test_a_pipe_links_only_the_paddocks_beside_it(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.herd_size = 12
    m.place_plot(farm, 0, 0, "paddock")
    m.place_plot(farm, 2, 3, "paddock")
    before = farm.methane_this_round()
    m.place_plot(farm, 0, 1, "pipe")  # beside the first paddock only
    assert m.linked_paddocks(farm) == [(0, 0)]
    assert abs(before - farm.methane_this_round() - 0.15 * 6 * farm.coupling_ratio()) < 1e-9
    m.place_plot(farm, 1, 3, "pipe")  # beside the second
    assert len(m.linked_paddocks(farm)) == 2
    assert abs(before - farm.methane_this_round() - 0.15 * 12 * farm.coupling_ratio()) < 1e-9


def test_a_diagonal_pipe_does_not_link(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.herd_size = 6
    m.place_plot(farm, 1, 1, "paddock")
    m.place_plot(farm, 0, 0, "pipe")
    assert m.linked_paddocks(farm) == []


def test_a_biofilter_cleans_the_shed_beside_it(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.certified = True
    farm.poultry_size = 8
    m.place_plot(farm, 1, 1, "shed")
    before = farm.methane_this_round()
    m.place_plot(farm, 1, 2, "filter")
    assert m.cleaned_sheds(farm) == [(1, 1)]
    assert abs(before - farm.methane_this_round() - 0.30 * 8 * farm.poultry_coupling_ratio()) < 1e-9


def test_the_map_never_makes_methane_negative(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.herd_size = 1
    m.place_plot(farm, 0, 0, "paddock")
    m.place_plot(farm, 0, 1, "pipe")
    assert farm.methane_this_round() >= 0.0


def test_the_inspector_total_matches_with_a_map(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.herd_size = 6
    m.place_plot(farm, 0, 0, "paddock")
    expected = farm.income_breakdown()["total"]
    before = farm.funds
    farm.advance_round()
    assert abs(farm.funds - before - expected) < 1e-6
    m.runstate.explain_kind = "income"
    m.render()
    assert "Ranch map housing" in game_env.elements["explain-output"].innerHTML


def test_the_map_saves_only_when_built_and_bad_plots_are_dropped(game_env):
    m = game_env.module
    assert "map_plots" not in m.get_state()
    m.place_plot(game_env.farm, 2, 3, "shed")
    state = m.get_state()
    assert state["map_plots"] == {"2,3": "shed"}
    m.load_state(state)
    assert game_env.farm.map_plots == {"2,3": "shed"}
    state["map_plots"] = {"2,3": "shed", "9,9": "shed", "0,0": "barn", "x": "pipe", "1,1,1": "pipe", "-1,0": "pipe", 5: "pipe"}
    m.load_state(state)
    assert game_env.farm.map_plots == {"2,3": "shed"}
    state["map_plots"] = "nonsense"
    m.load_state(state)
    assert game_env.farm.map_plots == {}


def test_the_buttons_pick_a_tool_and_build(game_env):
    m = game_env.module
    m.render()
    html = game_env.elements["map-box"].innerHTML
    assert html.count('data-act="plot:') == 12 and html.count('data-act="tool:') == 5
    assert html.count("aria-label=\"Row ") == 12
    click(m, "tool:pipe")
    click(m, "plot:0,0")
    assert game_env.farm.map_plots == {"0,0": "pipe"}
    click(m, "tool:clear")
    click(m, "plot:0,0")
    assert game_env.farm.map_plots == {}
    click(m, "tool:barn")
    assert m.runstate.map_tool == "clear"
    click(m, "plot:banana")
    assert game_env.farm.map_plots == {}


def test_the_sandbox_cannot_build_on_the_real_map(game_env):
    m = game_env.module
    m.sandbox_enter()
    click(m, "plot:0,0")
    assert game_env.farm.map_plots == {}
    m.sandbox_leave()
    assert game_env.farm.map_plots == {}


def test_the_map_survives_a_handover_empty_and_is_part_of_the_markup(game_env):
    m = game_env.module
    m.place_plot(game_env.farm, 0, 0, "paddock")
    game_env.farm.certified = True
    m.hand_over_farm()
    assert game_env.farm.map_plots == {}  # a new farm starts with an empty map
    assert 'id="map-box"' in page_text("index.html")
