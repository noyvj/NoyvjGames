"""New plant types (GC-5): offshore wind, geothermal, small modular nuclear, gas with capture and green hydrogen, each
unlocked by a node in the career upgrade tree's "New technology" branch and each with one quirk of its own.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

They live beside the seven ordinary types (`new_plants`, not `plant_counts`), so a run that builds none plays exactly as
before. They add to capacity, the fossil share and emissions; they never wear out but each pays a small running cost every
round; they are not sold in campaign levels or challenges, and the shadow grid and replay codes leave them out. No page code
here (see grid_newplants_ui.py).
"""

from grid_rules import (
    CARBON_PRICING_FOSSIL_COST_MULTIPLIER, GRANT_CLEAN_SURCHARGE, REFUND_FRACTION, RENEWABLE_COST_DECAY,
    RENEWABLE_SUBSIDY_COST_MULTIPLIER,
)
from grid_state_features import capacity_adjuster, clean_int, clean_text, feature_field, note_money, round_end_hook

NEW_PLANT_MAX = 200
NEW_PLANT_MIN_COST_MULTIPLIER = 0.4
GEOTHERMAL_SITES = 3
SMR_LEARNING_STEP = 0.08
SMR_MIN_COST_MULTIPLIER = 0.7
OFFSHORE_WEATHER_SWING = 0.35
HYDROGEN_RENEWABLE_RATIO = 0.5  # hydrogen can give at most this share of the renewable capacity on the grid

# emissions = per unit of capacity per round (plain gas is 1.5); upkeep = funds per unit per round.
NEW_PLANTS = {
    "offshore_wind": {
        "label": "Offshore wind", "perk": "tech_offshore_wind", "cost": 170, "capacity": 30, "emissions": 0.0,
        "renewable": True, "fossil": False, "upkeep": 6,
        "quirk": "Gets cheaper with every one you build, like the other renewables, but swings 35% either way with the weather.",
    },
    "geothermal": {
        "label": "Geothermal", "perk": "tech_geothermal", "cost": 180, "capacity": 30, "emissions": 0.0,
        "renewable": True, "fossil": False, "upkeep": 3,
        "quirk": f"Never changes with the weather, but there are only {GEOTHERMAL_SITES} good drilling sites.",
    },
    "smr": {
        "label": "Small modular nuclear", "perk": "tech_smr", "cost": 140, "capacity": 45, "emissions": 0.0,
        "renewable": False, "fossil": False, "upkeep": 5,
        "quirk": "Factory built: each one costs 8% less than the last (down to 70%), but gives nothing in the round you build it.",
    },
    "gas_capture": {
        "label": "Gas with capture", "perk": "tech_gas_capture", "cost": 90, "capacity": 20, "emissions": 0.3,
        "renewable": False, "fossil": True, "upkeep": 5,
        "quirk": "A fifth of a plain gas plant's emissions, but it still burns gas: it counts as fossil.",
    },
    "green_hydrogen": {
        "label": "Green hydrogen", "perk": "tech_green_hydrogen", "cost": 150, "capacity": 30, "emissions": 0.0,
        "renewable": False, "fossil": False, "upkeep": 4,
        "quirk": "Burns hydrogen made from spare renewable power, so it gives at most half of your renewable capacity.",
    },
}
NEW_PLANT_ORDER = ("offshore_wind", "geothermal", "smr", "gas_capture", "green_hydrogen")


def _zeros():
    return {t: 0 for t in NEW_PLANT_ORDER}


def _clean_counts(raw):
    number = clean_int(0, NEW_PLANT_MAX)
    out = _zeros()
    if isinstance(raw, dict):
        for plant_type in NEW_PLANT_ORDER:
            out[plant_type] = number(raw.get(plant_type, 0))
    out["geothermal"] = min(out["geothermal"], GEOTHERMAL_SITES)
    return out


feature_field("new_plants", _zeros, _clean_counts)  # standing units
feature_field("new_built", _zeros, _clean_counts)  # units ever built this run (drives the price curves)
feature_field("smr_fresh_round", lambda: 0, clean_int(0, 10 ** 6))
feature_field("smr_fresh_count", lambda: 0, clean_int(0, NEW_PLANT_MAX))
feature_field("new_plant_message", lambda: "", clean_text(240))


