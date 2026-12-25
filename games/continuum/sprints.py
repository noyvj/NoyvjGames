"""Continuum -- R4-PO-5: era sprints (no DOM).

One era played on its own from a fixed start: a small town that already knows everything from the eras before and nothing
from its own. A sprint is SEASONS seasons long, with no clock and no time limit. The medal is judged on the average
sustainability score over the sprint, and only counts if the town has not shrunk. Any medal fills that era's tile; the
grid has one tile per era. Everything is deterministic."""

import research
import save
import sim

SEASONS = 20
MEDALS = ("bronze", "silver", "gold")
MEDAL_LABEL = {"bronze": "Bronze", "silver": "Silver", "gold": "Gold"}
START_PEOPLE = 10
START_STOCKS = {"food": 14.0, "materials": 30.0, "tools": 2.0, "knowledge": 0.0}
START_LAND = 0.55  # a worn start, so that looking after the place is the job
START_POLLUTION = 0.5  # from the Industrial sprint on
START_SPRAWL = 0.5  # from the Digital sprint on
START_BUILDINGS = {"shelter": 4, "granary": 1, "hearth": 1, "toolworks": 1}


def start_campaign(era):
    """A fresh campaign for one sprint: the same town every time."""
    era = era if era in sim.ERA_ORDER else sim.FIRST_ERA
    campaign = save.Campaign(sim.CityState(), research.build_tree())
    state, tree = campaign.state, campaign.tree
    state.era = era
    campaign.furthest_era = era
    tree.current_era = era
    earlier = set(sim.ERA_ORDER[:sim.era_index(era)])
    tree.restore([node_id for node_id, node in tree.nodes.items() if node.era in earlier])
    state.population = START_PEOPLE
    state.resources.update(START_STOCKS)
    for building in state.buildings:
        state.buildings[building] = START_BUILDINGS.get(building, 0)
    for building in sim.buildings_for_era(era):
        if building not in START_BUILDINGS:
            state.buildings[building] = 1
    for role in state.allocation:
        state.allocation[role] = 0
    state.clamp_allocation()
    state.land_health = START_LAND
    if sim.era_index(era) >= sim.era_index("industrial"):
        state.pollution = START_POLLUTION
    if sim.era_index(era) >= sim.era_index("digital"):
        state.sprawl = START_SPRAWL
    campaign.log.bootstrap(state, tree, tree.effects())
    return campaign


# Average sustainability needed for bronze, silver and gold, era by era. Calibrated with watch.py's caretaker, which
# reaches gold in every one (tests/test_sprints.py proves it).
THRESHOLDS = {
    "tribal": (62, 71, 77),
    "agrarian": (82, 85, 87),
    "classical": (84, 87, 89),
    "medieval": (92, 95, 96.5),
    "industrial": (96, 97, 98),
    "digital": (97, 98, 98.4),
    "space": (91, 95, 97),
    "relay": (79, 83, 85.5),
}

KEY = "sprint_medals"  # in the real settlement's campaign.ui


def new_run(era):
    return {"era": era, "seasons": 0, "total": 0.0, "medal": None, "done": False}


def average(run):
    return run["total"] / run["seasons"] if run["seasons"] else 0.0


def medal_for(era, avg, people):
    """The medal a finished sprint earns, or None."""
    if people < START_PEOPLE:
        return None
    earned = None
    for medal, needed in zip(MEDALS, THRESHOLDS[era]):
        if avg >= needed:
            earned = medal
    return earned


def after_season(run, score, people):
    """Counts one season. True on the season the sprint finishes."""
    if run["done"]:
        return False
    run["seasons"] += 1
    run["total"] += max(0.0, min(100.0, float(score)))
    if run["seasons"] < SEASONS:
        return False
    run["done"] = True
    run["medal"] = medal_for(run["era"], average(run), people)
    return True


def clean_medals(raw):
    """The medals from an untrusted `campaign.ui` entry."""
    if not isinstance(raw, dict):
        return {}
    return {era: medal for era, medal in raw.items() if era in sim.ERA_ORDER and medal in MEDALS}


def medals(ui):
    return clean_medals(ui.get(KEY))


def keep_best(ui, era, medal):
    """Records a medal if it is the first or better. True when the tile changed."""
    held = medals(ui)
    if medal not in MEDALS or (era in held and MEDALS.index(held[era]) >= MEDALS.index(medal)):
        return False
    held[era] = medal
    ui[KEY] = held
    return True


def goal_text(era):
    bronze, silver, gold = THRESHOLDS[era]
    return (f"Average sustainability over {SEASONS} seasons: bronze {bronze:g}, silver {silver:g}, gold {gold:g}. "
            f"Keep at least {START_PEOPLE} people.")
