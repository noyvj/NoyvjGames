"""R4-PG-17 fault tracing (engine, no page code): every fifth round the lights flicker; check three instruments and name
the cause for a small bonus. Nothing is timed, nothing breaks and a wrong name only shrinks the bonus. The readings are
this game's simplification of how real faults look. Every cause has its own set of three, and some pairs are shared, so
all three instruments matter."""

from grid_state_features import clean_int, clean_number, feature_field

FLICKER_EVERY = 5
FIRST_BONUS, LATER_BONUS = 30, 10
INSTRUMENTS = (("volt", "Voltmeter"), ("freq", "Frequency meter"), ("heat", "Thermal camera"))
READINGS = {
    "volt": {"dip": "One short dip.", "flutter": "A rapid flutter, on and off.", "spike": "A sharp jump upward."},
    "freq": {"down": "The frequency sagged, then crept back.", "up": "The frequency rose, then crept back.",
             "steady": "Steady all the way through."},
    "heat": {"normal": "Nothing warmer than its surroundings.", "joint": "One small, very hot spot.",
             "transformer": "A whole transformer glowing warm."},
}
# (id, name, volt, freq, heat, why)
CAUSES = (
    ("plant_trip", "A big generator tripped off", "dip", "down", "normal",
     "Supply vanished for a moment, so every spinning machine gave up a little speed."),
    ("load_drop", "A very large load switched off", "spike", "up", "normal",
     "With less to feed, generators sped up and the voltage rose until the controls caught it."),
    ("motor_start", "A large motor starting", "dip", "steady", "normal",
     "A starting motor draws a big gulp of current nearby: local voltage dips, the whole grid barely notices."),
    ("overload", "An overloaded transformer", "dip", "steady", "transformer",
     "Too much load through one transformer heats it all over and drags its voltage down."),
    ("loose_joint", "A loose connection", "flutter", "steady", "joint",
     "A poor joint resists, heats in one spot and makes and breaks contact."),
    ("tree", "A branch brushing a line", "flutter", "steady", "normal",
     "The wind taps a branch against the wire; nothing on your equipment gets hot."),
    ("lightning", "A lightning surge", "spike", "steady", "normal",
     "A surge arrives, is sent to earth by the arresters and is gone."),
    ("capacitor", "A failing capacitor bank", "spike", "steady", "joint",
     "A capacitor switching badly throws voltage up, and its bad terminal runs hot."),
)
CAUSE = {row[0]: row for row in CAUSES}


def _clean_wrong(raw):
    if not isinstance(raw, list) or len(raw) != 2 or not isinstance(raw[1], list):
        return []
    ids = [i for i in raw[1][:len(CAUSES)] if isinstance(i, str) and i in CAUSE]
    return [clean_int(0, 10 ** 6)(raw[0]), ids]


feature_field("fault_solved", lambda: 0, clean_int(0, 10 ** 6))  # round of the last flicker traced
feature_field("fault_wrong", list, _clean_wrong)  # [flicker round, wrong names tried]
feature_field("fault_bonus", lambda: 0.0, clean_number())


def open_flicker(state):
    """The round of the flicker still waiting to be traced, or 0."""
    latest = state.round_number // FLICKER_EVERY * FLICKER_EVERY
    return latest if latest and state.fault_solved < latest else 0


def flicker_cause(state, flicker_round):
    return state.stream("fault", flicker_round).choice([row[0] for row in CAUSES])


def practice_cause(number):
    """Practice flickers go round all eight causes (3 and 8 share no factor)."""
    return CAUSES[(number * 3 + 1) % len(CAUSES)][0]


def wrong_names(state, flicker_round):
    return state.fault_wrong[1] if state.fault_wrong and state.fault_wrong[0] == flicker_round else []


def name_flicker(state, cause_id):
    """Name the open flicker's cause. Returns (right, funds earned)."""
    flicker = open_flicker(state)
    if not flicker or cause_id not in CAUSE:
        return False, 0
    if cause_id != flicker_cause(state, flicker):
        if cause_id not in wrong_names(state, flicker):
            state.fault_wrong = [flicker, wrong_names(state, flicker) + [cause_id]]
        return False, 0
    # Campaign levels, challenges, the daily grid and the Moon are scored on their own money: no bonus there.
    bonus = 0 if state.works_blocker() else (LATER_BONUS if wrong_names(state, flicker) else FIRST_BONUS)
    state.fault_solved = flicker
    state.fault_wrong = []
    state.funds += bonus
    state.lifetime_revenue += bonus
    state.fault_bonus += bonus
    return True, bonus
