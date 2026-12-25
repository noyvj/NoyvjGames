"""R4-PG-9: after three rough rounds in a row, offer help (a hint, or a one-off 10% lower demand). Always an offer: it
can be turned down, ignored, or never used."""

import grid_runstate as runstate
from grid_deck import ACTIONS, btn, notice, para
from grid_rules import PLANT_CAPACITY, PLANT_LABEL, RENEWABLE_TYPES
from grid_state_features import clean_bool, clean_int, feature_field, round_end_hook

BAD_ROUNDS_FOR_OFFER = 3
BAD_COVER = 0.8
EASE = 0.9

feature_field("bad_rounds", lambda: 0, clean_int(0, BAD_ROUNDS_FOR_OFFER))
feature_field("help_eased", lambda: False, clean_bool)
_message = {"text": "", "round": 0}


def bad_round(info):
    return bool(info["event"]) or info["capacity"] < BAD_COVER * info["demand"]


@round_end_hook
def count_bad_rounds(state, info):
    state.bad_rounds = min(BAD_ROUNDS_FOR_OFFER, state.bad_rounds + 1) if bad_round(info) else 0


def can_ease(state):
    """Not in campaign, challenge or daily runs, where everyone plays the same numbers."""
    return not state.works_blocker()


def hint(state):
    gap = state.demand + state.demand_growth_this_round() - state.total_capacity()
    if gap > 0:
        affordable = [t for t in PLANT_CAPACITY
                      if state.plant_cost(t) <= state.funds and not state.build_block_reason(t) and t != "battery"]
        if not affordable:
            return (f"You are about {gap:.0f} short. Nothing is affordable yet: advance a round or two to collect "
                    "revenue, or buy demand response when you can.")
        best = min(affordable, key=lambda t: state.plant_cost(t) / PLANT_CAPACITY[t])
        return (f"You are about {gap:.0f} short of next round's demand. The most power for your money right now is "
                f"{PLANT_LABEL[best]} ({state.plant_cost(best):.0f} for {PLANT_CAPACITY[best]}).")
    if state.fossil_capacity() > 0:
        renewable = min(RENEWABLE_TYPES, key=state.plant_cost)
        return ("Capacity is enough; the disruptions come from coal and gas emissions. Swap them out one at a time: "
                f"build {PLANT_LABEL[renewable]}, then retire a fossil plant.")
    return "Capacity is enough and clean. Keep old plants maintained and batteries charged."


@notice
def help_notice():
    state = runstate.state
    out = ""
    if _message["text"] and _message["round"] == state.round_number:
        out += para(_message["text"], "callout")
    if state.bad_rounds >= BAD_ROUNDS_FOR_OFFER:
        out += para("That has been a rough few rounds. Would you like help?", "callout")
        out += btn("help-hint", "Give me a hint") + " "
        if can_ease(state):
            out += btn("help-ease", "Ease demand by 10%") + " "
        out += btn("help-no", "No thanks")
    return out


def _answer(text):
    runstate.state.bad_rounds = 0
    _message.update(text=text, round=runstate.state.round_number)


def _hint(arg, value):
    _answer(hint(runstate.state))
    return True


def _ease(arg, value):
    state = runstate.state
    if state.bad_rounds < BAD_ROUNDS_FOR_OFFER or not can_ease(state):
        return False
    state.demand *= EASE
    state.help_eased = True
    _answer(f"Demand is eased to {state.demand:.0f}. Take your time.")
    return True


def _decline(arg, value):
    _answer("")
    return True


ACTIONS.update({"help-hint": _hint, "help-ease": _ease, "help-no": _decline})
