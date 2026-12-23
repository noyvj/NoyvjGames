"""Coal town loyalty (GC-14): retiring fossil plants shifts a Town Support meter. Fund retraining (or phased closures)
to keep it up; if it crashes, one round of protest pauses building, then it eases. Support also moves the resilience
score by up to 5 points once the town has been tested.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

Nothing is lost: a protest only pauses BUILDING for one round (selling, maintaining, advancing and retraining all
still work), ends by itself and leaves support at a recovered level, so it can never loop. No fossil plant retired
means the meter never starts and every older run plays exactly as before.
"""

from grid_state_features import (
    after_retire_hook, build_blocker, clean_bool, clean_int, feature_field, round_end_hook,
)

TOWN_START = 60
TOWN_PROTEST_AT = 25
TOWN_AFTER_PROTEST = 40
TOWN_RETIRE_HIT = {"coal": 10, "gas": 6}
TOWN_PHASED_FEE = 25
TOWN_PHASED_HIT_DIVISOR = 2
TOWN_RETRAIN_GAIN = 15
TOWN_RETRAIN_BASE_COST = 60
TOWN_RETRAIN_COST_STEP = 20
TOWN_RECOVERY_PER_ROUND = 1

feature_field("town_started", lambda: False, clean_bool)
feature_field("town_support", lambda: TOWN_START, clean_int(0, 100))
feature_field("town_protest", lambda: False, clean_bool)
feature_field("town_phased", lambda: False, clean_bool)
feature_field("town_retrainings", lambda: 0, clean_int(0, 10 ** 4))
feature_field("town_protests_seen", lambda: 0, clean_int(0, 10 ** 4))


class GridStateTown:
    """Town support methods for GridState (mixed in by grid_state.py)."""

    def town_retrain_cost(self):
        return TOWN_RETRAIN_BASE_COST + TOWN_RETRAIN_COST_STEP * self.town_retrainings

    def can_fund_retraining(self):
        return self.town_started and self.town_support < 100 and self.funds >= self.town_retrain_cost()

    def fund_retraining(self):
        """Spend funds to raise support (and end a protest at once). False when it is not possible right now."""
        if not self.can_fund_retraining():
            return False
        self.funds -= self.town_retrain_cost()
        self.town_retrainings += 1
        self.town_support = min(100, self.town_support + TOWN_RETRAIN_GAIN)
        self.town_protest = False
        return True

    def toggle_town_phased(self):
        self.town_phased = not self.town_phased
        return self.town_phased

    def town_resilience_adjust(self):
        """Up to +-5 points on the resilience score, 0 until the town has been tested (support 50 = no change)."""
        if not self.town_started:
            return 0.0
        return (self.town_support - 50) / 10.0

    def town_word(self):
        s = self.town_support
        return "protesting" if self.town_protest else "loyal" if s >= 70 else "steady" if s >= 45 else "uneasy" if s >= 25 else "angry"


@after_retire_hook
def town_after_retire(state, plant_type):
    hit = TOWN_RETIRE_HIT.get(plant_type)
    if not hit:
        return
    state.town_started = True
    if state.town_phased:
        hit = max(1, hit // TOWN_PHASED_HIT_DIVISOR)
        state.funds = max(0.0, state.funds - TOWN_PHASED_FEE)
    state.town_support = max(0, state.town_support - hit)


@build_blocker
def town_build_blocker(state, plant_type):
    if state.town_protest:
        return "Protest at the gates: building is paused for this round. Fund retraining to end it, or press Advance Round."
    return ""


@round_end_hook
def town_after_round(state, info):
    if not state.town_started:
        return
    if state.town_protest:  # the round that was played under protest is over: it ends, support eases back
        state.town_protest = False
        state.town_support = max(state.town_support, TOWN_AFTER_PROTEST)
        return
    if state.town_support < TOWN_START:
        state.town_support = min(TOWN_START, state.town_support + TOWN_RECOVERY_PER_ROUND)
    if state.town_support <= TOWN_PROTEST_AT:
        state.town_protest = True
        state.town_protests_seen += 1


def town_text(state):
    if not state.town_started:
        return ("Town support: not tested yet. Retiring a coal or gas plant tests it: workers lose jobs, so support dips. "
                "Retraining funds (or phased closures) keep the town on your side.")
    text = (
        f"Town support: {state.town_support} of 100, {state.town_word()}. Retiring coal costs {TOWN_RETIRE_HIT['coal']}, "
        f"gas {TOWN_RETIRE_HIT['gas']}; it eases by {TOWN_RECOVERY_PER_ROUND} a round. Resilience effect: "
        f"{state.town_resilience_adjust():+.1f}."
    )
    if state.town_protest:
        text += " PROTEST: building is paused for this round (retraining ends it at once)."
    return text
