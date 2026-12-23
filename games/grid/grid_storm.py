"""Storm-prep rounds (GC-24): with Storm season switched on, a named storm is forecast three rounds ahead with its track
(which plant types lie in its path) and a damage radius (how many units of each could be hit). You can insulate the grid
for a fee, service plants (Maintain) and keep batteries to ride it out. The storm only cuts that ONE round's output from
the hit units and costs a repair bill; no plant is ever destroyed and funds never go below 0.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

Opt-in (`storm_enabled`, off by default). Which storm, track and radius come from the run's seed (`stream("storm", n)`), so a
seed replays the same storms.

The preparation step (FY-28) opens when a storm lands this round or next: up to three small optional buys, or Skip. Buying
nothing is exactly the storm as it was before. No page code here (see grid_features_ui.py).
"""

from grid_rules import PLANT_BASE_COST, PLANT_CAPACITY, PLANT_LABEL
from grid_state_features import (
    capacity_adjuster, clean_bool, clean_int, clean_text, feature_field, round_end_hook, round_start_hook,
)

STORM_FIRST_ROUND = 6
STORM_INTERVAL = 6
STORM_NOTICE_ROUNDS = 3
STORM_MAX_RADIUS = 3
STORM_FRESH_AGE = 2.0
STORM_REPAIR_FRACTION = 0.2
STORM_INSULATE_BASE = 40
STORM_INSULATE_PER_UNIT = 10
# FY-28: the preparation step. (cost, label, what it does), bought once per storm.
STORM_PREP = {
    "parts": (20, "Spare parts", "the repair bill is halved"),
    "crews": (25, "Standby crews", "one fewer unit of each type in the path is hit"),
    "backup": (15, "Rented backup", "covers 10 of the lost output"),
}
STORM_PREP_NOTICE = 1  # open when the storm is this many rounds ahead, or closer
STORM_PREP_PARTS_FRACTION = 0.5
STORM_PREP_BACKUP_OUTPUT = 10
STORM_NAMES = ("Ada", "Bram", "Cora", "Dov", "Edda", "Finn", "Gale", "Hana")
STORM_TRACKS = {
    "coastal": {"label": "a coastal gale", "types": ("wind", "solar")},
    "river": {"label": "a river flood", "types": ("hydro", "nuclear")},
    "ice": {"label": "an ice storm on the lines", "types": ("coal", "gas")},
}
STORM_TRACK_ORDER = ("coastal", "river", "ice")

feature_field("storm_enabled", lambda: False, clean_bool)
feature_field("storm_insulated_for", lambda: 0, clean_int(0, 10 ** 6))
feature_field("last_storm_message", lambda: "", clean_text(240))


def _no_prep():
    return {"round": 0, "items": []}


def _clean_prep(raw):
    if not isinstance(raw, dict) or not isinstance(raw.get("items"), list):
        return _no_prep()
    return {
        "round": clean_int(0, 10 ** 6)(raw.get("round")),
        "items": [key for key in STORM_PREP if key in raw["items"]],
    }


feature_field("storm_prep", _no_prep, _clean_prep)


def storm_for_round(state, round_number):
    """The storm that lands in round_number, or None. A dict with name, track, radius and round."""
    if round_number < STORM_FIRST_ROUND or (round_number - STORM_FIRST_ROUND) % STORM_INTERVAL != 0:
        return None
    rng = state.stream("storm", round_number)
    index = (round_number - STORM_FIRST_ROUND) // STORM_INTERVAL
    return {
        "round": round_number,
        "name": STORM_NAMES[index % len(STORM_NAMES)],
        "track": STORM_TRACK_ORDER[int(rng.random() * len(STORM_TRACK_ORDER)) % len(STORM_TRACK_ORDER)],
        "radius": 1 + int(rng.random() * STORM_MAX_RADIUS) % STORM_MAX_RADIUS,
    }


