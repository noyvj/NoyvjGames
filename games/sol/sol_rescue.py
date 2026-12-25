"""R4-SO-13: six hand-made rescue worlds (La36). A small puzzle beside the real game: build from a fixed stock, run
a cycle when you like, and reach the goal within a building limit. No timer, no luck, retry whenever you like."""

from sol_ft import clean_ids, field, refuse, state, view

# A building: (label, cost, stock made per cycle, ecology change per cycle). One cycle stands for ten seconds.
MINER = ("Miner", 20, 10, -10)
RECYCLER = ("Recycler", 30, 0, 20)
DRONE = ("Drone", 15, 0, 5)

RESCUES = [
    {"id": "ceres", "name": "Ceres Dry Dock", "story": "Ceres has no water left and barely any ecology.",
     "stock": 60, "eco": 5, "slots": 6, "goal_stock": 60, "goal_eco": 50, "parts": [MINER, RECYCLER]},
    {"id": "vesta", "name": "Vesta Thin Air", "story": "The scrubbers on Vesta are tired: Recyclers heal less.",
     "stock": 70, "eco": 40, "slots": 6, "goal_stock": 150, "goal_eco": 50,
     "parts": [MINER, ("Recycler", 30, 0, 15), DRONE]},
    {"id": "europa", "name": "Europa Shelf", "story": "A clean moon with a big order to fill. Keep it clean.",
     "stock": 40, "eco": 100, "slots": 6, "goal_stock": 300, "goal_eco": 90, "parts": [MINER, RECYCLER]},
    {"id": "titan", "name": "Titan Yard", "story": "Recyclers are dear here. Drones are cheap but small.",
     "stock": 80, "eco": 30, "slots": 7, "goal_stock": 200, "goal_eco": 60,
     "parts": [MINER, ("Recycler", 60, 0, 20), DRONE]},
    {"id": "ganymede", "name": "Ganymede Outpost", "story": "Room for only four buildings.",
     "stock": 50, "eco": 60, "slots": 4, "goal_stock": 250, "goal_eco": 40, "parts": [MINER, RECYCLER, DRONE]},
    {"id": "charon", "name": "Charon Ruin", "story": "Ecology is at zero, so no miner will run until it is healed.",
     "stock": 90, "eco": 0, "slots": 7, "goal_stock": 120, "goal_eco": 80, "parts": [MINER, RECYCLER, DRONE]},
]
RESCUE_BY_ID = {r["id"]: r for r in RESCUES}

field("rescues", list, clean_ids(RESCUE_BY_ID))

_run = {}  # the attempt on screen (not saved): {"id", "stock", "eco", "built": [n per part], "cycles"}


def fresh_attempt(rescue):
    return {"id": rescue["id"], "stock": rescue["stock"], "eco": rescue["eco"], "built": [0] * len(rescue["parts"]), "cycles": 0}


def solved(rescue, run):
    return run["stock"] >= rescue["goal_stock"] and run["eco"] >= rescue["goal_eco"]


def build_part(rescue, run, index):
    """A new attempt state with one more of part `index`, or None when it cannot be built."""
    cost = rescue["parts"][index][1]
    if sum(run["built"]) >= rescue["slots"] or run["stock"] < cost:
        return None
    built = list(run["built"])
    built[index] += 1
    return dict(run, stock=run["stock"] - cost, built=built)


def run_cycle(rescue, run):
    """Ten seconds: miners make stock (less under 10% ecology, nothing at 0), then ecology moves."""
    output = 0 if run["eco"] <= 0 else 0.75 if run["eco"] < 10 else 1
    stock = run["stock"] + sum(n * p[2] for n, p in zip(run["built"], rescue["parts"])) * output
    eco = run["eco"] + sum(n * p[3] for n, p in zip(run["built"], rescue["parts"]))
    return dict(run, stock=min(stock, 9999), eco=max(0, min(100, eco)), cycles=run["cycles"] + 1)


def _current():
    return RESCUE_BY_ID.get(_run.get("id"))


def _finish():
    rescue = _current()
    if solved(rescue, _run) and rescue["id"] not in state["rescues"]:
        state["rescues"].append(rescue["id"])
    return f"{rescue['name']} is rescued!" if solved(rescue, _run) else ""


def _open(rescue_id):
    if rescue_id not in RESCUE_BY_ID:
        _run.clear()
        return ""
    _run.clear()
    _run.update(fresh_attempt(RESCUE_BY_ID[rescue_id]))
    return ""


def _build(text):
    rescue = _current()
    if rescue is None or not text.isdigit() or int(text) >= len(rescue["parts"]):
        return refuse("Pick a rescue first.")
    after = build_part(rescue, _run, int(text))
    if after is None:
        return refuse("No free plot, or not enough stock.")
    _run.update(after)
    return _finish()


def _cycle(_text):
    rescue = _current()
    if rescue is None:
        return refuse("Pick a rescue first.")
    _run.update(run_cycle(rescue, _run))
    return _finish()


def _rescue_data():
    rescue = _current()
    data = {"list": [{"id": r["id"], "name": r["name"], "done": r["id"] in state["rescues"]} for r in RESCUES], "run": None}
    if rescue:
        data["run"] = {
            "id": rescue["id"], "name": rescue["name"], "story": rescue["story"], "stock": round(_run["stock"], 1),
            "eco": round(_run["eco"]), "cycles": _run["cycles"], "goalStock": rescue["goal_stock"],
            "goalEco": rescue["goal_eco"], "used": sum(_run["built"]), "slots": rescue["slots"],
            "done": solved(rescue, _run),
            "parts": [{"name": p[0], "cost": p[1], "makes": p[2], "eco": p[3], "built": n,
                       "can": build_part(rescue, _run, i) is not None}
                      for i, (p, n) in enumerate(zip(rescue["parts"], _run["built"]))],
        }
    return data


view("rescue", _rescue_data, open=_open, build=_build, cycle=_cycle)
