"""Continuum -- QI-56: the plain caretaker that runs a watched settlement (no DOM).

Watch mode plays a throwaway COPY of the settlement (continuum_watch.py sets the real one aside, the same way
the practice sandbox does). This module only decides what that copy does each season: which research to
study, what to build and who works where. It plays by the ordinary rules through the engine's own methods
(research(), build(), assign_worker()), so it can do nothing a player could not. It is a steady, careful
caretaker, not a best-possible player, and everything it does is deterministic.
"""

import math

import doctrines
import sim
import sustainability
import transition

FOOD_HEADROOM = 1.25  # aim to grow this much more food than is eaten
STORE_HEADROOM = 2.4  # food storage per person (growth needs a full season's food left over)
MAX_BUILDS_PER_SEASON = 4


def _era_reached(state, era):
    return sim.era_index(state.era) >= sim.era_index(era)


def _eases_the_land(node):
    """True for a discovery that raises what the land can give back or lowers what a harvest takes."""
    return node.effects.get("regen_mult", 0.0) > 0 or node.effects.get("extraction_efficiency", 0.0) < 0


def land_limit(state, effects):
    """The most food and materials the land can give in one season without wearing down (at full yield)."""
    efficiency = effects["extraction_efficiency"]
    if efficiency <= 0:
        return float("inf")
    return state.sustainable_yield(effects) / efficiency


def study(state, tree):
    """Studies every affordable discovery: the land-saving ones first, then the cheapest. Returns the names."""
    studied = []
    while True:
        options = tree.available_nodes()
        if not options:
            return studied
        # Saving up for the best one beats spending on whatever is cheapest, but never across a tier.
        node = min(options, key=lambda n: (n.tier, not _eases_the_land(n), tree.cost_of(n.node_id), n.node_id))
        if not tree.can_afford(node.node_id, state.resources) or not tree.research(node.node_id, state.resources):
            return studied
        studied.append(node.name)


def pushing(state, tree, effects):
    """True when the only thing left before the next era is more people: the caretaker then borrows from the land."""
    missing = transition.missing_requirements(state, tree, effects)
    return len(missing) == 1 and missing[0].startswith("Needs a population")


