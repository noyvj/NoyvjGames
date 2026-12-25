"""R4-SO-11 Mars and Venus starts and R4-PS-9 express opening."""
import json


def _buy_all_of_level_one(game_env, m, purse):
    order = [n["id"] for n in m.RESEARCH_NODES if n["tier"] == 0]
    for node in order:
        m.planet_state[purse]["resource_count"] = 100_000
        assert m.research_node_action(node), node


def test_mars_start_has_a_kit_pays_research_in_ice_and_reaches_earth_with_level_one(game_env):
    m = game_env.module
    assert json.loads(m.ft_action("openings", "start", "mars"))["ok"]
    assert m.current_planet == "Mars" and m.planet_state["Mars"]["generator_count"] == 1
    assert m._travel_to("Earth") is False and [p for p in m._overview_planets()] == ["Mars"]
    game_env.earth["resource_count"] = 0
    _buy_all_of_level_one(game_env, m, "Mars")
    assert {"Earth", "Moon", "Mars"} <= m.unlocked_bodies and m._travel_to("Earth") is True
    data = m.get_state()
    assert data["opening"] == "mars"
    m.load_state(data)
    assert m.home_world() == "Mars"


def test_venus_start_has_its_own_kit_pays_research_in_sulfur_and_reaches_earth_with_level_one(game_env):
    m = game_env.module
    assert json.loads(m.ft_action("openings", "start", "venus"))["ok"]
    venus = m.planet_state["Venus"]
    assert m.current_planet == "Venus" and (venus["generator_count"], venus["recycler_count"]) == (3, 2)
    assert m.ecology_change("Venus") > 0  # the kit keeps itself clean
    assert m._travel_to("Earth") is False and [p for p in m._overview_planets()] == ["Venus"]
    game_env.earth["resource_count"] = 0
    _buy_all_of_level_one(game_env, m, "Venus")
    assert {"Earth", "Moon", "Mars", "Venus"} <= m.unlocked_bodies and m._travel_to("Earth") is True
    data = m.get_state()
    assert data["opening"] == "venus"
    m.load_state(data)
    assert m.home_world() == "Venus" and m.world_open("Earth")


def test_the_goals_list_points_at_the_home_world(game_env):
    m = game_env.module
    m.ft_action("openings", "start", "venus")
    goals = {g["id"]: g for g in m.goals_list()}
    assert goals["first_miner"]["label"] == "Build your first Auto-Scrubber on Venus" and goals["first_miner"]["current"] == 1
    assert goals["research_near"]["reward"] == "Opens Earth, the Moon and Mars"
    assert "visit_earth" in goals and "terraform_venus" in goals and "terraform_earth" not in goals


def test_watch_in_an_off_earth_start_only_visits_open_worlds(game_env):
    m = game_env.module
    m.ft_action("openings", "start", "venus")
    assert m.watch_start()
    assert all("Earth" not in m.watch_step() for _ in range(40)) and m.current_planet == "Venus"
    m.watch_stop()


def test_quick_start_reaches_the_second_system_inside_five_minutes(game_env):
    """R4-PS-9: two hand clicks a second and a plain buying order, counted in ticks of 0.1 s."""
    m = game_env.module
    m.ft_action("openings", "start", "express")
    earth = game_env.earth
    level_one = [n["id"] for n in m.RESEARCH_NODES if n["tier"] == 0]
    for tick in range(1, 3001):
        m.tick()
        if tick % 5 == 0:
            m._mine("Earth")
        if earth["generator_count"] < 4:
            m._buy_generator("Earth")
        if earth["recycler_count"] * 2 < earth["generator_count"]:
            m._buy_recycler("Earth")
        if earth["generator_count"] >= 4 and earth["recycler_count"] >= 2:
            for node in level_one:
                m.research_node_action(node)
        if m.completed_tiers:
            break
    assert m.completed_tiers == 1 and {"Moon", "Mars"} <= m.unlocked_bodies


def test_quick_start_is_cheaper_at_level_one_only_and_coaches(game_env):
    m = game_env.module
    node = m.RESEARCH_NODE_BY_ID["survey"]
    normal = m.research_node_cost(node)
    assert json.loads(m.ft_action("openings", "start", "express"))["ok"]
    assert m.research_node_cost(node) == 5 and normal == 20
    assert m.research_node_cost(m.RESEARCH_NODE_BY_ID["far_survey"]) == 100
    assert "Auto-Miner" in m.coach_step()


def test_an_opening_is_refused_once_play_has_begun(game_env):
    m = game_env.module
    game_env.earth["resource_count"] = 1
    assert json.loads(m.ft_action("openings", "start", "mars"))["ok"] is False
    assert "opening" not in m.get_state()
