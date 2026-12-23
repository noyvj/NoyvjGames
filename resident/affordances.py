"""The authored affordance table: how much each game mode REWARDS each playstyle dimension, from 0 (not at all) to 1
(it is what the mode is about). Written by hand and reviewed by the owner; the model never touches it. The six
dimensions are the style weights in styles.py. Adding a game or mode is adding entries here (and an adapter).

Signal, with the reason for each number:
  daily_easy   2 transmitters, 8 pings, par 3-6, shading helps: a small clean puzzle. Rewards efficiency a little
               (little room to beat par), completion some, nothing else.
  daily_hard   4 transmitters, 9 pings, par 5-7, no shading: par is tight and every ping counts, so it is the best
               mode for efficiency; committing with pings to spare is a real risk; still one fixed puzzle a day.
  practice     a new puzzle from a code, any board size: new corners (novelty), room to gamble and to try odd things
               (risk, exploit, randomness), a bit less about a perfect par.
Honest limit (from the plan): one deterministic puzzle gives a Breaker or a Chaos player little to exploit, which is
why every exploit_seeking and randomness number is low. That is the point of the table: it says so in numbers.
"""

from resident.styles import STYLE_KEYS


def _a(efficiency, risk, novelty, completion, exploit_seeking, randomness):
    return {"efficiency": efficiency, "risk": risk, "novelty": novelty, "completion": completion,
            "exploit_seeking": exploit_seeking, "randomness": randomness}


AFFORDANCES = {
    "signal": {
        "daily_easy": _a(0.65, 0.15, 0.20, 0.55, 0.05, 0.05),
        "daily_hard": _a(0.90, 0.45, 0.30, 0.50, 0.15, 0.10),
        "practice": _a(0.60, 0.50, 0.80, 0.40, 0.30, 0.40),
    },
}


def get_affordance(game, mode):
    """The six numbers for a game mode (a fresh dict), or None if the table has no entry."""
    entry = AFFORDANCES.get(game, {}).get(mode)
    return dict(entry) if entry else None


def modes_for(game):
    return list(AFFORDANCES.get(game, {}))


def validate_affordances():
    """Problems in the table (empty list = fine)."""
    problems = []
    for game, modes in AFFORDANCES.items():
        for mode, entry in modes.items():
            if set(entry) != set(STYLE_KEYS):
                problems.append("%s/%s: keys must be exactly %s" % (game, mode, ", ".join(STYLE_KEYS)))
            for key, value in entry.items():
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= value <= 1.0:
                    problems.append("%s/%s.%s must be a number from 0 to 1" % (game, mode, key))
    return problems
