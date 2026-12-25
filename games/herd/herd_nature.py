"""R4-PH: fixed tables and pure rules for the More to do extras (field notebook, night pasture, farm visits, barn
robots). No browser calls and no state."""

# R4-PH-1: wild animals that come back as the farm gets gentler. Each is ticked the first time its condition holds and
# stays ticked; nothing can lose it. `need` is the plain sentence shown until then.
ANIMALS = {
    "hare": ("Hare", "Put anything into feed, caps or capture.", lambda f: f["levers"] >= 1),
    "bees": ("Bees", "Turn part of the farm to plant-based produce.", lambda f: f["pivot"] >= 1),
    "frog": ("Frog", "Install a capture system.", lambda f: f["capture"] >= 1),
    "sparrows": ("Sparrows", "Keep 5 or more cattle with pressure under a quarter.",
                 lambda f: f["herd"] >= 5 and f["pressure"] < 0.25),
    "hedgehog": ("Hedgehog", "Buy feed additives twice.", lambda f: f["feed"] >= 2),
    "badger": ("Badger", "Buy herd caps twice.", lambda f: f["caps"] >= 2),
    "owl": ("Owl", "Reach round 10 with pressure under a tenth.", lambda f: f["round"] >= 10 and f["pressure"] < 0.10),
    "swallows": ("Swallows", "Cut methane per cow to 70% of where it started.",
                 lambda f: f["herd"] >= 1 and f["ratio"] <= 0.70),
    "heron": ("Heron", "Earn sustainable certification.", lambda f: f["certified"]),
    "fox": ("Fox", "Keep 10 or more cattle at 60% methane per cow or less.",
            lambda f: f["herd"] >= 10 and f["ratio"] <= 0.60),
    "bat": ("Bat", "Breed low-methane genetics.", lambda f: f["genetics"] >= 1),
    "dragonfly": ("Dragonfly", "Buy capture systems three times.", lambda f: f["capture"] >= 3),
}


def animals_here(farm):
    """The ids whose condition holds for this snapshot of a farm."""
    return [key for key, (_name, _need, test) in ANIMALS.items() if test(farm)]


def notebook_rows(seen):
    rows = [{"id": key, "seen": key in seen, "name": name, "need": need} for key, (name, need, _t) in ANIMALS.items()]
    count = sum(1 for row in rows if row["seen"])
    return {"animals": rows, "seen": count, "of": len(rows), "percent": round(100 * count / len(rows))}


def _whole(value):
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 10**7


def clean_store(data):
    """The browser record behind the extras, with anything unexpected replaced by its empty form."""
    data = data if isinstance(data, dict) else {}
    seen = data.get("animals")
    number = lambda key: data[key] if _whole(data.get(key)) else 0
    return {
        "animals": [a for a in ANIMALS if isinstance(seen, list) and a in seen],
        "visit": number("visit"), "farms_helped": number("farms_helped"), "best_stars": min(3, number("best_stars")),
        "night_visits": number("night_visits"), "cows_counted": number("cows_counted"),
        "parts": number("parts"), "last_round": number("last_round"),
        "robots": {key: data["robots"][key] for key in ROBOTS
                   if isinstance(data.get("robots"), dict) and _whole(data["robots"].get(key))},
    }


# R4-PH-2: the extension officer. Three farms run by the computer, five points of your effort to share among them, and
# each lever helps each farm by a different amount (a second point on the same lever gives half, a third a quarter).
# Invented figures for a puzzle: the farm's description says which lever suits it.
LEVERS = ("feed", "caps", "capture")
EFFORT = 5
FARM_KINDS = (
    ("feed", "Thin winter grazing and hungry cows."),
    ("caps", "Crowded paddocks, more cattle than the grass can carry."),
    ("capture", "A big open manure store behind the barn."),
    ("feed", "Cows fed on whatever is cheapest that week."),
    ("caps", "The herd doubled last year and the fields have not caught up."),
    ("capture", "Slurry sheds that nobody has covered."),
)
FARM_NAMES = ("Fenby", "Carr", "Oakridge", "Low Meadow", "Stott's", "Highfield", "Marram", "Ashdown")


def _mix(seed):
    return (seed * 2654435761 + 12345) % 4294967296


def visit_farms(number):
    """The same visit number always brings the same three farms: one best suited to each lever."""
    seed = _mix(number + 41)
    farms = []
    names = sorted(range(len(FARM_NAMES)), key=lambda i: _mix(seed + i * 977))[:3]
    for index, lever in enumerate(sorted(LEVERS, key=lambda name: _mix(seed + LEVERS.index(name) * 131))):
        kinds = [text for kind, text in FARM_KINDS if kind == lever]
        seed = _mix(seed)
        strong = 24 + (seed >> 9) % 25
        weak = [4 + (seed >> 17) % 8, 4 + (seed >> 23) % 8]
        effect = {lever: strong}
        for other, amount in zip([name for name in LEVERS if name != lever], weak):
            effect[other] = amount
        farms.append({"name": FARM_NAMES[names[index]], "clue": kinds[(seed >> 5) % len(kinds)], "effect": effect})
    return farms


def methane_cut(farms, plan):
    """plan is one {lever: points} per farm."""
    total = 0.0
    for farm, points in zip(farms, plan):
        for lever in LEVERS:
            total += sum(farm["effect"][lever] / (2 ** step) for step in range(points.get(lever, 0)))
    return total


def best_cut(farms):
    """The most the five points can do: always take the next most useful point."""
    gains = sorted((farm["effect"][lever] / (2 ** step) for farm in farms for lever in LEVERS for step in range(EFFORT)),
                   reverse=True)
    return sum(gains[:EFFORT])


def visit_stars(cut, best):
    return 3 if cut >= best - 1e-9 else 2 if cut >= 0.85 * best else 1


def clean_plan(plan):
    """Three {lever: whole points} with exactly EFFORT points in all, else None."""
    if not isinstance(plan, list) or len(plan) != 3:
        return None
    cleaned = []
    for points in plan:
        if not isinstance(points, dict) or any(k not in LEVERS or not _whole(v) for k, v in points.items()):
            return None
        cleaned.append(dict(points))
    return cleaned if sum(sum(p.values()) for p in cleaned) == EFFORT else None


# R4-PH-4: barn robots. A part arrives with every round you play; robots are a collection that works in the barn and
# keeps a tally. They change no number on the farm.
ROBOTS = {
    "milker": ("Milking robot", 5, "Milks at the cow's own pace."),
    "pusher": ("Feed pusher", 8, "Nudges the feed back where the herd can reach it."),
    "sniffer": ("Methane sniffer drone", 12, "Hovers the barn looking for leaks."),
    "scraper": ("Slurry scraper", 15, "Keeps the floor clean and the store topped up."),
    "lamp": ("Night lamp rover", 20, "Walks the fence after dark with a warm light."),
}
