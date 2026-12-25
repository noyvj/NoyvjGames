"""R4-SO-1: "why is this slow?" for every unlocked world, naming the one thing holding it back and where the fix is."""

import math

import sol_runstate as runstate
from sol_econ import current_trade_destination, generator_cost, recycler_cost, research_node_cost, research_node_status
from sol_ft import factor, view
from sol_rules import (
    GAS_GIANT_BODIES, LOW_ECOLOGY_THRESHOLD, PLANETS, PLANET_DISPLAY_NAMES, RESEARCH_NODES,
    SPECIALIZATION_OUTPUT_DECAY_PENALTY, SPECIALIZATION_STABILITY_DECAY_CUT, TERRAFORM_ECOLOGY_THRESHOLD,
    TERRAFORM_MAX, TICK_INTERVAL_MS, _specialization, planet_state, prestige_has,
)
from sol_runmods import MUTATOR_THIN_DECAY_FACTOR, anomaly_factor, megaproject_factor, mutator_active
from sol_scarcity import scarcity_decay
from sol_sim import _incoming_trade_restore
from sol_ui import income_sources


def name_of(planet):
    return PLANET_DISPLAY_NAMES.get(planet, planet)


def open_worlds():
    return [p for p in PLANETS if p == "Earth" or p in runstate.unlocked_bodies or p in runstate.visited_bodies]


def rate_of(planet):
    """Resource per second from this world's automation."""
    return sum(value for _label, value in income_sources(planet))


def ecology_change(planet):
    """Ecology points per second right now (negative: falling)."""
    cfg, state = PLANETS[planet], planet_state[planet]
    decay = state["generator_count"] * cfg["ecology_decay_per_generator_per_sec"]
    if prestige_has("eco_conscious"):
        decay *= 0.85
    if mutator_active("thin_atmosphere"):
        decay *= MUTATOR_THIN_DECAY_FACTOR
    decay *= anomaly_factor("decay") * scarcity_decay() * factor("decay", planet)
    spec = _specialization(planet)
    if spec == "output":
        decay *= 1 + SPECIALIZATION_OUTPUT_DECAY_PENALTY
    elif spec == "stability":
        decay *= 1 - SPECIALIZATION_STABILITY_DECAY_CUT
    restore = (state["recycler_count"] * cfg["recycler_restore_per_sec"] * anomaly_factor("recycle")
               * megaproject_factor("recycle") * factor("restore", planet))
    return restore - decay + _incoming_trade_restore(planet) * (1000 / TICK_INTERVAL_MS)


def short(amount):
    return max(0, math.ceil(amount - 1e-9))


def bottleneck(planet):
    """{"text", "fix", "world", "button"}: the one thing holding `planet` back. `button` is the suffix of the
    element on the page that fixes it, `world` the world to go to."""
    cfg, state = PLANETS[planet], planet_state[planet]
    resource, have = cfg["resource_name"], state["resource_count"]

    def answer(text, fix, button, world=planet):
        return {"text": text, "fix": fix, "world": world, "button": button}

    def buy(cost, button, what, text):
        if have >= cost:
            return answer(text, f"Buy {what} now ({cost} {resource}).", button)
        return answer(text, f"Mine {short(cost - have)} more {resource}, then buy {what}.", "click-button")

    if state["ecology_health"] < LOW_ECOLOGY_THRESHOLD:
        text = ("Production is halted: ecology is at zero." if state["ecology_health"] <= 0
                else "Output is cut by a quarter: ecology is under 10%.")
        return buy(recycler_cost(planet), "buy-recycler-button", "a Recycler", text)
    if state["generator_count"] == 0:
        return buy(generator_cost(planet), "buy-generator-button", f"an {cfg['generator_singular']}",
                   "Nothing here mines by itself yet.")
    if ecology_change(planet) < 0 and state["ecology_health"] < 75:
        return buy(recycler_cost(planet), "buy-recycler-button", "a Recycler", "Ecology is falling.")
    if state["terraform_progress"] < TERRAFORM_MAX and state["ecology_health"] < TERRAFORM_ECOLOGY_THRESHOLD:
        return buy(recycler_cost(planet), "buy-recycler-button", "a Recycler",
                   f"Terraforming is paused until ecology reaches {int(TERRAFORM_ECOLOGY_THRESHOLD)}%.")
    if planet in GAS_GIANT_BODIES:
        from sol_econ import sky_city_local_cost, sky_city_mars_cost
        mars = planet_state["Mars"]["resource_count"]
        if mars < sky_city_mars_cost(planet):
            missing = short(sky_city_mars_cost(planet) - mars)
            return answer(f"Sky Cities here are waiting on {missing} more Water Ice from Mars.",
                          "Go to Mars and mine or automate Water Ice.", "click-button", "Mars")
        if have >= sky_city_local_cost(planet):
            return answer("A Sky City is ready to build.", "Build it for a bigger output bonus.", "buy-sky-city-button")
    if planet == "Earth":
        waiting = [n for n in RESEARCH_NODES if research_node_status(n) == "available"]
        if waiting:
            cost = min(research_node_cost(n) for n in waiting)
            if have >= cost:
                return answer("Research is ready to buy.", "Buy a research node: it opens new worlds.",
                              "research-node-list")
    cost = generator_cost(planet)
    if have < cost:
        wait = short((cost - have) / rate_of(planet)) if rate_of(planet) else 0
        return buy(cost, "buy-generator-button", f"another {cfg['generator_singular']}",
                   f"The next {cfg['generator_singular']} is about {wait} seconds of mining away.")
    return buy(cost, "buy-generator-button", f"another {cfg['generator_singular']}", "Nothing is holding this world back.")


def _why_data():
    worlds = []
    for planet in open_worlds():
        entry = bottleneck(planet)
        prefix = "" if entry["world"] == "Earth" else entry["world"].lower() + "-"
        selector = "#research-node-list button" if entry["button"] == "research-node-list" else "#" + prefix + entry["button"]
        worlds.append({"key": planet, "name": name_of(planet), "text": entry["text"], "fix": entry["fix"],
                       "go": entry["world"], "selector": selector})
    return {"worlds": worlds, "current": runstate.current_planet}


view("why", _why_data)
