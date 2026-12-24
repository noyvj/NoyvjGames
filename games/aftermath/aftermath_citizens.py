"""GE-9: the citizen roster as fixed tables and pure helpers. No state and no browser calls.

Up to three named people are picked from a shown pool before a run: nothing is drawn or rolled. A specialist takes a
wage and softens their kind of event; the Gambler takes no wage, adds to every growth unit's pay and loses a fixed sum
on every third event, both known before the run. After each event a specialist whose kind it was either earns a deed
(the settlement held it) or has a setback. Nobody is ever lost: the fates are a record that carries into later runs."""

from aftermath_rules import EVENT_LABEL, HELD_PREVENTED_FRACTION, entry_prevented


CITIZEN_MAX = 3
CITIZEN_WAGE = 10
GAMBLER_BONUS_PER_UNIT = 2
GAMBLER_BAD_EVERY = 3  # the gamble fails on the 3rd, 6th, 9th... event
GAMBLER_LOSS = 30
CITIZEN_VETERAN_DEEDS = 3  # deeds across runs after which a specialist asks no wage
_COUNT_MAX = 1_000_000

CITIZENS = {
    "engineer": {"name": "Mara Okafor", "role": "Engineer", "events": ("infrastructure_failure",), "bonus": 0.30},
    "organizer": {"name": "Tomas Reyes", "role": "Organizer", "events": ("civil_unrest",), "bonus": 0.30},
    "gambler": {"name": "Juno Vale", "role": "Gambler", "events": (), "bonus": 0.0},
    "medic": {"name": "Priya Nand", "role": "Medic", "events": ("heatwave", "heat_mortality"), "bonus": 0.25},
    "warden": {"name": "Hollis Abara", "role": "Flood warden", "events": ("flood", "storm"), "bonus": 0.15},
    "quartermaster": {"name": "Sam Ito", "role": "Quartermaster", "events": ("supply_chain",), "bonus": 0.30},
}


def clean_citizens(value):
    """Known ids, in catalogue order, at most CITIZEN_MAX."""
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(key for key in CITIZENS if key in value)[:CITIZEN_MAX]


def is_veteran(key, records):
    return bool(CITIZENS[key]["events"]) and records.get(key, {}).get("deeds", 0) >= CITIZEN_VETERAN_DEEDS


def wage(key, records):
    if not CITIZENS[key]["events"] or is_veteran(key, records):
        return 0
    return CITIZEN_WAGE


def citizen_bonus(chosen, event_type):
    """The extra mitigation the chosen citizens give against one kind of event."""
    return sum(CITIZENS[key]["bonus"] for key in chosen if event_type in CITIZENS[key]["events"])


def gamble_fails(event_index):
    """True when the event at this (0-based) position is one the Gambler loses on."""
    return (event_index + 1) % GAMBLER_BAD_EVERY == 0


def fates(chosen, entry, event_index):
    """{id: "deed" | "setback" | "lost"} for one resolved event (only the citizens it touched)."""
    out = {}
    prevented = entry_prevented(entry)
    total = prevented + entry.get("damage", 0.0)
    held = total > 0 and prevented / total >= HELD_PREVENTED_FRACTION
    for key in chosen:
        if entry.get("type") in CITIZENS[key]["events"]:
            out[key] = "deed" if held else "setback"
        elif key == "gambler" and gamble_fails(event_index):
            out[key] = "lost"
    return out


def fate_sentence(key, fate, event_type):
    name = CITIZENS[key]["name"]
    if fate == "deed":
        return f"{name} held the line against the {EVENT_LABEL[event_type].lower()} (a deed)."
    if fate == "setback":
        return f"{name} could not hold the {EVENT_LABEL[event_type].lower()} and is shaken, but stays on (a setback)."
    return f"{name}'s gamble failed: {GAMBLER_LOSS} resources."


def offer_text(key, records):
    """The line beside a citizen's checkbox."""
    person = CITIZENS[key]
    head = f"{person['name']}, {person['role']}"
    if key == "gambler":
        return (
            f"{head}: each growth unit pays {GAMBLER_BONUS_PER_UNIT} more at every event, but the gamble loses "
            f"{GAMBLER_LOSS} resources on every third event (the 3rd, 6th, 9th). No wage."
        )
    against = " and ".join(EVENT_LABEL[e] for e in person["events"])
    price = "veteran, asks no wage" if is_veteran(key, records) else f"wage {CITIZEN_WAGE} resources"
    return f"{head}: {person['bonus'] * 100:.0f}% more mitigation against {against} ({price})."


def tally(event_log, chosen):
    """{id: (deeds, setbacks, losses)} over a run's events."""
    out = {key: [0, 0, 0] for key in chosen}
    order = ("deed", "setback", "lost")
    for entry in event_log:
        for key, fate in (entry.get("citizens") or {}).items():
            if key in out and fate in order:
                out[key][order.index(fate)] += 1
    return {key: tuple(counts) for key, counts in out.items()}


def fate_lines(event_log, chosen):
    """One line per citizen for the end-of-run summary."""
    lines = []
    for key, (deeds, setbacks, losses) in tally(event_log, chosen).items():
        person = CITIZENS[key]
        if key == "gambler":
            fate = f"the gamble failed {losses} time{'s' if losses != 1 else ''}" if losses else "never lost a gamble"
        elif not deeds and not setbacks:
            fate = "had a quiet run"
        else:
            fate = f"{deeds} deed{'s' if deeds != 1 else ''}, {setbacks} setback{'s' if setbacks != 1 else ''}"
        lines.append(f"{person['name']} ({person['role']}): {fate}.")
    return lines


def sanitize_records(value):
    """meta["citizens"]: {id: {"runs", "deeds", "setbacks"}} for known ids, whole numbers only."""
    out = {}
    if not isinstance(value, dict):
        return out
    for key in CITIZENS:
        item = value.get(key)
        if not isinstance(item, dict):
            continue
        record = {}
        for field in ("runs", "deeds", "setbacks"):
            number = item.get(field, 0)
            ok = isinstance(number, int) and not isinstance(number, bool) and number > 0
            record[field] = min(number, _COUNT_MAX) if ok else 0
        if any(record.values()):
            out[key] = record
    return out


def remember(records, event_log, chosen):
    """(new records, ids that just became veterans) after a paid-out run."""
    records = {key: dict(value) for key, value in records.items()}
    new_veterans = []
    for key, (deeds, setbacks, _losses) in tally(event_log, chosen).items():
        was = is_veteran(key, records)
        item = records.setdefault(key, {"runs": 0, "deeds": 0, "setbacks": 0})
        item["runs"] += 1
        item["deeds"] += deeds
        item["setbacks"] += setbacks
        if not was and is_veteran(key, records):
            new_veterans.append(key)
    return records, new_veterans
