"""QA-1 code review fixes: research in a Mars or Venus start counts on the home world, and the cheapest-fix
suggestion prices trade routes the same way the button does."""
import json

import pytest


@pytest.mark.parametrize("home", ["mars", "venus"])
def test_a_research_chain_pays_the_home_world_not_a_closed_earth(game_env, home):
    m = game_env.module
    game_env.local_storage.setItem("sol-chain-bonus", "on")  # the test harness starts with it off
    assert json.loads(m.ft_action("openings", "start", home))["ok"]
    world = m.HOME_STARTS[home]
    game_env.earth["resource_count"] = 0
    for node in [n["id"] for n in m.RESEARCH_NODES if n["tier"] == 0][:3]:
        m.planet_state[world]["resource_count"] = 100_000
        assert m.research_node_action(node)
    assert m.chain_counts.get("scholars_dash") == 1
    assert game_env.earth["resource_count"] == 0


def test_the_cheapest_fix_quotes_the_price_the_button_charges(game_env):
    m = game_env.module
    m.unlocked_bodies.add("Mars")
    m.planet_state["Mars"]["resource_count"] = 1e9
    m.planet_state["Mars"]["trade_routes"] = {"Earth": 3}
    price = m.trade_route_cost("Mars", "Earth")
    assert m.trade_route_cost("Mars", "Earth", 1) > price
    m.planet_state["Earth"]["resource_count"] = 0  # no Recycler is affordable, so the route is suggested
    assert f"({price} " in m.cheapest_fix("Earth", 0.1)


def test_the_cheapest_fix_survives_thousands_of_routes(game_env):
    m = game_env.module
    m.unlocked_bodies.add("Mars")
    m.planet_state["Mars"]["trade_routes"] = {"Earth": 9000}
    assert m.cheapest_fix("Earth", 2.0)


def test_sky_cities_show_and_charge_the_same_mars_share(game_env):
    m = game_env.module
    m.prefs["buy_step"] = 10
    moons = m.planet_state["JupiterMoons"]
    moons["resource_count"] = m.planet_state["Mars"]["resource_count"] = 1e12
    share = m.sky_city_mars_total("JupiterMoons", 10)
    m.update_sky_city_display("JupiterMoons")
    assert f"+ {share} " in game_env.elements["jupitermoons-buy-sky-city-button"].innerText
    m._buy_sky_city("JupiterMoons")
    assert moons["sky_city_count"] == 10 and m.planet_state["Mars"]["resource_count"] == 1e12 - share
