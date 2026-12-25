"""R4-PS-22: Other Stars. A made-up system grown from a short seed name: the same name always gives the same eight
worlds (La63: our world templates, renamed and re-tuned). Played in cycles you run yourself; your best is kept."""

from sol_ft import field, is_int, refuse, state, view

SEED_MAX = 12
WORLD_COUNT = 8
START_STOCK = 60
ECO_FOR_TERRAFORM = 70
SALVAGE = 5  # stock every cycle brings by itself, so a system can never be stuck
SYLLABLES = ("ka", "ri", "ven", "tor", "ul", "sa", "mi", "dre", "no", "pha", "lis", "qor", "en", "zu", "ha", "bel")
KINDS = ("Home", "Red", "Moon", "Cloud", "Rubble", "Ice", "Giant", "Ringed")  # our eight templates


def clean_seed(text):
    return "".join(c for c in str(text).upper() if c.isascii() and c.isalnum())[:SEED_MAX]


def _rolls(seed):
    """An endless stream of small numbers that depends only on the seed (FNV then a linear step)."""
    value = 2166136261
    for char in seed:
        value = ((value ^ ord(char)) * 16777619) % (2 ** 32)
    while True:
        value = (value * 1664525 + 1013904223) % (2 ** 32)
        yield value >> 16


def system(seed):
    rolls = _rolls(clean_seed(seed))
    worlds = []
    for i, kind in enumerate(KINDS):
        name = "".join(SYLLABLES[next(rolls) % len(SYLLABLES)] for _s in range(2 + next(rolls) % 2)).capitalize()
        worlds.append({
            "name": name, "kind": kind,
            "miner_cost": 30 + 5 * i + next(rolls) % 4 * 5, "recycler_cost": 30 + 5 * i + next(rolls) % 4 * 5,
            "output": 8 + next(rolls) % 9 + i, "heal": 15 + next(rolls) % 3 * 5, "rate": 6 + next(rolls) % 5,
        })
    return worlds


def new_run(seed):
    return {"seed": seed, "cycles": 0, "stock": START_STOCK, "w": [[80, 0, 0, 0] for _i in range(WORLD_COUNT)]}


def _clean(value):
    if not isinstance(value, dict) or not value:
        return None
    seed, worlds = value.get("seed"), value.get("w")
    if not (isinstance(seed, str) and seed and clean_seed(seed) == seed and is_int(value.get("cycles"), 0, 10 ** 6)
            and is_int(value.get("stock"), 0, 10 ** 9) and isinstance(worlds, list) and len(worlds) == WORLD_COUNT):
        return None
    tops = (100, 100, 99, 99)
    if not all(isinstance(w, list) and len(w) == 4 and all(is_int(v, 0, top) for v, top in zip(w, tops)) for w in worlds):
        return None
    return {"seed": seed, "cycles": value["cycles"], "stock": value["stock"], "w": [list(w) for w in worlds]}


def _clean_best(value):
    if not isinstance(value, dict):
        return None
    return dict([(k, v) for k, v in value.items() if isinstance(k, str) and clean_seed(k) == k and k and is_int(v, 1, 10 ** 6)][-20:])


field("stars_run", dict, _clean)
field("stars_best", dict, _clean_best)


def open_count(run):
    """One world to begin with; each world at half terraformed opens another."""
    return min(WORLD_COUNT, 1 + sum(1 for w in run["w"] if w[1] >= 50))


def complete(run):
    return all(w[1] >= 100 for w in run["w"])


def star_build(run, index, what):
    worlds = system(run["seed"])
    if not 0 <= index < open_count(run) or what not in ("miner", "recycler") or complete(run):
        return False
    cost = worlds[index][what + "_cost"]
    slot = 2 if what == "miner" else 3
    if run["stock"] < cost or run["w"][index][slot] >= 99:
        return False
    run["stock"] -= cost
    run["w"][index][slot] += 1
    return True


def cycle(run):
    for spec, world in zip(system(run["seed"]), run["w"]):
        ecology, terraform, miners, recyclers = world
        output = 0 if ecology <= 0 else 0.75 if ecology < 10 else 1
        run["stock"] = min(10 ** 9, run["stock"] + int(miners * spec["output"] * output))
        world[0] = max(0, min(100, ecology + recyclers * spec["heal"] - miners * 10))
        if recyclers and world[0] >= ECO_FOR_TERRAFORM:
            world[1] = min(100, terraform + spec["rate"])
    run["stock"] = min(10 ** 9, run["stock"] + SALVAGE)
    run["cycles"] += 1


def _record(run):
    if not complete(run):
        return ""
    best = state["stars_best"].get(run["seed"])
    if not best or run["cycles"] < best:
        state["stars_best"] = _clean_best(dict(state["stars_best"], **{run["seed"]: run["cycles"]}))
    return f"{run['seed']} is green: {run['cycles']} cycles."


def _start(text):
    seed = clean_seed(text)
    if not seed:
        return refuse("Type a short name: letters and numbers.")
    state["stars_run"] = new_run(seed)
    return f"The system {seed} is charted."


def _build(text):
    run = state["stars_run"]
    index, _, what = text.partition(":")
    if not run or not index.isdigit() or not star_build(run, int(index), what):
        return refuse("That cannot be built yet.")
    return ""


def _run(text):
    run = state["stars_run"]
    if not run or complete(run):
        return refuse("Start a system first.")
    for _i in range(5 if text == "5" else 1):
        cycle(run)
        if complete(run):
            return _record(run)
    return ""


def _leave(_text):
    state["stars_run"] = {}
    return ""


def _star_data():
    run = state["stars_run"]
    data = {"best": [{"seed": k, "cycles": v} for k, v in state["stars_best"].items()], "run": None}
    if run:
        opened = open_count(run)
        data["run"] = {
            "seed": run["seed"], "cycles": run["cycles"], "stock": run["stock"], "done": complete(run),
            "green": sum(1 for w in run["w"] if w[1] >= 100), "total": WORLD_COUNT,
            "worlds": [dict(spec, ecology=w[0], terraform=w[1], miners=w[2], recyclers=w[3],
                            canMiner=run["stock"] >= spec["miner_cost"], canRecycler=run["stock"] >= spec["recycler_cost"])
                       for spec, w in zip(system(run["seed"])[:opened], run["w"][:opened])],
        }
    return data


view("stars", _star_data, start=_start, build=_build, run=_run, leave=_leave)