def _wanted_builds(state, effects, push=False):
    """Buildings worth putting up now, most urgent first."""
    pop = state.population
    built = state.buildings
    wants = []
    if state.food_storage_capacity(effects) < pop * STORE_HEADROOM:
        wants.append("granary")
    # Shelter is the growth throttle: room is only made for about as many people as the land can feed.
    wanted_room = pop + max(3, pop // 10)
    carried = land_limit(state, effects) / sim.FOOD_PER_PERSON
    if carried < wanted_room and not push:
        wanted_room = int(carried) + (2 if state.land_health > 0.85 else 0)
    if state.housing_capacity(effects) < wanted_room:
        wants.append("shelter")
    if state.culture_capacity(effects) < pop * 1.05:
        wants.append("hearth")
    if _era_reached(state, "space") and state.habitat_capacity(effects) < pop * 1.05:
        wants.append("habitat_rings")
    if _era_reached(state, "medieval") and state.public_works_coverage(effects) < pop:
        wants.append("public_works")
    if _era_reached(state, "industrial") and state.pollution > 0.05:
        wants.append("sanitation_works")
    if _era_reached(state, "digital") and state.sprawl > 0.05:
        wants.append("transit_hubs")
    if _era_reached(state, "agrarian") and built["farmland"] < 2 + pop // 12:
        wants.append("farmland")
    if built["toolworks"] < 1 + pop // 60:
        wants.append("toolworks")
    if _era_reached(state, "classical") and built["canals"] < 1 + pop // 60:
        wants.append("canals")
    if _era_reached(state, "relay") and built["relay_stations"] < 2 + pop // 100 and state.outlying_served >= 0.99:
        wants.append("relay_stations")
    return wants


def put_up(state, effects, push=False):
    """Builds what is most needed with the materials in hand. Returns the building keys built."""
    built = []
    for _ in range(MAX_BUILDS_PER_SEASON):
        wants = _wanted_builds(state, effects, push)
        if not wants or not state.build(wants[0]):  # saving up for the most urgent one
            break
        built.append(wants[0])
    return built


def _hands(state, role, count):
    """Assigns up to `count` idle people to `role`; returns how many it placed."""
    placed = 0
    while placed < count and state.assign_worker(role):
        placed += 1
    return placed


def staff(state, effects, push=False):
    """Re-assigns the whole workforce from scratch: food first, then what the settlement is short of."""
    for role in list(state.allocation):
        while state.unassign_worker(role):
            pass
    pop = state.population
    eaten = pop * sim.FOOD_PER_PERSON
    store = state.food_storage_capacity(effects)
    held = state.resources["food"]
    # Growth needs a full season's food left in store, so fill it gently; when it is full, grow only what is eaten.
    target = eaten * FOOD_HEADROOM if held < min(store, eaten * 1.5) else max(0.0, eaten * 2.0 - held)
    if push:
        target = max(target, eaten * 2.0 - held)
    food_role = "farmers" if _era_reached(state, "agrarian") else "foragers"
    per_hand = sim.FOOD_PER_FARMER if food_role == "farmers" else sim.FOOD_PER_FORAGER
    per_hand *= state.tool_factor() * max(0.15, state.land_health) * effects["food_yield_mult"]
    if food_role == "farmers":
        canals = state.buildings["canals"]
        canal_bonus = canals * (sim.CANAL_YIELD_BONUS + effects["canal_yield_bonus"])  # once staffed
        per_hand *= 1.0 + state.buildings["farmland"] * sim.FARMLAND_YIELD_BONUS + canal_bonus
        if canals:
            _hands(state, "administrators", min(max(1, pop // 6), 2 * canals))
    limit = land_limit(state, effects)
    hands = math.ceil(target / max(0.5, per_hand))
    # One hand fewer whenever the whole crew would overwork the land and the stores can cover the gap.
    # While the land is healthy it may be borrowed from to fill the stores; once worn, only eating counts.
    cover = eaten * 2.0 if push or state.land_health > 0.7 else eaten
    while hands > 0 and hands * per_hand > limit and (hands - 1) * per_hand + held >= cover:
        hands -= 1
    # Nobody is born on land this worn (the engine wants better than 30%), so live off the stores and let it rest.
    if state.land_health <= 0.35 and limit != float("inf"):
        resting_hands = int(0.95 * limit / max(0.5, per_hand))
        if resting_hands < hands and held + resting_hands * per_hand >= eaten:
            hands = resting_hands
    _hands(state, food_role, hands)
    food_taken = state.allocation[food_role] * per_hand

    _hands(state, "keepers", max(1, pop // 6))
    if _era_reached(state, "space") and state.buildings["habitat_rings"]:
        _hands(state, "architects", min(3 * state.buildings["habitat_rings"], max(1, pop // 8)))
    if _era_reached(state, "digital") and state.sprawl > 0.02:
        _hands(state, "planners", max(1, pop // 30))
    if _era_reached(state, "relay") and state.buildings["relay_stations"]:
        _hands(state, "wayfinders", max(1, math.ceil(state.holdings_residents() / 2)))

    # Gatherers take from the land too: they only work the room the harvest has left, and stop at deep stores.
    spare = limit - food_taken
    per_gatherer = sim.MATERIALS_PER_GATHERER * state.tool_factor() * state.land_health * effects["materials_yield_mult"]
    if state.land_health < 0.45:  # worn land rests: one gatherer at most, and only when the builders are out
        if state.resources["materials"] < 60:
            _hands(state, "gatherers", 1)
    elif state.resources["materials"] < 250:
        wanted = max(1, pop // 6)
        room = wanted if spare == float("inf") else int(max(0.0, spare) / max(0.5, per_gatherer))
        if state.resources["materials"] < 80:
            room = max(room, max(1, pop // 10))
        _hands(state, "gatherers", min(wanted, room))
        if _era_reached(state, "industrial") and state.pollution < 0.15 and room > wanted:
            _hands(state, "factory_workers", max(1, pop // 30))
    # Crafting spends materials the moment it happens, so it waits until the builders have enough.
    if state.resources["tools"] < pop * 1.1 and state.resources["materials"] > 30:
        _hands(state, "guildmasters" if _era_reached(state, "medieval") else "crafters", max(1, pop // 10))
    _hands(state, "keepers", state.idle_workers())


def adopt(state, ui):
    """Takes this era's Highland doctrine (the land gives back a little more) if none has been taken."""
    ok, _reason = doctrines.choose(ui, state.era, "highland")
    return ok


def tend(state, tree, effects, ui=None):
    """One season's decisions. Returns a short, plain sentence about what was decided."""
    adopted = adopt(state, ui) if ui is not None else False
    studied = study(state, tree)
    push = pushing(state, tree, effects)
    built = put_up(state, effects, push)
    staff(state, effects, push)
    parts = []
    if adopted:
        parts.append("adopted the Highland doctrine")
    if studied:
        parts.append("studied " + ", ".join(studied[:2]) + (" and more" if len(studied) > 2 else ""))
    if built:
        parts.append("built " + ", ".join(sorted({sim.BUILDING_LABEL[b] for b in built})))
    if not parts:
        parts.append(f"{sustainability.weakest_component(state, effects)} is the weakest score; people reassigned")
    return "Caretaker " + "; ".join(parts) + "."
