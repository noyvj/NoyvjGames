"""R4-GR-4 winter and summer split (engine, no page code). Opt-in, chosen before the first build: each round has a
summer peak (air conditioning) and a winter peak (heating), and each kind of plant covers them differently.
The factors are how EIA's 2025 figures differ between summer and winter (data/seasonal_factors.json, written by
tools/fetch_seasonal_factors.py): solar and wind from monthly capacity factors, hydro the same, and coal, gas and
nuclear from net summer against net winter capacity. The demand peaks, the battery rule and the bonus are game numbers."""

from grid_rules import GENERATION_TYPES, PLANT_CAPACITY
from grid_state_features import (
    clean_bool, clean_int, clean_number, feature_field, revenue_multiplier, round_end_hook,
)

SEASONS = ("summer", "winter")
SEASON_FACTORS = {
    "coal": (0.99, 1.0), "gas": (0.93, 1.0), "nuclear": (0.98, 1.0),
    "solar": (1.32, 0.68), "wind": (0.85, 1.15), "hydro": (1.0, 1.0),
}
SUMMER_PEAK = 1.12
WINTER_PEAK_START, WINTER_PEAK_STEP, WINTER_PEAK_MAX = 1.0, 0.01, 1.2  # heating grows round by round
BATTERY_SHARE = (1.0, 0.5)  # a long cold spell drains a battery: half as much help in winter
BOTH_PEAKS_BONUS = 0.10


def _clean_last(raw):
    number = clean_number(0.0, 10.0 ** 9)
    if not isinstance(raw, dict) or not all(s in raw for s in SEASONS):
        return {}
    out = {}
    for season in SEASONS:
        pair = raw[season]
        if not isinstance(pair, list) or len(pair) != 2:
            return {}
        out[season] = [number(pair[0]), number(pair[1])]
    return out


feature_field("seasons_on", lambda: False, clean_bool)
feature_field("seasons_met", lambda: 0, clean_int(0, 10 ** 6))
feature_field("season_last", dict, _clean_last)


def seasons_active(state):
    return state.seasons_on and not state.works_blocker()


def set_seasons(state, on):
    """Only before the first build or round, and not where plant works are off (campaign, challenge, daily, Moon)."""
    if not state.unstarted() or state.works_blocker():
        return False
    state.seasons_on = bool(on)
    state.season_last = {}
    return True


def season_peaks(demand, round_number):
    """(summer peak, winter peak) demand for a round."""
    winter = min(WINTER_PEAK_MAX, WINTER_PEAK_START + WINTER_PEAK_STEP * round_number)
    return demand * SUMMER_PEAK, demand * winter


def season_supply(state, capacity):
    """(summer, winter) output, starting from the round's all-year output."""
    out = []
    for index in range(2):
        change = sum(state.plant_counts[t] * PLANT_CAPACITY[t] * (SEASON_FACTORS[t][index] - 1) for t in GENERATION_TYPES)
        renewable = sum(state.plant_counts[t] * PLANT_CAPACITY[t] * SEASON_FACTORS[t][index] for t in ("solar", "wind"))
        battery = min(state.battery_capacity() * BATTERY_SHARE[index], renewable)
        out.append(max(0.0, capacity + change) + battery)
    return out[0], out[1]


def season_result(state, capacity, demand, round_number):
    """{"summer": [supply, peak], "winter": [supply, peak]} for one round."""
    supply, peaks = season_supply(state, capacity), season_peaks(demand, round_number)
    return {season: [round(supply[i], 2), round(peaks[i], 2)] for i, season in enumerate(SEASONS)}


def both_met(result):
    return all(supply >= peak for supply, peak in result.values())


@revenue_multiplier
def seasonal_revenue(state, capacity, demand):
    """Sales follow the share of each peak that is met (with a small bonus for meeting both)."""
    if not seasons_active(state) or capacity <= 0 or demand <= 0:
        return 1.0
    result = season_result(state, capacity, demand, state.round_number)
    share = sum(min(1.0, supply / peak) for supply, peak in result.values()) / 2
    if both_met(result):
        share *= 1 + BOTH_PEAKS_BONUS
    return share / min(1.0, capacity / demand)


@round_end_hook
def season_round_over(state, info):
    if not seasons_active(state):
        return
    state.season_last = season_result(state, info["capacity"], info["demand"], info["round"])
    state.seasons_met += int(both_met(state.season_last))
