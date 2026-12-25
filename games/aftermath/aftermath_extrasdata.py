"""R4-PA: fixed tables and pure helpers for the "More to do" extras (goals, keepsakes, night view, convoys, clinic,
marathon). No browser calls and no state, so it can sit early in the module list."""

# R4-PA-6: three resilience goals, always shown, finishable in any order. A branch's level is one for each skill owned
# in it plus the use ranks (E-11) those skills have earned. Reaching level 5 unlocks a picture-only touch in the Night
# After view; nothing about the numbers changes.
GOAL_LEVEL = 5
GOAL_BRANCHES = {
    "weather": {"label": "Weather", "skills": ("early_warning", "climate_hardening"), "reward": "Aurora sky"},
    "community": {"label": "Community", "skills": ("community_reserves", "mutual_aid_network", "civic_preparedness"),
                  "reward": "Lantern parade"},
    "building": {"label": "Building", "skills": ("reinforced_infrastructure", "adaptive_growth"),
                 "reward": "Glass greenhouse"},
}


def goal_rows(unlocked, rank_of, names):
    """One row per branch: level, whether the goal is met, and the next thing that would raise the level."""
    rows = []
    for key, branch in GOAL_BRANCHES.items():
        owned = [s for s in branch["skills"] if s in unlocked]
        level = len(owned) + sum(rank_of(s) for s in owned)
        missing = [s for s in branch["skills"] if s not in unlocked]
        if level >= GOAL_LEVEL:
            step = "Done. " + branch["reward"] + " shows in the Night After view."
        elif missing:
            step = f"Next: unlock {names[missing[0]]}."
        else:
            step = "Next: use these skills in runs to raise their ranks."
        rows.append({
            "id": key, "label": branch["label"], "level": min(level, GOAL_LEVEL), "of": GOAL_LEVEL,
            "done": level >= GOAL_LEVEL, "reward": branch["reward"], "next": step,
        })
    return rows


# R4-PA-3: the Memento Cabinet. One keepsake for each kind of event this settlement has come through.
KEEPSAKES = {
    "flood": ("Flood marker", "A painted post showing how high the water got."),
    "heatwave": ("Paper fan", "Folded by hand and passed along the queue at the cool room."),
    "storm": ("Bent weathervane", "It still points. Nobody is sure at what."),
    "supply_chain": ("Last full crate", "Labelled 'share this' in marker."),
    "infrastructure_failure": ("Lantern", "Lit every night the grid was out."),
    "civil_unrest": ("Meeting bell", "Rung to start the talk that cooled things down."),
    "heat_mortality": ("Stopped clock", "Set to the hour the neighbours started checking on each other."),
}


def cabinet_rows(faced):
    """The cabinet's shelves: owned keepsakes show their name and story, the rest only name the event that leaves them."""
    rows = [{"id": key, "owned": key in faced, "name": name, "story": story} for key, (name, story) in KEEPSAKES.items()]
    owned = sum(1 for row in rows if row["owned"])
    return {"items": rows, "owned": owned, "of": len(rows), "percent": round(100 * owned / len(rows))}


# R4-PA-4: the Night After view. 48 households; every lit window is one that came through safe. Each 8 points of damage
# this run leaves one window dark for repairs (never more than 36, and nobody is ever lost).
HOUSEHOLDS = 48
DAMAGE_PER_DARK_WINDOW = 8
MAX_DARK_WINDOWS = 36


def night_view(damage_taken, events_faced):
    dark = min(MAX_DARK_WINDOWS, round(max(0.0, damage_taken) / DAMAGE_PER_DARK_WINDOW))
    lit = HOUSEHOLDS - dark
    if not events_faced:
        text = f"Nothing has hit yet. All {HOUSEHOLDS} households have their lights on."
    else:
        text = f"{lit} of {HOUSEHOLDS} households came through with the lights on. {dark} are dark while repairs are done; everyone is safe."
    return {"households": HOUSEHOLDS, "lit": lit, "text": text}


# R4-PA-1: relief convoys. A settlement run by the computer gets what you choose to send; with the first event of a
# later run it sends back a quarter more. One convoy a run.
CONVOY_AMOUNTS = (10, 20, 40)
CONVOY_RETURN = 1.25
CONVOY_KEPT = 60
TOWNS = {"ridgeway": "Ridgeway", "lowmarsh": "Lowmarsh", "alderton": "Alderton"}


def convoy_return(sent):
    return int(sent * CONVOY_RETURN + 0.5)


def _whole(value):
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 10**6


