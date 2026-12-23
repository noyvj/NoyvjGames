"""Playstyles as data. A style is six weights between 0 and 1; a character is a name, a style and a starting personality.

The six weights say what a player of that style cares about:
    efficiency        wants the fewest moves; waste hurts (par, pings used against par)
    risk              commits early, gambles, plays with little margin
    novelty           wants new modes, new corners, never the same twice
    completion        wants to finish everything, all of it, correctly
    exploit_seeking   probes edges and rules, hunts unintended solutions
    randomness        plays for the strange outcome, dislikes the obvious line

Version 1 builds one resident, Ohm, who is the Optimizer. The other eight profiles are here as data only (a new
resident later is a new entry, not new code); nothing in v1 uses them. Weights are read by resident/fit.py (style fit
and mode choice) and by the persona prompt later.
"""

STYLE_KEYS = ("efficiency", "risk", "novelty", "completion", "exploit_seeking", "randomness")


def _w(efficiency, risk, novelty, completion, exploit_seeking, randomness):
    return {"efficiency": efficiency, "risk": risk, "novelty": novelty, "completion": completion,
            "exploit_seeking": exploit_seeking, "randomness": randomness}


STYLES = {
    "optimizer": {
        "title": "Optimizer",
        "blurb": "min-max, par, waste is pain",
        "weights": _w(0.95, 0.20, 0.20, 0.50, 0.10, 0.05),
    },
    "breaker": {
        "title": "Breaker",
        "blurb": "probes edges, hunts exploits and unintended solutions",
        "weights": _w(0.30, 0.60, 0.50, 0.20, 0.95, 0.30),
    },
    "chaos": {
        "title": "Chaos",
        "blurb": "plays for the strange outcome, hates the obvious line",
        "weights": _w(0.05, 0.70, 0.70, 0.10, 0.40, 0.95),
    },
    "completionist": {
        "title": "Completionist",
        "blurb": "finishes everything, lists, percent",
        "weights": _w(0.30, 0.10, 0.30, 0.95, 0.10, 0.05),
    },
    "explorer": {
        "title": "Explorer",
        "blurb": "new corners, new modes, never repeats",
        "weights": _w(0.15, 0.40, 0.95, 0.30, 0.30, 0.40),
    },
    "speedrunner": {
        "title": "Speedrunner",
        "blurb": "fewest moves, fastest route",
        "weights": _w(0.85, 0.75, 0.25, 0.20, 0.50, 0.10),
    },
    "storyteller": {
        "title": "Storyteller",
        "blurb": "plays for scenes and names things",
        "weights": _w(0.10, 0.30, 0.70, 0.50, 0.10, 0.50),
    },
    "planner": {
        "title": "Planner",
        "blurb": "long plans, hates surprises",
        "weights": _w(0.65, 0.05, 0.20, 0.60, 0.15, 0.02),
    },
    "cautious": {
        "title": "Cautious",
        "blurb": "never risks a loss",
        "weights": _w(0.50, 0.02, 0.15, 0.70, 0.05, 0.05),
    },
}

# A character: a style plus a starting personality. Moods are the resting point each mood drifts back toward.
# Biases are the lasting, slow-moving ones (see state.py): a favourite game, ONE grudge, a few irrational dislikes.
# A bias key must exist in state.TRIGGERS so that code can tell when a session touched it.
CHARACTERS = {
    "ohm": {
        "name": "Ohm",
        "style": "optimizer",
        "blurb": "a small anxious repair robot stuck in the radio room; literal, precise, a little apologetic, keeps "
                 "tallies of its own mistakes, hates being wrong",
        "baseline_moods": {"boredom": 0.25, "curiosity": 0.50, "attachment": 0.40},
        "start_moods": {"boredom": 0.20, "curiosity": 0.50, "attachment": 0.40},
        "favourite": {"game": "signal", "strength": 0.70},
        "grudge": {"key": "corner_a1", "label": "the A1 corner, which is never anywhere near anything", "strength": 0.50},
        "dislikes": [
            {"key": "reading_sum_7", "label": "readings of 7", "strength": 0.60},
            {"key": "row_5", "label": "row 5, which looks too central to be honest", "strength": 0.35},
            {"key": "finish_par_plus_one", "label": "finishing exactly one ping over par", "strength": 0.45},
        ],
    },
}

DEFAULT_CHARACTER = "ohm"


def style_weights(name):
    """The six weights of a style as a fresh dict; an unknown name gives the Optimizer."""
    profile = STYLES.get(name) or STYLES["optimizer"]
    return dict(profile["weights"])


def validate_styles():
    """Problems in the style table (empty list = fine). Tested; also a guard for anyone adding an entry."""
    problems = []
    for name, profile in STYLES.items():
        weights = profile.get("weights", {})
        if set(weights) != set(STYLE_KEYS):
            problems.append("%s: weights must be exactly %s" % (name, ", ".join(STYLE_KEYS)))
        for key, value in weights.items():
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not 0.0 <= value <= 1.0:
                problems.append("%s.%s must be a number from 0 to 1" % (name, key))
    for name, character in CHARACTERS.items():
        if character["style"] not in STYLES:
            problems.append("%s: unknown style %r" % (name, character["style"]))
    return problems
