"""GC-29 the daily grid: the UTC date's shared seed (the Z-1 helper) already fixes the disruption, aging, weather and grant
rolls; here the date also fixes the demand pace and surges. GridState mixin (no page code): saved fields, the rules of a
daily run and its score. The page side is grid_daily_ui.py; the numbers are DAILY_* in grid_rules.py."""

import seed as seed_lib

from grid_rules import (
    DAILY_BLOCK, DAILY_GROWTH_CHOICES, DAILY_ROUNDS, DAILY_SURGE_COUNT, DAILY_SURGE_FIRST, DAILY_SURGE_LAST,
    DAILY_SURGE_SIZES, DAILY_SURGE_TITLES, SEED_GAME,
)
from grid_state_features import clean_bool, clean_number, feature_field, round_end_hook

GRADES = ("A", "B", "C", "D", "F")


def daily_seed_for(date):
    """The shared seed of a "YYYY-MM-DD" date, or "" when the text is not a real date."""
    try:
        return seed_lib.daily_seed(SEED_GAME, date)
    except (TypeError, ValueError):
        return ""


def daily_plan(date):
    """What the date fixes besides the seed's rolls: {"growth": one pace per block of rounds, "surges": {round: (size,
    title)}}. The same date always gives the same plan."""
    rng = seed_lib.Rng(f"{daily_seed_for(date)}#demand")
    blocks = (DAILY_ROUNDS + DAILY_BLOCK - 1) // DAILY_BLOCK
    growth = [rng.choice(list(DAILY_GROWTH_CHOICES)) for _ in range(blocks)]
    rounds = sorted(rng.sample(list(range(DAILY_SURGE_FIRST, DAILY_SURGE_LAST + 1)), DAILY_SURGE_COUNT))
    titles = rng.sample(list(DAILY_SURGE_TITLES), DAILY_SURGE_COUNT)
    return {"growth": growth, "surges": {r: (rng.choice(list(DAILY_SURGE_SIZES)), t) for r, t in zip(rounds, titles)}}


def _clean_date(raw):
    return raw if isinstance(raw, str) and daily_seed_for(raw) else ""


def _clean_result(raw):
    if not isinstance(raw, dict):
        return {}
    score, grade = raw.get("score"), raw.get("grade")
    if type(score) is not int or not 0 <= score <= 100 or grade not in GRADES:
        return {}
    return {"score": score, "grade": grade}


feature_field("daily_date", lambda: "", _clean_date)
feature_field("daily_delivered", lambda: 0.0, clean_number(0.0, float(DAILY_ROUNDS)))  # sum of each round's clean share of demand
feature_field("daily_rounds_scored", lambda: 0.0, clean_number(0.0, float(DAILY_ROUNDS)))
feature_field("daily_mixed", lambda: False, clean_bool)  # an optional mode was used, so the score is marked
feature_field("daily_result", dict, _clean_result)


class GridStateDaily:
    def daily_active(self):
        """True while this run is the daily grid of its date (not a campaign level, not a custom start, its own seed)."""
        return (bool(self.daily_date) and not self.campaign_level and self.custom_scenario is None
                and self.seed == daily_seed_for(self.daily_date))

    def start_daily_grid(self, date):
        """Set up the date's grid: standard start, weather on, every optional mode off, no career perks. Only before the
        first build or round."""
        seed = daily_seed_for(date)
        if not seed or not self.unstarted() or self.campaign_level or self.custom_scenario is not None:
            return False
        if not self.set_seed(seed):
            return False
        self.perks = set()
        self.start_option = None
        self.steeper_demand_growth_enabled = False
        self.weather_variability_enabled = True
        self.boss_rounds_enabled = self.storm_enabled = self.market_enabled = False
        self.neighbours_on = self.dispatch_on = self.map_on = False
        self.rnd_levels = {t: 0 for t in self.rnd_levels}
        self.rnd_dead_ends = {t: 0 for t in self.rnd_dead_ends}
        self.rnd_attempts = 0
        self.apply_scenario("standard")
        self.daily_date = date
        self.daily_delivered = self.daily_rounds_scored = 0.0
        self.daily_mixed = False
        self.daily_result = {}
        return True

    def daily_growth(self, round_number):
        growth = daily_plan(self.daily_date)["growth"]
        return growth[min(len(growth) - 1, max(0, (round_number - 1) // DAILY_BLOCK))]

    def daily_surge(self, round_number):
        """The demand the date's surge adds on reaching this round (0 outside a daily grid)."""
        if not self.daily_active():
            return 0
        return daily_plan(self.daily_date)["surges"].get(round_number, (0, ""))[0]

    def daily_extras(self):
        """The optional modes now in use that the daily grid leaves off."""
        checks = (
            ("weather off", not self.weather_variability_enabled),
            ("steeper demand", self.steeper_demand_growth_enabled),
            ("another starting scenario", self.scenario != "standard"),
            ("a starting loadout", self.start_option is not None),
            ("boss rounds", self.boss_rounds_enabled),
            ("storm season", self.storm_enabled),
            ("the energy market", self.market_enabled),
            ("neighbour trading", self.neighbours_on),
            ("the regional grid", self.regional_grid_connected),
            ("the dispatch puzzle", self.dispatch_on),
            ("the siting map", self.map_on),
            ("the R&D lab", self.rnd_attempts > 0),
            ("new technology", any(self.new_built.values())),
        )
        return [label for label, used in checks if used]

    def daily_score(self):
        """0 to 100: the average share of demand met with clean power over the rounds scored so far."""
        if not self.daily_rounds_scored:
            return 0
        return int(round(100 * self.daily_delivered / self.daily_rounds_scored))


@round_end_hook
def _score_daily_round(state, info):
    if info["round"] > DAILY_ROUNDS or not state.daily_active():
        return
    met = min(1.0, info["capacity"] / info["demand"]) if info["demand"] > 0 else 1.0
    state.daily_delivered += max(0.0, met) * (1.0 - state.fossil_share())
    state.daily_rounds_scored += 1
    if state.daily_extras():
        state.daily_mixed = True
    if info["round"] == DAILY_ROUNDS:
        # Rounds that did not count (there are none in ordinary play) score 0: the divisor is always DAILY_ROUNDS.
        score = int(round(100 * state.daily_delivered / DAILY_ROUNDS))
        state.daily_result = {"score": max(0, min(100, score)), "grade": state.benchmark_grade() or "F"}
