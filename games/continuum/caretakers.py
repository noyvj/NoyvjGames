"""Continuum -- R4-PO-4: robot caretakers (no DOM).

In the last three eras the settlement can commission robot helpers, one of each model, and name them. Each takes a job:
a small steady change after every season. They live in `campaign.ui["caretakers"]` (plain JSON, validated on every read),
so a save without any is exactly as before and nothing changes until one is commissioned."""

import sim

KEY = "caretakers"
NAME_MAX = 24

# model id: (model name, era it arrives, default name, job, {change per season})
MODELS = {
    "sweeper": ("Street Sweeper", "digital", "Brush", "clears a little pollution", {"pollution": -0.01}),
    "courier": ("Courier", "digital", "Parcel", "brings 3 materials", {"materials": 3.0}),
    "tutor": ("Tutor", "digital", "Chalk", "adds 1.5 knowledge", {"knowledge": 1.5}),
    "gardener": ("Hydro Gardener", "space", "Sprig", "grows 3 food", {"food": 3.0}),
    "fitter": ("Fitter", "space", "Ratchet", "makes 0.3 tools", {"tools": 0.3}),
    "steward": ("Land Steward", "space", "Moss", "mends a little land", {"land": 0.004}),
    "planner": ("Route Planner", "relay", "Compass", "eases a little sprawl", {"sprawl": -0.01}),
    "lamplighter": ("Lamplighter", "relay", "Wick", "sets 1 surplus aside", {"surplus": 1.0}),
}

COSTS = {
    "digital": {"materials": 80.0, "tools": 8.0, "knowledge": 40.0},
    "space": {"materials": 120.0, "tools": 12.0, "knowledge": 70.0},
    "relay": {"materials": 160.0, "tools": 16.0, "knowledge": 100.0},
}


def clean_name(value, default):
    if not isinstance(value, str):
        return default
    name = " ".join("".join(c for c in value if c.isprintable()).split())[:NAME_MAX].strip()
    return name or default


def owned(ui):
    """{model id: given name}, in the model order, from an untrusted entry."""
    raw = ui.get(KEY)
    if not isinstance(raw, dict):
        return {}
    return {model: clean_name(raw[model], MODELS[model][2]) for model in MODELS if model in raw}


def arrived(model, era):
    return sim.era_index(era) >= sim.era_index(MODELS[model][1])


def cost(model):
    return COSTS[MODELS[model][1]]


def can_commission(ui, state, model):
    return (
        model in MODELS and model not in owned(ui) and arrived(model, state.era)
        and all(state.resources[key] >= amount for key, amount in cost(model).items())
    )


def commission(ui, state, model, name=""):
    if not can_commission(ui, state, model):
        return False
    for key, amount in cost(model).items():
        state.resources[key] -= amount
    helpers = owned(ui)
    helpers[model] = clean_name(name, MODELS[model][2])
    ui[KEY] = helpers
    return True


def rename(ui, model, name):
    helpers = owned(ui)
    if model not in helpers or not clean_name(name, ""):
        return False
    helpers[model] = clean_name(name, helpers[model])
    ui[KEY] = helpers
    return True


def after_season(ui, state, food_capacity):
    """Every commissioned helper does its job. Robots whose era the settlement is not in (a Look Back) rest."""
    for model in owned(ui):
        if not arrived(model, state.era):
            continue
        for key, amount in MODELS[model][4].items():
            if key == "land":
                state.land_health = min(1.0, state.land_health + amount)
            elif key == "pollution":
                state.pollution = max(0.0, state.pollution + amount)
            elif key == "sprawl":
                state.sprawl = max(0.0, state.sprawl + amount)
            elif key == "food":
                have = state.resources["food"]
                state.resources["food"] = max(have, min(food_capacity, have + amount))
            else:
                state.resources[key] += amount
