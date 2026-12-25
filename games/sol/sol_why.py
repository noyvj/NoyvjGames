"""R4-SO-1: "why is this slow?" for every unlocked world, naming the one thing holding it back and where the fix is."""

import math

import sol_runstate as runstate
from sol_codex import goals_list
from sol_econ import (
    PRICE_SUM_CAP, current_trade_destination, generator_cost, purchase_plan, recycler_cost, research_effect, research_node_cost,
    research_node_status, sky_city_local_cost, sky_city_mars_cost, trade_route_cost, update_ecology_display,
    update_generator_display, update_sky_city_display,
)
from sol_ft import factor, home_world, prefs, view, world_open
from sol_rules import (
    GAS_GIANT_BODIES, LOW_ECOLOGY_THRESHOLD, PLANETS, PLANET_DISPLAY_NAMES, RESEARCH_NODES,
    SPECIALIZATION_OUTPUT_DECAY_PENALTY, SPECIALIZATION_STABILITY_DECAY_CUT, TERRAFORM_ECOLOGY_THRESHOLD,
    TERRAFORM_MAX, TICK_INTERVAL_MS, TRADE_ROUTE_RESTORE_PER_SEC, _specialization, planet_state, prestige_has,
)
from sol_runmods import MUTATOR_THIN_DECAY_FACTOR, anomaly_factor, megaproject_factor, mutator_active
from sol_scarcity import scarcity_decay
from sol_sim import _incoming_trade_restore
from sol_ui import income_sources


def name_of(planet):
    return PLANET_DISPLAY_NAMES.get(planet, planet)


def open_worlds():
    return [p for p in PLANETS if world_open(p) or p in runstate.visited_bodies]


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
        mars = planet_state["Mars"]["resource_count"]
        if mars < sky_city_mars_cost(planet):
            missing = short(sky_city_mars_cost(planet) - mars)
            return answer(f"Sky Cities here are waiting on {missing} more Water Ice from Mars.",
                          "Go to Mars and mine or automate Water Ice.", "click-button", "Mars")
        if have >= sky_city_local_cost(planet):
            return answer("A Sky City is ready to build.", "Build it for a bigger output bonus.", "buy-sky-city-button")
    if planet == home_world():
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


# --- R4-SO-7: early warning when ecology is heading for the penalty zone ----------------------------------------------
WARN_WITHIN_TICKS = 600  # a minute at normal speed


def ecology_warning(planet):
    """"Ecology reaches 10% in about N ticks. ..." or "" when nothing is heading there."""
    state = planet_state[planet]
    change = ecology_change(planet)
    if change >= 0 or state["ecology_health"] <= LOW_ECOLOGY_THRESHOLD:
        return ""
    ticks = math.ceil((state["ecology_health"] - LOW_ECOLOGY_THRESHOLD) / -change * (1000 / TICK_INTERVAL_MS))
    if ticks > WARN_WITHIN_TICKS:
        return ""
    rounded = max(10, int(math.ceil(ticks / 10.0) * 10))
    return (f"Ecology reaches {int(LOW_ECOLOGY_THRESHOLD)}% in about {rounded} ticks. "
            f"Cheapest fix: {cheapest_fix(planet, -change)}.")


def cheapest_fix(planet, shortfall):
    """Enough Recyclers here, or enough trade routes from another open world, to stop the fall."""
    cfg = PLANETS[planet]
    each = cfg["recycler_restore_per_sec"] * factor("restore", planet) * anomaly_factor("recycle")
    count = max(1, math.ceil(shortfall / each - 1e-9)) if each > 0 else 1
    count = min(count, PRICE_SUM_CAP)  # a hopeless shortfall must not add up millions of prices
    cost = sum(recycler_cost(planet, i) for i in range(count))
    options = [(cost, planet_state[planet]["resource_count"] >= cost,
                f"build {count} Recycler{'s' if count > 1 else ''} here ({cost} {cfg['resource_name']})")]
    routes = max(1, math.ceil(shortfall / TRADE_ROUTE_RESTORE_PER_SEC - 1e-9))
    for sender in open_worlds():
        if sender == planet or routes > 20:
            continue
        have = planet_state[sender]["trade_routes"].get(planet, 0)
        base = PLANETS[sender]
        price = sum(
            math.ceil(base["trade_route_base_cost"] * base["trade_route_cost_growth"] ** (have + i)
                      * (1.0 - research_effect("route_discount")) * factor("route_cost", sender))
            for i in range(routes))
        options.append((price, planet_state[sender]["resource_count"] >= price,
                        f"send {routes} trade route{'s' if routes > 1 else ''} from {name_of(sender)} "
                        f"({price} {base['resource_name']})"))
    affordable = [option for option in options if option[1]]
    return min(affordable or options, key=lambda option: option[0])[2]


