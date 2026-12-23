"""Handcrafted puzzle campaign (GC-12): twelve short levels with a fixed start and a goal, rated one to three stars.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

A level is a calm planning puzzle: the start (funds, demand, the plants already standing, which plant types are not allowed) is
fixed, there are no random disruptions, breakdowns or grants, and the goal is checked after every round:
  cover      the capacity covers the demand,
  clean      it covers the demand and at least this share of capacity is not fossil,
  renewable  it covers the demand and at least this share is solar, wind or hydro.
One star for reaching the goal inside the level's rounds, two when you did it by par_rounds, three when you also stayed
within par_spend (funds spent on building and maintenance). Par comes from a search over build plans (the plans are the
tests in tests/test_campaign.py), so every star is reachable by thinking, never by luck. Missing a goal costs nothing: the level
just ends and you can start it again. A level can only be chosen before the first build, like the starting scenario.
Your best stars per level are kept in the career (`career["campaign"]`, written only once a level is won).
No page code here (see grid_features_ui.py and grid_campaign_ui.py).
"""

from grid_rules import PLANT_CAPACITY, PLANT_LABEL, RENEWABLE_TYPES
from grid_state_features import (
    build_blocker, clean_bool, clean_choice, clean_int, clean_text, feature_field, round_end_hook,
)

# id, name, blurb, funds, demand, standing plants, rounds, goal (kind, share), banned plant types, options, par_rounds, par_spend
_LEVELS = (
    ("first_light", "First light", "Keep the lights on.", 300, 100, {}, 6, ("cover", 0), (), (), 2, 270),
    ("island", "Island grid", "A small island, no room for a reactor.", 300, 80, {}, 6, ("clean", 0.8), ("nuclear",), (), 3, 380),
    ("coal_town", "Coal town", "Five coal plants, and a goal to get cleaner.", 250, 120, {"coal": 5}, 8, ("clean", 0.6), ("nuclear",), (), 4, 620),
    ("gas_bridge", "Gas bridge", "Six gas plants and a wind-only road to 50% renewable.", 300, 150, {"gas": 6}, 8, ("renewable", 0.5), ("nuclear", "hydro"), (), 3, 520),
    ("hydro_valley", "Hydro valley", "Rivers, no gas, and a high renewable bar.", 350, 140, {"coal": 3}, 8, ("renewable", 0.7), ("nuclear", "gas"), (), 3, 620),
    ("sunny_roofs", "Sunny roofs", "Only wind and solar for the new capacity.", 300, 100, {}, 10, ("renewable", 0.7), ("nuclear", "hydro"), (), 4, 620),
    ("nuclear_comeback", "Nuclear comeback", "Only fossil and nuclear are allowed on this site.", 400, 180, {"coal": 4}, 8, ("clean", 0.8), ("wind", "solar", "hydro"), (), 4, 880),
    ("windy_coast", "Windy coast", "Wind is the whole plan.", 300, 120, {"gas": 2}, 10, ("renewable", 0.6), ("nuclear", "hydro", "solar"), (), 4, 610),
    ("old_guard", "Old guard", "Two coal and two gas plants already running.", 350, 120, {"coal": 2, "gas": 2}, 10, ("clean", 0.5), ("nuclear",), (), 2, 330),
    ("steep_climb", "Steep climb", "Demand grows half as fast again.", 350, 120, {}, 10, ("clean", 0.8), ("nuclear",), ("steeper",), 4, 670),
    ("weather_watch", "Weather watch", "Renewable output swings with the weather.", 400, 130, {}, 10, ("renewable", 0.7), ("nuclear",), ("weather",), 3, 560),
    ("net_zero_grid", "Net-zero grid", "Four coal plants and a 90% clean goal.", 500, 200, {"coal": 4}, 12, ("clean", 0.9), (), (), 5, 1690),
)
CAMPAIGN_LEVELS = {
    row[0]: {
        "id": row[0], "name": row[1], "blurb": row[2], "funds": row[3], "demand": row[4], "plants": dict(row[5]),
        "rounds": row[6], "goal": row[7], "banned": row[8], "options": row[9], "par_rounds": row[10], "par_spend": row[11],
        "seed": "GRID-BCDFG",
    }
    for row in _LEVELS
}
CAMPAIGN_ORDER = tuple(row[0] for row in _LEVELS)
CAMPAIGN_START_AGE = 2.0

