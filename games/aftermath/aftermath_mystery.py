"""GE-17: two mystery nodes, as fixed tables and pure helpers (no state, no browser calls).

A mystery node is an OVERLAY on the skill tree, not a new entry in SKILLS: it is kept in its own saved list, so the skill
count, the 'all skills' achievement, the Second Founding, skill ranks and the skill map are exactly what they were. It shows
as '?' with no description until the skills it needs are owned, then reveals what it does and its exact odds. Nothing in it is
luck: which events it touches is a fixed function of the run number and the event's place, shown before the run starts."""

MYSTERY_ODDS_IN = 10  # each perk touches one event in ten, decided by hash (never a roll), run 1 never (the fixed baseline)

MYSTERY_NODES = {
    "lucky_break": {
        "label": "Lucky Break", "cost": 4, "prereqs": ["early_warning", "community_reserves"],
        "blurb": "On a fixed one event in ten, the damage is halved.",
        "seed": (67, 13, 3), "damage_factor": 0.5,
        "real_practice": "Mirrors the quiet seasons a well-warned, well-stocked settlement sometimes gets when a front stalls or a river crests below the forecast.",
    },
    "windfall": {
        "label": "Windfall Harvest", "cost": 4, "prereqs": ["adaptive_growth", "reinforced_infrastructure"],
        "blurb": "On a fixed one event in ten, growth pays double.",
        "seed": (71, 17, 9), "damage_factor": 1.0,
        "real_practice": "Mirrors a diversified, well-built local economy that sometimes catches a good season while its defences are already holding.",
    },
}
MYSTERY_ORDER = tuple(MYSTERY_NODES)
HIDDEN_LABEL = "? Mystery node"


def clean_mystery_owned(value):
    """The distinct valid node ids in catalogue order (anything else is dropped)."""
    chosen = set(value) if isinstance(value, (list, tuple, set)) else set()
    return [key for key in MYSTERY_ORDER if key in chosen]


def mystery_hit(node_id, run_number, event_index):
    """True when event `event_index` of run `run_number` is one the node touches (never in run 1)."""
    if run_number <= 1:
        return False
    a, b, c = MYSTERY_NODES[node_id]["seed"]
    return (int(run_number) * a + int(event_index) * b + c) % MYSTERY_ODDS_IN == 0


def mystery_events_in_run(node_id, run_number, event_count):
    """The 1-based event numbers of a run the node touches."""
    return [i + 1 for i in range(event_count) if mystery_hit(node_id, run_number, i)]


def prereqs_met(node_id, unlocked):
    return all(skill in unlocked for skill in MYSTERY_NODES[node_id]["prereqs"])


def mystery_node_active(owned, unlocked, node_id):
    """An owned node works while the skills it needs are still owned (it is never lost: it wakes again with them)."""
    return node_id in owned and prereqs_met(node_id, unlocked)


def mystery_state(node_id, owned, unlocked, knowledge):
    """'hidden' (needs skills first), 'short' (revealed, not enough knowledge), 'available', 'dormant' (owned, its skills
    are gone for now) or 'owned'."""
    if node_id in owned:
        return "owned" if prereqs_met(node_id, unlocked) else "dormant"
    if not prereqs_met(node_id, unlocked):
        return "hidden"
    return "available" if knowledge >= MYSTERY_NODES[node_id]["cost"] else "short"


def mystery_odds_text(node_id, run_number, event_count, hidden=False):
    """The revealed odds in words, with this run's exact events."""
    found = mystery_events_in_run(node_id, run_number, event_count)
    if run_number <= 1:
        where = "Run 1 is the fixed baseline, so it touches nothing in run 1."
    elif found:
        where = f"In run {run_number}: event{'s' if len(found) != 1 else ''} {', '.join(str(n) for n in found)}."
    else:
        where = f"Run {run_number} has no such event."
    if hidden:  # FY-34: fog of war
        where = "Which events is hidden by the fog."
    return f"Odds: 1 event in {MYSTERY_ODDS_IN}, fixed by the run number and the event's place (never a roll). {where}"


def mystery_event_text(node_id):
    """The short banner for a touched event."""
    return {"lucky_break": "Lucky Break: this event's damage is halved", "windfall": "Windfall Harvest: growth pays double here"}[node_id]