# --- R4-SO-8: "affordable in about N seconds" -----------------------------------------------------------------------------
def wait_text(cost, have, rate):
    if have >= cost:
        return "Affordable now"
    if rate <= 0:
        return f"{short(cost - have)} short: mine by hand"
    seconds = max(1, math.ceil((cost - have) / rate))
    if seconds >= 3600:
        return "Affordable in over an hour"
    if seconds >= 120:
        return f"Affordable in about {round(seconds / 60)} minutes"
    return f"Affordable in about {seconds} second{'s' if seconds != 1 else ''}"


def _waits(planet):
    """{element id suffix: text} for the buy buttons of one world."""
    cfg, state = PLANETS[planet], planet_state[planet]
    have, rate = state["resource_count"], rate_of(planet)
    waits = {
        "buy-generator-button": wait_text(purchase_plan(planet, "generator")[1], have, rate),
        "buy-recycler-button": wait_text(purchase_plan(planet, "recycler")[1], have, rate),
    }
    destination = current_trade_destination(planet)
    if destination:
        waits["buy-trade-route-button"] = wait_text(trade_route_cost(planet, destination), have, rate)
    if planet in GAS_GIANT_BODIES:
        count, local = purchase_plan(planet, "sky")
        mars = sum(sky_city_mars_cost(planet, i) for i in range(count))
        if planet_state["Mars"]["resource_count"] >= mars:
            waits["buy-sky-city-button"] = wait_text(local, have, rate)
        else:
            waits["buy-sky-city-button"] = wait_text(mars, planet_state["Mars"]["resource_count"], rate_of("Mars"))
    return waits


def _hints_data():
    planet = runstate.current_planet if runstate.current_planet in PLANETS else "Earth"
    research = {}
    for node in RESEARCH_NODES:
        if research_node_status(node) == "available":
            research[node["id"]] = wait_text(research_node_cost(node), planet_state[home_world()]["resource_count"],
                                             rate_of(home_world()))
    return {"world": planet, "warning": ecology_warning(planet), "waits": _waits(planet), "research": research}


view("hints", _hints_data)


# --- R4-SO-14: buy one, ten or as many as you can ---------------------------------------------------------------------
def _set_step(text):
    if text not in ("1", "10", "0"):
        return {"ok": False, "message": "Unknown amount."}
    prefs["buy_step"] = int(text)
    for planet in PLANETS:
        update_generator_display(planet)
        update_ecology_display(planet)
        if planet in GAS_GIANT_BODIES:
            update_sky_city_display(planet)
    return ""


view("buy", lambda: {"step": prefs["buy_step"]}, step=_set_step)


# --- R4-SO-12: the whole system in three sentences ----------------------------------------------------------------------
def join_names(names):
    if len(names) < 2:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def status_sentences():
    worlds = open_worlds()
    running = [p for p in worlds if planet_state[p]["generator_count"] > 0 and planet_state[p]["ecology_health"] > 0]
    done = sum(1 for p in PLANETS if planet_state[p]["terraform_progress"] >= TERRAFORM_MAX)
    if running:
        first = (f"{len(running)} of {len(worlds)} open world{'s' if len(worlds) != 1 else ''} "
                 f"{'are' if len(running) != 1 else 'is'} running ({join_names([name_of(p) for p in running])}), "
                 f"and {done} of {len(PLANETS)} are fully terraformed.")
    else:
        first = f"Nothing is running by itself yet; {done} of {len(PLANETS)} worlds are fully terraformed."
    halted = [p for p in worlds if planet_state[p]["ecology_health"] <= 0]
    low = [p for p in worlds if 0 < planet_state[p]["ecology_health"] < TERRAFORM_ECOLOGY_THRESHOLD]
    idle = [p for p in worlds if planet_state[p]["generator_count"] == 0]
    if halted:
        second = f"Production is halted on {join_names([name_of(p) for p in halted])}."
    elif low:
        second = f"Ecology is short on {join_names([name_of(p) for p in low])}."
    elif idle:
        second = f"{join_names([name_of(p) for p in idle])} {'have' if len(idle) > 1 else 'has'} no automation yet."
    else:
        second = "Nothing is short right now."
    goal = next((g for g in goals_list() if g["current"] < g["target"]), None)
    third = (f"Next: {goal['label']} ({goal['current']} of {goal['target']})." if goal
             else "Next: there is nothing left to chase; play on as you like.")
    return [first, second, third]


view("status", lambda: {"sentences": status_sentences()})
