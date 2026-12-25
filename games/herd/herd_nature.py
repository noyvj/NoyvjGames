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
    return {
        "animals": [a for a in ANIMALS if isinstance(seen, list) and a in seen],
    }
