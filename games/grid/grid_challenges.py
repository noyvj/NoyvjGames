"""GridState mixin: the opt-in challenge set (GC-27): Net-Zero Sprint, Coal Forever, Frugal and Nuclear Renaissance.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

A challenge is picked before the first build (like the starting scenario) and judged by the round hooks. Missing one
costs nothing: the run carries on as a normal run and the badge simply stays unearned. The numbers are in grid_rules.py
(CHALLENGES and the CHALLENGE_* constants); the saved best and badge live in the career (see grid_challenge_ui.py).
"""

from grid_rules import (
    CHALLENGE_FRUGAL_LIMIT, CHALLENGE_MIN_COAL, CHALLENGE_RENEWABLE_GOAL, CHALLENGE_ROUNDS, CHALLENGES,
    PLANT_CAPACITY, RENEWABLE_TYPES,
)
from grid_state_features import clean_bool, clean_choice, clean_int, clean_number, clean_text, feature_field, round_end_hook

feature_field("challenge", lambda: "", clean_choice(tuple(CHALLENGES), ""))
feature_field("challenge_result", lambda: "", clean_choice(("won", "missed"), ""))
feature_field("challenge_rounds", lambda: 0, clean_int(0, 10 ** 6))
feature_field("challenge_max_spend", lambda: 0.0, clean_number(0.0, 10.0 ** 9))
feature_field("challenge_spend_mark", lambda: 0.0, clean_number(0.0, 10.0 ** 9))
feature_field("challenge_message", lambda: "", clean_text(240))
feature_field("challenge_banked", lambda: False, clean_bool)


class GridStateChallenges:
    """Challenge methods for GridState (mixed in by grid_state.py)."""

    def set_challenge(self, challenge_id):
        """Pick a challenge ('' for none). Only before anything is built or advanced."""
        if challenge_id != "" and challenge_id not in CHALLENGES:
            return False
        if not self.unstarted():
            return False
        self.challenge = challenge_id
        self.challenge_result = ""
        self.challenge_rounds = 0
        self.challenge_max_spend = 0.0
        self.challenge_spend_mark = 0.0
        self.challenge_message = ""
        self.challenge_banked = False
        return True

    def challenge_renewable_share(self):
        total = self.total_capacity()
        if total <= 0:
            return 0.0
        return sum(self.plant_counts[t] * PLANT_CAPACITY[t] for t in RENEWABLE_TYPES) / total

    def challenge_spend_now(self):
        return self.lifetime_build_spend + self.lifetime_maintenance_spend


def _finish(state, result, message):
    state.challenge_result = result
    state.challenge_message = message


@round_end_hook
def challenge_after_round(state, info):
    cid = state.challenge
    if not cid or state.challenge_result:
        return
    played = info["round"]
    name = CHALLENGES[cid]["name"]
    grade = state.benchmark_grade() or "F"
    spent = state.challenge_spend_now() - state.challenge_spend_mark
    state.challenge_spend_mark = state.challenge_spend_now()
    state.challenge_max_spend = max(state.challenge_max_spend, spent)
    done = played >= CHALLENGE_ROUNDS
    if cid == "net_zero_sprint":
        if state.challenge_renewable_share() >= CHALLENGE_RENEWABLE_GOAL:
            state.challenge_rounds = played
            _finish(state, "won", f"{name} met in {played} round(s): {CHALLENGE_RENEWABLE_GOAL * 100:.0f}% of capacity is renewable.")
        elif done:
            _finish(state, "missed", f"{name} not met in {CHALLENGE_ROUNDS} rounds. The run carries on as a normal run; try again with a new one.")
    elif cid == "frugal" and state.challenge_max_spend > CHALLENGE_FRUGAL_LIMIT:
        _finish(state, "missed", f"{name} not met: one round's spending reached {state.challenge_max_spend:.0f}. The run carries on as normal; a new run can try again.")
    elif cid == "nuclear_renaissance" and (state.cumulative_built["wind"] or state.cumulative_built["solar"]):
        _finish(state, "missed", f"{name} not met: a wind or solar plant was built. The run carries on as normal; a new run can try again.")
    elif done:
        ok = {
            "coal_forever": grade in "AB" and state.plant_counts["coal"] >= CHALLENGE_MIN_COAL,
            "frugal": grade in "ABC",
            "nuclear_renaissance": grade in "AB",
        }[cid]
        if ok:
            state.challenge_rounds = played
            _finish(state, "won", f"{name} met after {played} rounds with grade {grade}.")
        else:
            _finish(state, "missed", f"{name} not met after {CHALLENGE_ROUNDS} rounds (grade {grade}). The run carries on as normal; a new run can try again.")
