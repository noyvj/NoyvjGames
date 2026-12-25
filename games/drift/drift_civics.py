"""The small engine pieces that sit beside RegionState (R4-DR / R4-PD): the region's `civics` record, arrival shapes
(DR-6). Pure functions on a region; no DOM. drift_model_region calls them, so this module imports nothing from it."""

# DR-6: how arrivals are spread over the first rounds. Chosen before round 1; no luck.
ARRIVAL_SHAPES = {
    "steady": {"label": "Steady rise", "blurb": "The usual pattern: a few more people each round."},
    "surge": {
        "label": "Sudden surge",
        "blurb": "Two and a half times as many people in rounds 1 to 4, then a quieter stretch up to round 12.",
    },
    "trickle": {
        "label": "Slow trickle",
        "blurb": "Fewer people than usual up to round 16, then the usual pattern.",
    },
    "waves": {
        "label": "Two waves",
        "blurb": "Twice as many people in rounds 3 to 6 and again in rounds 13 to 16, with calmer rounds between.",
    },
}


def shape_multiplier(shape, round_number):
    """What the arrival shape does to one round's arrivals (1 for the steady pattern)."""
    if shape == "surge":
        return 2.5 if round_number <= 4 else (0.7 if round_number <= 12 else 1.0)
    if shape == "trickle":
        return 0.6 if round_number <= 16 else 1.0
    if shape == "waves":
        if 3 <= round_number <= 6 or 13 <= round_number <= 16:
            return 2.0
        return 0.7 if round_number <= 16 else 1.0
    return 1.0


def new_civics():
    """Everything a region records for these features; only the parts that differ from this are saved."""
    return {"shape": "steady"}


def is_shaped(region):
    """A region on a non-default arrival shape keeps no bests or records, like an Atlas start."""
    return region.civics["shape"] != "steady"


def set_shape(region, shape):
    if shape not in ARRIVAL_SHAPES or not region.can_set_start():
        return False
    region.civics["shape"] = shape
    return True


def civics_state_fields(region):
    default = new_civics()
    saved = {key: value for key, value in region.civics.items() if value != default[key]}
    return {"civics": saved} if saved else {}


def load_civics(region, data):
    """Reads the civics record back; a missing or damaged part is left at its default (old saves have none)."""
    region.civics = new_civics()
    raw = data.get("civics")
    if not isinstance(raw, dict):
        return
    if isinstance(raw.get("shape"), str) and raw["shape"] in ARRIVAL_SHAPES:
        region.civics["shape"] = raw["shape"]
