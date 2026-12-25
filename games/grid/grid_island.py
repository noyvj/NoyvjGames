"""R4-PG-4 the island rescue scenario (engine only): rebuild a storm-hit island's grid in three stages, each with its
own voices. Started from its panel, not from the scenario button. Nothing is timed and nothing can be lost."""

from grid_book import book_set, recording
from grid_rules import PLANT_CAPACITY, RENEWABLE_TYPES, SCENARIOS
from grid_state_features import clean_int, feature_field, round_end_hook

ISLAND = "island"
SCENARIOS[ISLAND] = {"label": "Island rescue", "funds": 450, "plants": {}, "demand": 60, "growth": 2}


def _clean_share(state):
    return 1 - state.fossil_share() if state.total_capacity() else 0.0


# (name, what to do, check(state), (speaker, words), (another speaker, words) once it is done)
STAGES = (
    ("The clinic", "Have at least 40 capacity and at least 1 battery.",
     lambda s: s.total_capacity() >= 40 and s.plant_counts["battery"] >= 1,
     ("Nurse Ama, the clinic", "The vaccine fridge must stay cold. I don't mind how, as long as it never stops."),
     ("Nurse Ama", "The fridge held all night. Thank you. The waiting room has light again.")),
    ("The fishers' ice house", "Meet the whole demand with at least one solar, wind or hydro plant standing.",
     lambda s: s.total_capacity() >= s.demand and any(s.plant_counts[t] for t in RENEWABLE_TYPES),
     ("Teo, fisher", "Without ice the catch spoils by noon. Cheap matters to us; diesel money is all gone."),
     ("Teo", "First ice in weeks. The boats go out tomorrow.")),
    ("The whole island", "Meet the whole demand with at least 60% of capacity clean.",
     lambda s: s.total_capacity() >= s.demand and _clean_share(s) >= 0.6,
     ("Elder Sione, islander", "The storm took the fuel barge for a month. I would like us not to wait on a barge again."),
     ("Elder Sione", "Every window is lit, and the wind and sun will be here next storm too.")),
)

feature_field("island_stage", lambda: 0, clean_int(0, len(STAGES)))


def island_active(state):
    return state.scenario == ISLAND


def check_island(state):
    """Finish every stage that is met, in order."""
    while island_active(state) and state.island_stage < len(STAGES) and STAGES[state.island_stage][2](state):
        state.island_stage += 1
    if state.island_stage == len(STAGES) and recording(state):
        book_set("story:island", 1)


def island_ending(state):
    if state.island_stage < len(STAGES):
        return ""
    share = _clean_share(state)
    if state.fossil_capacity() == 0:
        return ("The island runs on nothing but sun, wind and water. The fuel barge's old mooring becomes a place "
                "to swim.")
    if share >= 0.85:
        return "One small fuel tank stays for the worst nights. The rest of the year, the island does not need it."
    battery = state.plant_counts["battery"] * PLANT_CAPACITY["battery"]
    return ("The lights are back. Some of it still waits on a barge"
            + (", with batteries to bridge the gap." if battery else ". Teo says that can be next year's job."))


@round_end_hook
def island_after_round(state, info):
    check_island(state)