def clean_extras(data):
    """The saved extras record (meta["extras"]) with anything unexpected dropped; {} when there is nothing to keep."""
    data = data if isinstance(data, dict) else {}
    extras = {}
    convoys = [
        {"town": c["town"], "sent": c["sent"], "run": c["run"],
         "arrived": c["arrived"] if _whole(c.get("arrived")) else None}
        for c in (data.get("convoys") if isinstance(data.get("convoys"), list) else [])
        if isinstance(c, dict) and c.get("town") in TOWNS and c.get("sent") in CONVOY_AMOUNTS and _whole(c.get("run"))
    ]
    if convoys:
        extras["convoys"] = convoys[-CONVOY_KEPT:]
    clinic = data.get("clinic")
    if isinstance(clinic, list):
        clinic = [k for k in clinic if isinstance(k, str) and len(k) <= 16][-CLINIC_KEPT:]
        if clinic:
            extras["clinic"] = clinic
    marathon = data.get("marathon")
    if isinstance(marathon, dict) and _whole(marathon.get("finished")) and _whole(marathon.get("best")) and marathon["finished"]:
        extras["marathon"] = {"finished": marathon["finished"], "best": marathon["best"]}
    given = data.get("given")
    if isinstance(given, dict):
        given = {town: amount for town, amount in given.items() if town in TOWNS and _whole(amount) and amount}
        if given:
            extras["given"] = given
    return extras


# R4-PA-2: the field clinic after a heatwave. An invented supply puzzle: every neighbour has two ways to be looked after
# and the shelf holds only enough for some of the combinations. Not medical advice.
CLINIC_EVENTS = ("heatwave", "heat_mortality")
CLINIC_RECOVERY = 0.30
CLINIC_KEPT = 300
SUPPLIES = {"water": "water", "shade": "shade spot", "cool": "cool pack", "bed": "cot"}
CASES = (
    ("Mira", "worn out after a long walk", (("water", "shade"), ("bed",))),
    ("Old Tam", "dizzy in the queue", (("bed", "water"), ("cool", "shade"))),
    ("Ines", "hot and headachy", (("cool",), ("water", "water"))),
    ("Bo", "cramping after hauling sandbags", (("water", "bed"), ("water", "cool"))),
    ("Sef", "flushed from the glasshouse", (("shade", "cool"), ("water", "shade", "shade"))),
    ("Nadia", "tired from a night with no power", (("bed", "shade"), ("water", "cool"))),
    ("Pim", "thirsty and cross", (("water",), ("shade", "shade"))),
)
CLINIC_CASES = 4


def _mix(seed):
    return (seed * 2654435761 + 12345) % 4294967296


def _shelf_count(cases, picks):
    used = {key: 0 for key in SUPPLIES}
    for (_name, _sign, options), pick in zip(cases, picks):
        for item in options[pick]:
            used[item] += 1
    return used


def working_plans(cases, shelf):
    """Every choice of one option per case that fits on the shelf."""
    plans = []
    for number in range(2 ** len(cases)):
        picks = [(number >> i) & 1 for i in range(len(cases))]
        if all(n <= shelf[k] for k, n in _shelf_count(cases, picks).items()):
            plans.append(picks)
    return plans


def clinic_puzzle(run_number, event_index):
    """The same run and event always give the same puzzle: at least one plan works, and taking every first option never
    does."""
    seed = _mix(run_number * 101 + event_index + 7)
    while True:
        seed = _mix(seed)
        order = sorted(range(len(CASES)), key=lambda i: _mix(seed + i * 977))
        cases = [CASES[i] for i in order[:CLINIC_CASES]]
        hidden = [(seed >> (8 + i)) & 1 for i in range(CLINIC_CASES)]
        shelf = _shelf_count(cases, hidden)
        plans = working_plans(cases, shelf)
        if 0 < len(plans) <= 3 and [0] * CLINIC_CASES not in plans:
            return cases, shelf


def judge_clinic(cases, shelf, picks):
    """"" when the plan works, otherwise what is short."""
    if len(picks) != len(cases) or any(p not in (0, 1) for p in picks):
        return "Choose one way to help each neighbour."
    short = [f"{n - shelf[k]} more {SUPPLIES[k]}" for k, n in _shelf_count(cases, picks).items() if n > shelf[k]]
    return "That plan needs " + " and ".join(short) + ". Change a choice and try again." if short else ""


# R4-PA-5: the marathon, 40 events on one long timeline. Its knowledge is capped so it is a way to spend an evening,
# not a shortcut through the tree; it keeps its own finished count and best and joins no other comparison.
MARATHON_EVENTS = 40
MARATHON_KNOWLEDGE_CAP = 30
_MARATHON_TYPES = ("flood", "heatwave", "supply_chain", "storm", "infrastructure_failure", "civil_unrest", "heat_mortality")


def marathon_schedule(run_number):
    """Every type in turn, shuffled in blocks of seven, so the same run number always gives the same timeline."""
    events, block = [], 0
    while len(events) < MARATHON_EVENTS:
        block += 1
        events += sorted(_MARATHON_TYPES, key=lambda t: _mix(run_number * 131 + block * 17 + _MARATHON_TYPES.index(t) * 977))
    return events[:MARATHON_EVENTS]
