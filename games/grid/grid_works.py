"""Plant works (engine only, no page code): repowering coal (R4-GR-6). A GridState mixin plus its saved fields.
None of it is sold in campaign levels, challenges or the daily grid, and replay codes and the shadow grid leave it out."""

from grid_rules import PLANT_CAPACITY
from grid_state_features import clean_int, clean_text, feature_field, note_money, round_end_hook

# target: (fee, what it becomes)
REPOWER_FEE = {"gas": 30, "biomass": 40}
BIOMASS_CAPACITY = PLANT_CAPACITY["coal"]
BIOMASS_EMISSIONS = 0.75  # per unit of capacity per round: a game number, half of this game's gas
BIOMASS_UPKEEP = 2  # fuel, funds per unit per round
BIOMASS_REFUND = 15
WORKS_MAX = 200

feature_field("biomass_units", lambda: 0, clean_int(0, WORKS_MAX))
feature_field("works_message", lambda: "", clean_text(240))


class GridStateWorks:
    """Plant works methods for GridState (mixed in by grid_state.py)."""

    def works_blocker(self):
        """Why no plant work can be done right now ("" = it can, funds aside)."""
        if self.campaign_level or self.challenge or self.daily_active():
            return "Plant works are not offered in campaign levels, challenges or the daily grid."
        return ""

    def repower_coal(self, target):
        """Convert one standing coal plant into a gas or a biomass plant for a fee, instead of retiring it."""
        fee = REPOWER_FEE.get(target)
        if fee is None or self.works_blocker() or self.plant_counts["coal"] <= 0 or self.funds < fee:
            return False
        if target == "gas":
            self.plant_name_list("gas")
            count = self.plant_counts["gas"]
            self.plant_age["gas"] = (self.plant_age["gas"] * count + self.plant_age["coal"]) / (count + 1)
            self.plant_counts["gas"] += 1
            self.plant_name_list("gas")
        else:
            if self.biomass_units >= WORKS_MAX:
                return False
            self.biomass_units += 1
        self.plant_counts["coal"] -= 1
        self.plant_name_list("coal")
        self.funds -= fee
        self.lifetime_build_spend += fee
        self.undo_record = None
        return True

    def retire_biomass(self):
        if self.biomass_units <= 0:
            return False
        self.biomass_units -= 1
        self.funds += BIOMASS_REFUND
        self.undo_record = None
        return True

    def works_capacity(self):
        return self.biomass_units * BIOMASS_CAPACITY

    def works_emissions(self):
        return self.biomass_units * BIOMASS_CAPACITY * BIOMASS_EMISSIONS


def pay_upkeep(state, amount, text):
    """Take a running cost at the end of a round (never below 0 funds) and book it in the round recap."""
    paid = min(state.funds, amount)
    if paid <= 0:
        return
    state.funds -= paid
    state.lifetime_maintenance_spend += paid
    note_money(state, "upkeep", paid, -1)
    state.works_message = text.format(paid)


@round_end_hook
def biomass_fuel(state, info):
    pay_upkeep(state, state.biomass_units * BIOMASS_UPKEEP, "Biomass fuel: {:.0f} funds last round.")