class GridStateNewPlants:
    """New-technology plant methods for GridState (mixed in by grid_state.py)."""

    def has_built(self):
        """True once anything at all has been built in this run (ordinary or new technology)."""
        return (any(self.cumulative_built.values()) or any(self.new_built.values())
                or getattr(self, "biomass_units", 0) > 0 or getattr(self, "community_sets", 0) > 0)

    def new_unlocked(self, plant_type):
        return NEW_PLANTS[plant_type]["perk"] in self.perks

    def _new_base_cost(self, plant_type):
        """The price before temporary policy and grant signals; a retire refunds off this one."""
        cost = NEW_PLANTS[plant_type]["cost"]
        built = self.new_built[plant_type]
        if plant_type == "offshore_wind":
            decay = self.cost_decay_override if self.cost_decay_override is not None else RENEWABLE_COST_DECAY
            return cost * max(NEW_PLANT_MIN_COST_MULTIPLIER, decay ** built)
        if plant_type == "smr":
            return cost * max(SMR_MIN_COST_MULTIPLIER, 1 - SMR_LEARNING_STEP * built)
        return cost

    def new_cost(self, plant_type):
        cost = self._new_base_cost(plant_type)
        spec = NEW_PLANTS[plant_type]
        policy = self.active_policy["type"] if self.active_policy else None
        if policy == "renewable_subsidy" and spec["renewable"]:
            cost *= RENEWABLE_SUBSIDY_COST_MULTIPLIER
        elif policy == "carbon_pricing" and spec["fossil"]:
            cost *= CARBON_PRICING_FOSSIL_COST_MULTIPLIER
        if spec["fossil"] and self.grant_effects["fossil_surcharge"] > 0:
            cost *= GRANT_CLEAN_SURCHARGE
        return cost

    def new_build_blocker(self, plant_type):
        """Why this type cannot be built right now ("" = it can, funds aside)."""
        if not self.new_unlocked(plant_type):
            return "Unlock it in the Career upgrade tree's New technology branch."
        if self.campaign_level or self.challenge:
            return "New technology is not sold in campaign levels or challenges."
        if plant_type == "geothermal" and self.new_plants[plant_type] >= GEOTHERMAL_SITES:
            return f"All {GEOTHERMAL_SITES} drilling sites are in use."
        if self.new_plants[plant_type] >= NEW_PLANT_MAX:
            return "That is as many as the grid can hold."
        return self.build_block_reason(plant_type)

    def build_new_plant(self, plant_type):
        if plant_type not in NEW_PLANTS or self.new_build_blocker(plant_type):
            return False
        cost = self.new_cost(plant_type)
        if self.funds < cost:
            return False
        self.funds -= cost
        self.lifetime_build_spend += cost
        self.undo_record = None
        self.new_plants = {**self.new_plants, plant_type: self.new_plants[plant_type] + 1}
        self.new_built = {**self.new_built, plant_type: self.new_built[plant_type] + 1}
        if plant_type == "smr":
            if self.smr_fresh_round != self.round_number:
                self.smr_fresh_round, self.smr_fresh_count = self.round_number, 0
            self.smr_fresh_count += 1
        if NEW_PLANTS[plant_type]["renewable"]:
            self.renewable_unlocked = True
        return True

    def retire_new_plant(self, plant_type):
        if plant_type not in NEW_PLANTS or self.new_plants[plant_type] <= 0:
            return False
        self.undo_record = None
        self.funds += self._new_base_cost(plant_type) * REFUND_FRACTION
        self.new_plants = {**self.new_plants, plant_type: self.new_plants[plant_type] - 1}
        if plant_type == "smr" and self.smr_fresh_round == self.round_number and self.smr_fresh_count:
            self.smr_fresh_count -= 1  # the newest unit is the one that goes
        self.features_after_retire(plant_type)
        return True

    # ---- what they add to the grid ------------------------------------------------------
    def new_nameplate(self, plant_type):
        return self.new_plants[plant_type] * NEW_PLANTS[plant_type]["capacity"]

    def hydrogen_output(self):
        """Hydrogen gives its nameplate only as far as spare renewable power can fuel it."""
        fuel = sum(self.plant_counts[t] * capacity for t, capacity in (("solar", 10), ("wind", 12), ("hydro", 40)))
        fuel += self.new_nameplate("offshore_wind") + self.new_nameplate("geothermal")
        return min(self.new_nameplate("green_hydrogen"), fuel * HYDROGEN_RENEWABLE_RATIO)

    def new_capacity(self):
        return sum(self.new_nameplate(t) for t in NEW_PLANT_ORDER if t != "green_hydrogen") + self.hydrogen_output()

    def new_renewable_capacity(self):
        return sum(self.new_nameplate(t) for t in NEW_PLANT_ORDER if NEW_PLANTS[t]["renewable"])

    def new_fossil_capacity(self):
        return sum(self.new_nameplate(t) for t in NEW_PLANT_ORDER if NEW_PLANTS[t]["fossil"])

    def new_emissions(self):
        return sum(self.new_nameplate(t) * NEW_PLANTS[t]["emissions"] for t in NEW_PLANT_ORDER)

    def new_upkeep(self):
        return sum(self.new_plants[t] * NEW_PLANTS[t]["upkeep"] for t in NEW_PLANT_ORDER)


@capacity_adjuster
def new_smr_adjust_capacity(state, capacity):
    """A small reactor built this round is still being commissioned: it gives nothing yet."""
    if state.smr_fresh_round != state.round_number:
        return capacity
    fresh = min(state.smr_fresh_count, state.new_plants["smr"])
    return capacity - fresh * NEW_PLANTS["smr"]["capacity"]


@round_end_hook
def new_plant_upkeep(state, info):
    upkeep = state.new_upkeep()
    if upkeep:
        paid = min(state.funds, upkeep)
        state.funds -= paid
        state.lifetime_maintenance_spend += paid
        note_money(state, "upkeep", paid, -1)
        state.new_plant_message = f"New technology running costs: {paid:.0f} funds last round."
