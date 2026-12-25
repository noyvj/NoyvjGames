"""R4-PL: fixed tables and pure rules for the More to do extras (robot crew, strategy catalogue, Circular City). No
browser calls and no state."""

STATIONS = ("repair", "reuse", "recycle")
# R4-PL-1: (id, station, name, quirk, units the station needs before this robot turns up)
ROBOTS = (
    ("tink", "repair", "Tink", "Hums while soldering, always the same four notes.", 1),
    ("patch", "repair", "Patch", "Keeps every spare button, sorted by how sorry it looks.", 3),
    ("screw", "repair", "Mother Screw", "Names each screw and says goodbye to the stripped ones.", 6),
    ("shelley", "reuse", "Shelley", "Labels empty jars 'empty' in very neat letters.", 1),
    ("marlow", "reuse", "Marlow", "Will not stack odd sizes, and stacks them when nobody looks.", 3),
    ("dot", "reuse", "Dot", "Polishes everything twice, the second time for luck.", 6),
    ("crunch", "recycle", "Crunch", "Sorts by colour first and by the rules second.", 1),
    ("magpie", "recycle", "Magpie", "Keeps one shiny thing from each load. Only one. Usually.", 3),
    ("fen", "recycle", "Old Fen", "Sighs at mixed plastic, then separates it anyway.", 6),
)
CYCLES_PER_LEVEL = 3
MAX_LEVEL = 5
MAX_XP = CYCLES_PER_LEVEL * (MAX_LEVEL - 1)


def level_for(xp):
    return min(MAX_LEVEL, 1 + xp // CYCLES_PER_LEVEL)


def _whole(value, top=10**7):
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= top


# R4-PL-3: named strategies, recognised from the chain as it stands when its loop first closes. (key, name, how)
STRATEGIES = (
    ("repair_first", "Repair first", "Repair supplies more than any other source."),
    ("reuse_first", "Reuse first", "Reuse supplies more than any other source."),
    ("recycle_first", "Recycling first", "Recycling supplies more than any other source."),
    ("trade_heavy", "Trade-heavy", "Imports supply at least half of the circular material."),
    ("home_grown", "Home-grown", "Close with no trade partner at all."),
    ("one_trick", "One trick", "Close using one station and no trade."),
    ("balanced", "Balanced bench", "All three stations, within one unit of each other."),
    ("full_table", "Full table", "All three trade partners."),
    ("sprint", "Sprint", "Close by cycle 2."),
    ("slow_burn", "Slow burn", "Close on cycle 12 or later."),
    ("persuader", "Persuader", "Close after running a demand-side campaign."),
    ("specialist", "Specialist", "Close with a waste focus set."),
)
SPRINT_CYCLE = 2
SLOW_CYCLE = 12
COUNTED_KEEP = 200


def classify(units, supply, imports, partners, closed_cycle, culture, focus):
    """The strategy keys a closed chain matches. `units` and `supply` are per station, `imports` is the imported
    supply and `partners` the three trade counts."""
    sources = dict(supply, imports=imports)
    total = sum(sources.values())
    found = [
        f"{station}_first" for station in STATIONS
        if sources[station] > 0 and all(sources[station] > v for k, v in sources.items() if k != station)
    ]
    used = [s for s in STATIONS if units[s]]
    if imports > 0 and imports * 2 >= total:
        found.append("trade_heavy")
    if not any(partners):
        found.append("home_grown")
        if len(used) == 1:
            found.append("one_trick")
    if len(used) == len(STATIONS) and max(units.values()) - min(units.values()) <= 1:
        found.append("balanced")
    if all(partners):
        found.append("full_table")
    if closed_cycle <= SPRINT_CYCLE:
        found.append("sprint")
    if closed_cycle >= SLOW_CYCLE:
        found.append("slow_burn")
    if culture:
        found.append("persuader")
    if focus:
        found.append("specialist")
    return found


# R4-PL-5: Circular City. A mission is 8 cycles on its own small chain: (district, story, starting funds, what may be
# bought, goals). Goals are checked after the eighth cycle: "share" (circular in the last cycle, percent, at least),
# "extract" (new material over all 8, at most) and "funds" (at least).
CITY_CYCLES = 8
CITY = (
    ("Mend Lane", "A street of cobblers and menders.", 100, ("repair",), {"share": 60}),
    ("Jar Row", "Shops that want their bottles back.", 100, ("reuse",), {"share": 100, "funds": 1500}),
    ("Sorting Yard", "Big bins and bigger magnets.", 60, ("recycle",), {"share": 100, "extract": 70}),
    ("Share Sheds", "Tools lent, not sold.", 80, ("repair", "reuse"), {"share": 100, "extract": 60}),
    ("Ferry Quay", "Barges carry other towns' offcuts.", 100, ("trade", "regional"), {"share": 100, "funds": 1700}),
    ("Tinker Terrace", "Nothing leaves the terrace broken.", 60, ("repair", "recycle"), {"share": 100, "extract": 65}),
    ("Swap Market", "A stall for every odd part.", 50, ("reuse", "trade"), {"share": 100, "extract": 75, "funds": 1600}),
    ("Harbour Depot", "Deep-sea containers full of spares.", 120, ("overseas", "repair"), {"share": 100, "extract": 45, "funds": 1700}),
    ("Old Works", "A factory learns new habits.", 40, ("repair", "reuse", "recycle"), {"share": 100, "extract": 75, "funds": 1650}),
    ("Lantern Square", "The centre, lit by what it saved.", 60,
     ("repair", "reuse", "recycle", "trade", "regional", "overseas"), {"share": 100, "extract": 60, "funds": 1750}),
)


def city_goal_lines(goals, share, extracted, funds):
    """[(words, met)] for each goal of a mission."""
    lines = []
    if "share" in goals:
        lines.append((f"Circular share at least {goals['share']}% (now {share}%)", share >= goals["share"]))
    if "extract" in goals:
        lines.append((f"New material at most {goals['extract']} (used {extracted})", extracted <= goals["extract"]))
    if "funds" in goals:
        lines.append((f"Funds at least {goals['funds']} (now {funds})", funds >= goals["funds"]))
    return lines


def clean_stop(raw):
    """R4-PL-4: where the player stopped last time, or None."""
    if isinstance(raw, dict) and _whole(raw.get("cycle")) and _whole(raw.get("share"), 100):
        return {"cycle": raw["cycle"], "share": raw["share"]}
    return None


def clean_store(data):
    """The browser record behind the extras, with anything unexpected replaced by its empty form."""
    data = data if isinstance(data, dict) else {}
    robots = data.get("robots") if isinstance(data.get("robots"), dict) else {}
    crew = data.get("crew") if isinstance(data.get("crew"), dict) else {}
    ids = {r[0]: r[1] for r in ROBOTS}
    return {
        "robots": {k: min(v, MAX_XP) for k, v in robots.items() if k in ids and _whole(v)},
        "crew": {s: k for s, k in crew.items() if s in STATIONS and ids.get(k) == s},
        "credited": data["credited"] if _whole(data.get("credited")) else 1,
        "strategies": {
            k: v for k, v in (data.get("strategies") if isinstance(data.get("strategies"), dict) else {}).items()
            if k in {s[0] for s in STRATEGIES} and _whole(v)
        },
        "counted": [
            x for x in (data.get("counted") if isinstance(data.get("counted"), list) else []) if isinstance(x, str)
        ][-COUNTED_KEEP:],
        "stop": clean_stop(data.get("stop")),
        "city": sorted({
            x for x in (data.get("city") if isinstance(data.get("city"), list) else []) if _whole(x, len(CITY) - 1)
        }),
    }