class GridStateStorm:
    """Storm methods for GridState (mixed in by grid_state.py)."""

    _storm_plan = None  # the storm being played this round and what it hits (set at the round's start, never saved)

    def storm_ahead(self):
        """The next storm inside the notice window (this round counts as 0 rounds ahead), or None."""
        if not self.storm_enabled:
            return None
        for ahead in range(STORM_NOTICE_ROUNDS + 1):
            storm = storm_for_round(self, self.round_number + ahead)
            if storm:
                return {**storm, "ahead": ahead}
        return None

    def storm_this_round(self):
        if not self.storm_enabled:
            return None
        return storm_for_round(self, self.round_number)

    def storm_hits(self, storm=None):
        """{plant type: units hit} for a storm: radius units of each type on its track, one fewer for a type whose
        units are fresh (serviced), halved (rounded down) when the grid was insulated for it."""
        storm = storm or self.storm_this_round()
        if not storm:
            return {}
        hits = {}
        for plant_type in STORM_TRACKS[storm["track"]]["types"]:
            count = self.plant_counts[plant_type]
            if count <= 0:
                continue
            units = min(count, storm["radius"])
            if self.plant_age[plant_type] < STORM_FRESH_AGE:
                units -= 1
            if self.storm_insulated_for == storm["round"]:
                units //= 2
            if "crews" in self.prep_items(storm):
                units -= 1
            if units > 0:
                hits[plant_type] = units
        return hits

    def storm_insulate_cost(self, storm=None):
        storm = storm or self.storm_ahead()
        if not storm:
            return 0
        units = sum(self.plant_counts[t] for t in STORM_TRACKS[storm["track"]]["types"])
        return STORM_INSULATE_BASE + STORM_INSULATE_PER_UNIT * units

    def can_insulate(self):
        storm = self.storm_ahead()
        return bool(storm) and self.storm_insulated_for != storm["round"] and self.funds >= self.storm_insulate_cost(storm)

    def insulate_for_storm(self):
        storm = self.storm_ahead()
        if not storm or not self.can_insulate():
            return False
        self.funds -= self.storm_insulate_cost(storm)
        self.storm_insulated_for = storm["round"]
        return True

    def toggle_storm_season(self):
        self.storm_enabled = not self.storm_enabled
        return self.storm_enabled

    def storm_lost_output(self, storm=None):
        """Output the hit units cannot give this round, after the batteries cover what they can."""
        storm = storm or self.storm_this_round()
        lost = sum(PLANT_CAPACITY[t] * n for t, n in self.storm_hits(storm).items())
        if storm and "backup" in self.prep_items(storm):
            lost -= STORM_PREP_BACKUP_OUTPUT
        return max(0.0, lost - self.battery_capacity())

    # ---- FY-28: the preparation step ----------------------------------------------------
    def prep_open(self):
        """The storm that can be prepared for now, or None."""
        storm = self.storm_ahead()
        return storm if storm and storm["ahead"] <= STORM_PREP_NOTICE else None

    def prep_items(self, storm):
        """What has been bought for this storm."""
        return self.storm_prep["items"] if storm and self.storm_prep["round"] == storm["round"] else []

    def prep_pending(self):
        """True while a storm is close and nothing has been bought or skipped for it."""
        storm = self.prep_open()
        return bool(storm) and self.storm_prep["round"] != storm["round"]

    def buy_prep(self, item):
        storm = self.prep_open()
        if not storm or item not in STORM_PREP or item in self.prep_items(storm) or self.funds < STORM_PREP[item][0]:
            return False
        self.funds -= STORM_PREP[item][0]
        self.storm_prep = {"round": storm["round"], "items": self.prep_items(storm) + [item]}
        return True

    def skip_prep(self):
        if not self.prep_pending():
            return False
        self.storm_prep = {"round": self.prep_open()["round"], "items": []}
        return True


@capacity_adjuster
def storm_adjust_capacity(state, capacity):
    return capacity - state.storm_lost_output() if state.storm_this_round() else capacity


@round_start_hook
def storm_before_round(state):
    storm = state.storm_this_round()
    state._storm_plan = {"storm": storm, "hits": state.storm_hits(storm)} if storm else None


@round_end_hook
def storm_after_round(state, info):
    plan, state._storm_plan = state._storm_plan, None
    if not plan:
        return
    storm, hits = plan["storm"], plan["hits"]
    bill = sum(PLANT_BASE_COST[t] * STORM_REPAIR_FRACTION * n for t, n in hits.items())
    if "parts" in state.prep_items(storm):
        bill *= STORM_PREP_PARTS_FRACTION
    state.funds = max(0.0, state.funds - bill)
    state.lifetime_disruption_spend += bill
    if hits:
        parts = ", ".join(f"{n} {PLANT_LABEL[t]}" for t, n in hits.items())
        state.last_storm_message = f"Storm {storm['name']} hit {parts}: output was cut for the round and repairs cost {bill:.0f}. Nothing was lost for good."
    else:
        state.last_storm_message = f"Storm {storm['name']} passed without hitting a plant. Your preparation paid off."
