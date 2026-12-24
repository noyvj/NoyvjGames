"""R4-HCMO-10: the last few finished jobs, kept so any of them can be watched again. A heist is a pure function of
its inputs, so only the inputs are stored (with the headline), and a saved list is checked field by field."""
import engine

LIMIT = 12
CLASSES = ("clean", "loud", "stranded", "bust")


def record(history, entry):
    """The new list with `entry` first. Replaying the same night (a retry) replaces its earlier entry."""
    same = (entry["target"], entry["seed"])
    return [entry] + [e for e in history if (e["target"], e["seed"]) != same][:LIMIT - 1]


def _whole(value, low, high):
    return value if type(value) is int and low <= value <= high else None


def clean(content, raw, max_gear):
    """A safe copy of a saved list; an entry that does not add up is dropped."""
    out = []
    for e in raw if isinstance(raw, list) else []:
        if not isinstance(e, dict) or e.get("target") not in content.targets or e.get("cls") not in CLASSES:
            continue
        crew = [c for c in e.get("crew", []) if isinstance(c, str) and c in content.crew] \
            if isinstance(e.get("crew"), list) else []
        if len(crew) != engine.LANES or len(set(crew)) != engine.LANES:
            continue
        numbers = {k: _whole(e.get(k), low, high) for k, low, high in
                   (("seed", 0, 2147483647), ("fees", 0, 10 ** 6), ("attempt", 1, 999), ("net", -10 ** 7, 10 ** 7))}
        if None in numbers.values():
            continue
        gear = [g for g in e.get("gear", []) if isinstance(g, str) and g in content.gear][:max_gear] \
            if isinstance(e.get("gear"), list) else []
        relations = e.get("relations") if isinstance(e.get("relations"), dict) else {}
        entry = {"target": e["target"], "crew": crew, "gear": gear, "cls": e["cls"],
                 "title": str(e.get("title", ""))[:120],
                 "plan": engine.clean_plan(content, e.get("plan"), len(content.targets[e["target"]]["beats"])),
                 "relations": {k: v for k, v in relations.items() if isinstance(k, str) and v in ("friends", "feud")}}
        entry.update(numbers)
        out.append(entry)
    return out[:LIMIT]


def run(content, entry):
    return engine.simulate(content, entry["target"], entry["crew"], entry["plan"], entry["gear"], entry["seed"],
                           entry["relations"], entry["fees"])
