"""Optional run variants: starting twists (GE-24). Fixed tables and pure helpers; no browser calls, no state.

Every variant is opt-in, chosen before a run's first event and shown beforehand, and none of them is decided by luck
(a "surprise" is a fixed function of the run number, so the same run number always gets the same one)."""


# GE-24: a starting twist is a quirk a run begins with. `resources` and `resilience` are added once, when the twist is
# set; `growth_lost` is how many growth units never pay out (the income is worked out from max(0, units - lost));
# `growth_locked` means growth cannot be bought at all this run.
TWISTS = {
    "none": {
        "label": "No twist", "blurb": "A plain start: nothing added, nothing taken away.",
        "resources": 0, "resilience": 0, "growth_lost": 0, "growth_locked": False,
    },
    "rich_start": {
        "label": "Rich Start", "blurb": "+60 resources to begin with, but growth cannot be bought this run.",
        "resources": 60, "resilience": 0, "growth_lost": 0, "growth_locked": True,
    },
    "fortified_slum": {
        "label": "Fortified Slum", "blurb": "+2 resilience to begin with, but your first growth unit pays nothing (-1 growth).",
        "resources": 0, "resilience": 2, "growth_lost": 1, "growth_locked": False,
    },
    "steady_hands": {
        "label": "Steady Hands", "blurb": "+1 growth unit to begin with, but -30 resources.",
        "resources": -30, "resilience": 0, "growth_lost": 0, "growth_locked": False, "growth": 1,
    },
}
DEFAULT_TWIST = "none"
SURPRISE_TWIST = "surprise"  # the select's "decided by the run number" choice; a run stores the twist it resolved to


def twist_for_run_number(run_number):
    """The surprise twist for a run number: a fixed pick from the real twists, so it can be looked up beforehand."""
    keys = [key for key in TWISTS if key != DEFAULT_TWIST]
    return keys[(int(run_number) * 7 + 3) % len(keys)]


def clean_twist(value):
    return value if isinstance(value, str) and value in TWISTS else DEFAULT_TWIST


def resolve_twist_choice(choice, run_number):
    """What the select's value means for a run: a twist key, "surprise" (by the run number) or nothing."""
    if choice == SURPRISE_TWIST:
        return twist_for_run_number(run_number)
    return clean_twist(choice)


def twist_text(key):
    twist = TWISTS[clean_twist(key)]
    return f"{twist['label']}: {twist['blurb']}"
