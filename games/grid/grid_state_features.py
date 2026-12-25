"""GridState mixin: a small registry for the saved fields of the newer features (boss rounds, town support, storms,
the R&D lab, the energy market, challenges, the autopilot, the campaign ...).

Each feature module registers its saved fields with feature_field(name, default, clean):
  default()   returns a fresh default value (a number, string, list or dict),
  clean(raw)  returns a checked value for it, or a default when the raw value is wrong.
get_state() writes a field ONLY when it differs from its default (so every old save stays byte-for-byte what it was)
and load_state() reads each one through its own clean() (a missing key is the default, so old saves load unchanged).
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

import copy

FEATURE_FIELDS = []  # (name, default factory, clean function), in registration order
ROUND_START_HOOKS = []  # functions(state), run at the start of advance_round()
BUILD_BLOCKERS = []  # functions(state, plant_type) -> reason text, or "" when building is allowed
AFTER_BUILD_HOOKS = []  # functions(state, plant_type), run after a successful build_plant()
AFTER_RETIRE_HOOKS = []  # functions(state, plant_type), run after a successful retire_plant()
CAPACITY_ADJUSTERS = []  # functions(state, capacity) -> capacity, applied to this round's output for revenue
REVENUE_MULTIPLIERS = []  # functions(state, capacity, demand) -> factor on this round's base revenue (1.0 = none)
ROUND_END_HOOKS = []  # functions(state, info), run at the end of advance_round(); info says what the round did


def round_start_hook(function):
    """Decorator: run function(state) at the start of every advance_round()."""
    ROUND_START_HOOKS.append(function)
    return function


def capacity_adjuster(function):
    """Decorator: function(state, capacity) returns this round's output after the feature's effect (never below 0)."""
    CAPACITY_ADJUSTERS.append(function)
    return function


def revenue_multiplier(function):
    """Decorator: function(state, capacity, demand) returns a factor for the round's revenue from met demand."""
    REVENUE_MULTIPLIERS.append(function)
    return function


def build_blocker(function):
    """Decorator: function(state, plant_type) returns why building is paused right now ("" = allowed)."""
    BUILD_BLOCKERS.append(function)
    return function


def after_build_hook(function):
    """Decorator: run function(state, plant_type) after a successful build."""
    AFTER_BUILD_HOOKS.append(function)
    return function


def after_retire_hook(function):
    """Decorator: run function(state, plant_type) after a successful retire."""
    AFTER_RETIRE_HOOKS.append(function)
    return function


def round_end_hook(function):
    """Decorator: run function(state, info) at the end of every advance_round(). info is a dict with round, event,
    aging, demand (the demand that round was played against) and capacity (the output that met it)."""
    ROUND_END_HOOKS.append(function)
    return function


def feature_field(name, default, clean):
    """Register one saved field. A field with the same name is registered once."""
    if not any(field[0] == name for field in FEATURE_FIELDS):
        FEATURE_FIELDS.append((name, default, clean))


def clean_bool(raw):
    return raw is True


def clean_int(low=0, high=10 ** 6):
    def clean(raw):
        if isinstance(raw, bool) or not isinstance(raw, (int, float)) or raw != raw or abs(raw) == float("inf"):
            return low if low > 0 else 0
        return max(low, min(high, int(raw)))
    return clean


def clean_number(low=0.0, high=10.0 ** 9):
    def clean(raw):
        if isinstance(raw, bool) or not isinstance(raw, (int, float)) or raw != raw or abs(raw) == float("inf"):
            return max(low, 0.0)
        return float(max(low, min(high, raw)))
    return clean


def clean_text(limit=200):
    def clean(raw):
        return raw[:limit] if isinstance(raw, str) else ""
    return clean


def clean_choice(options, fallback):
    def clean(raw):
        return raw if isinstance(raw, str) and raw in options else fallback
    return clean


class GridStateFeatures:
    """Sets every registered field to its default, writes the non-default ones and reads them back, validated."""

    def features_init(self):
        for name, default, _clean in FEATURE_FIELDS:
            setattr(self, name, default())

    def features_save(self):
        out = {}
        for name, default, _clean in FEATURE_FIELDS:
            value = getattr(self, name, default())
            if value != default():
                out[name] = copy.deepcopy(value)
        return out

    def build_block_reason(self, plant_type):
        for blocker in BUILD_BLOCKERS:
            reason = blocker(self, plant_type)
            if reason:
                return reason
        return ""

    def features_adjust_capacity(self, capacity):
        for adjuster in CAPACITY_ADJUSTERS:
            capacity = max(0.0, adjuster(self, capacity))
        return capacity

    def features_revenue_multiplier(self, capacity, demand):
        factor = 1.0
        for multiplier in REVENUE_MULTIPLIERS:
            factor *= multiplier(self, capacity, demand)
        return factor

    def features_after_build(self, plant_type):
        for hook in AFTER_BUILD_HOOKS:
            hook(self, plant_type)

    def features_after_retire(self, plant_type):
        for hook in AFTER_RETIRE_HOOKS:
            hook(self, plant_type)

    def features_round_start(self):
        for hook in ROUND_START_HOOKS:
            hook(self)

    def features_round_end(self, info):
        for hook in ROUND_END_HOOKS:
            hook(self, info)

    def features_load(self, data):
        for name, default, clean in FEATURE_FIELDS:
            if name in data:
                setattr(self, name, clean(data[name]))
            else:
                setattr(self, name, default())


# GC-10 boss rounds (the engine is in grid_state_round.py, the text in grid_advance.py).
feature_field("boss_rounds_enabled", lambda: False, clean_bool)
feature_field("bosses_beaten", lambda: 0, clean_int(0, 10 ** 6))
feature_field("last_boss_message", lambda: "", clean_text(200))


def note_money(state, key, amount, sign):
    """Book money a round-end hook moved after the round's books were written: the recap line `key` (kept positive), the
    recap's net (sign says which way) and the funds figure already in the round's history."""
    if state.last_round_recap:
        state.last_round_recap[key] = state.last_round_recap.get(key, 0.0) + amount
        state.last_round_recap["net"] += sign * amount
    if state.funds_history:
        state.funds_history[-1] = state.funds
    if state.round_snapshots:
        state.round_snapshots[-1]["funds"] = state.funds