feature_field("campaign_level", lambda: "", clean_choice(CAMPAIGN_ORDER, ""))
feature_field("campaign_result", lambda: "", clean_choice(("won", "ended"), ""))
feature_field("campaign_won_round", lambda: 0, clean_int(0, 10 ** 6))
feature_field("campaign_stars", lambda: 0, clean_int(0, 3))
feature_field("campaign_spend", lambda: 0, clean_int(0, 10 ** 9))
feature_field("campaign_message", lambda: "", clean_text(240))
feature_field("campaign_banked", lambda: False, clean_bool)


def goal_text(level):
    kind, share = level["goal"]
    if kind == "cover":
        return "Cover the demand with your capacity."
    word = "not fossil" if kind == "clean" else "solar, wind or hydro"
    return f"Cover the demand, with at least {share * 100:.0f}% of capacity {word}."


def goal_met(state, level):
    capacity = state.total_capacity()
    if capacity <= 0 or capacity < state.demand:
        return False
    kind, share = level["goal"]
    if kind == "cover":
        return True
    if kind == "clean":
        return 1 - state.fossil_share() >= share
    renewable = sum(state.plant_counts[t] * PLANT_CAPACITY[t] for t in RENEWABLE_TYPES)
    return renewable / capacity >= share


def stars_for(level, won_round, spent):
    stars = 1
    if won_round <= level["par_rounds"]:
        stars = 2
        if spent <= level["par_spend"]:
            stars = 3
    return stars


class GridStateCampaign:
    """Campaign methods for GridState (mixed in by grid_state.py)."""

    def start_campaign_level(self, level_id):
        """Set up a level ('' leaves the campaign and restores the standard start). Only before the first build."""
        if level_id != "" and level_id not in CAMPAIGN_LEVELS:
            return False
        if not self.unstarted():
            return False
        self.campaign_level = ""
        self.daily_date = ""  # GC-29
        self.map_on = False  # GC-7: a level has its own fixed start
        self.campaign_result, self.campaign_won_round, self.campaign_stars = "", 0, 0
        self.campaign_spend, self.campaign_message, self.campaign_banked = 0, "", False
        self.steeper_demand_growth_enabled = False
        self.weather_variability_enabled = False
        self.apply_scenario("standard")
        if level_id == "":
            return True
        level = CAMPAIGN_LEVELS[level_id]
        self.campaign_level = level_id
        self.funds = level["funds"]
        self.demand = level["demand"]
        for plant_type, count in level["plants"].items():
            self.plant_counts[plant_type] = count
            self.plant_age[plant_type] = CAMPAIGN_START_AGE
        self.steeper_demand_growth_enabled = "steeper" in level["options"]
        self.weather_variability_enabled = "weather" in level["options"]
        self.seed = level["seed"]
        return True

    def campaign_spent(self):
        return int(round(self.lifetime_build_spend + self.lifetime_maintenance_spend))


@build_blocker
def campaign_build_blocker(state, plant_type):
    if state.campaign_level and plant_type in CAMPAIGN_LEVELS[state.campaign_level]["banned"]:
        return f"Not allowed in this level: {PLANT_LABEL[plant_type]} cannot be built here."
    return ""


@round_end_hook
def campaign_after_round(state, info):
    if not state.campaign_level or state.campaign_result:
        return
    level = CAMPAIGN_LEVELS[state.campaign_level]
    played = info["round"]
    if goal_met(state, level):
        spent = state.campaign_spent()
        stars = stars_for(level, played, spent)
        state.campaign_result, state.campaign_won_round, state.campaign_stars, state.campaign_spend = "won", played, stars, spent
        state.campaign_message = (
            f"Goal reached in round {played} (par {level['par_rounds']}), spending {spent} (par {level['par_spend']}): "
            f"{'★' * stars}{'☆' * (3 - stars)}."
        )
    elif played >= level["rounds"]:
        state.campaign_result = "ended"
        state.campaign_message = f"The level ended after {level['rounds']} rounds without reaching the goal. Nothing is lost: start it again."
