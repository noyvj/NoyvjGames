"""Challenge ladder (GF-11): three named score-attack goals with bronze, silver and gold medals and a trophy shelf.
A challenge is read from the farm you are already playing (its per-round record), so there is no separate mode to
enter and nothing to lose: a medal, once earned, is kept for good. Rounds are the only clock. Farms played under
custom Ranch Rules, a starting loadout or in the practice sandbox earn no medals (rules_unranked()).
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

import herd_runstate as runstate
from herd_model import rules_unranked
from herd_rules import METHANE_PENALTY_WEIGHT
from herd_util import _is_finite_number

MEDALS = {0: "no medal yet", 1: "bronze", 2: "silver", 3: "gold"}
MEDAL_GLYPHS = {0: "○", 1: "\U0001F949", 2: "\U0001F948", 3: "\U0001F947"}

DECOUPLE_HERD = 15
DECOUPLE_RATIO = 0.5
DECOUPLE_ROUNDS = {3: 9, 2: 12, 1: 15}  # medal -> the latest round it can be reached by
CAP_LIMIT = 15.0
CAP_WINDOW = 20
CAP_FUNDS = {1: 350.0, 2: 430.0, 3: 500.0}
FLOCK_WINDOW = 20
# A farm opens with 300 funds, so the flock has to add to that: with no free extras one bird is worth bronze (206 on a
# certified start, 312 on a Heritage Flock start). The free extras (golden cows, policy cash, feed blends) lift every farm.
FLOCK_SCORE = {1: 200.0, 2: 320.0, 3: 400.0}

CHALLENGES = [
    {"id": "decouple_fast", "label": "Decouple by round 15",
     "goal": f"Reach a herd of {DECOUPLE_HERD} with the coupling ratio at {DECOUPLE_RATIO} or lower. Bronze by round 15, silver by 12, gold by 9."},
    {"id": "cap_profit", "label": "Profit under a 15 methane cap",
     "goal": f"Play {CAP_WINDOW} rounds without any round adding more than {CAP_LIMIT:g} methane, and finish with as many funds as you can: "
             f"bronze {CAP_FUNDS[1]:g}, silver {CAP_FUNDS[2]:g}, gold {CAP_FUNDS[3]:g}."},
    {"id": "poultry_only", "label": "Poultry only",
     "goal": f"Never buy a single cow. Run a flock (it needs certification or the Heritage Flock perk; loadout runs earn no medals) and "
             f"reach a score of {FLOCK_SCORE[1]:g} (bronze), {FLOCK_SCORE[2]:g} (silver) or {FLOCK_SCORE[3]:g} (gold) after {FLOCK_WINDOW} rounds."},
]
CHALLENGE_IDS = [c["id"] for c in CHALLENGES]


def _records(farm):
    """[(rounds played, herd, coupling)] for every round with a record, plus the farm as it stands now."""
    rows = [(i, rec[0], rec[1]) for i, rec in enumerate(farm.round_records) if isinstance(rec, list) and len(rec) == 3]
    rows.append((farm.round_number - 1, farm.herd_size, farm.coupling_ratio()))
    return rows


def _evaluate_decouple(farm):
    reached = [rounds for rounds, herd, ratio in _records(farm) if herd >= DECOUPLE_HERD and ratio <= DECOUPLE_RATIO + 1e-9]
    if reached:
        best = min(reached)
        medal = max((m for m, latest in DECOUPLE_ROUNDS.items() if best <= latest), default=0)
        if medal:
            return {"medal": medal, "state": "done", "text": f"Reached after {best} rounds played."}
    played = farm.round_number - 1
    if played >= DECOUPLE_ROUNDS[1]:
        return {"medal": 0, "state": "closed", "text": "This farm is past round 15. A new farm can try again."}
    return {"medal": 0, "state": "open",
            "text": f"Herd {farm.herd_size} of {DECOUPLE_HERD}, coupling {farm.coupling_ratio():.2f} (target {DECOUPLE_RATIO:.2f}). {DECOUPLE_ROUNDS[1] - played} rounds left for bronze."}


def _increments(farm, rounds):
    history = farm.methane_history
    return [b - a for a, b in zip(history[:rounds + 1], history[1:rounds + 1])]


def _evaluate_cap(farm):
    over = [inc for inc in _increments(farm, CAP_WINDOW) if inc > CAP_LIMIT + 1e-9]
    if over:
        return {"medal": 0, "state": "closed", "text": f"A round added more than {CAP_LIMIT:g} methane. A new farm can try again."}
    if len(farm.methane_history) > CAP_WINDOW and CAP_WINDOW < len(farm.funds_history) and farm.funds_history[CAP_WINDOW] is not None:
        funds = farm.funds_history[CAP_WINDOW]
        medal = max((m for m, need in CAP_FUNDS.items() if funds >= need), default=0)
        return {"medal": medal, "state": "done", "text": f"Finished {CAP_WINDOW} rounds under the cap with {funds:.0f} funds."}
    played = farm.round_number - 1
    return {"medal": 0, "state": "open",
            "text": f"Round {min(farm.round_number, CAP_WINDOW)} of {CAP_WINDOW}. Methane added this round at the moment: {farm.methane_this_round():.1f} (limit {CAP_LIMIT:g}). {played} round{'s' if played != 1 else ''} played so far, all under the cap."}


def _never_bought_a_cow(farm):
    return farm.herd_size == 0 and not any(entry[1] == "herd" for entry in farm.lever_log)


def _evaluate_flock(farm):
    if not _never_bought_a_cow(farm):
        return {"medal": 0, "state": "closed", "text": "A cow was bought on this farm. A new farm can try again."}
    if (
        len(farm.methane_history) > FLOCK_WINDOW and FLOCK_WINDOW < len(farm.funds_history)
        and farm.funds_history[FLOCK_WINDOW] is not None and farm.poultry_size > 0
    ):
        score = farm.funds_history[FLOCK_WINDOW] - farm.methane_history[FLOCK_WINDOW] * METHANE_PENALTY_WEIGHT
        medal = max((m for m, need in FLOCK_SCORE.items() if score >= need), default=0)
        return {"medal": medal, "state": "done", "text": f"Finished {FLOCK_WINDOW} rounds without a cow, score {score:.0f}."}
    if not farm.poultry_unlocked():
        return {"medal": 0, "state": "open", "text": "No cows so far. The flock is not unlocked yet (certification or Heritage Flock)."}
    return {"medal": 0, "state": "open", "text": f"No cows so far, {farm.poultry_size} birds, round {farm.round_number} of {FLOCK_WINDOW}."}


_EVALUATORS = {"decouple_fast": _evaluate_decouple, "cap_profit": _evaluate_cap, "poultry_only": _evaluate_flock}


def challenge_status(challenge_id, farm=None):
    """How the farm stands on one challenge: {"medal": 0-3, "state": open|done|closed, "text": str}."""
    return _EVALUATORS[challenge_id](farm or runstate.farm)


def ladder_counts():
    """(medals held, medals possible)."""
    return sum(1 for v in runstate.challenge_medals.values() if v > 0), len(CHALLENGES)


def ladder_eligible():
    return not rules_unranked()


def update_medals():
    """Keeps the best medal ever reached on any farm. Returns a message for each new or better medal."""
    if not ladder_eligible():
        return []
    news = []
    for challenge in CHALLENGES:
        medal = challenge_status(challenge["id"])["medal"]
        if medal > runstate.challenge_medals.get(challenge["id"], 0):
            runstate.challenge_medals[challenge["id"]] = medal
            news.append(f"{MEDALS[medal].capitalize()} medal: {challenge['label']}")
    return news


def clean_medals(raw):
    """A save's medal dict, keeping only known challenges with a medal of 1 to 3."""
    medals = {}
    if isinstance(raw, dict):
        for key, value in raw.items():
            if key in CHALLENGE_IDS and _is_finite_number(value) and 1 <= value <= 3 and value == int(value):
                medals[key] = int(value)
    return medals
