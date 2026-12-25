"""Plant works (engine only, no page code): repowering coal (R4-GR-6). A GridState mixin plus its saved fields.
None of it is sold in campaign levels, challenges or the daily grid, and replay codes and the shadow grid leave it out."""

from grid_rules import EMISSIONS_FACTOR, PLANT_CAPACITY
from grid_savecheck import is_name
from grid_state_features import (
    after_retire_hook, capacity_adjuster, clean_bool, clean_int, clean_text, feature_field, note_money, round_end_hook,
)

# R4-GR-11 legacy costs (opt-in). type: (what is left behind, funds a round, for how many rounds) - game numbers
LEGACY = {
    "coal": ("Coal ash ponds to drain and cap", 3, 5),
    "gas": ("Pipes to make safe and the site to clear", 1, 3),
    "nuclear": ("Used fuel to store and a reactor to take apart", 5, 8),
    "solar": ("Old panels to take back and recycle", 1, 2),
    "wind": ("Blades to cut up and foundations to clear", 1, 2),
    "hydro": ("Silt to move and the river bank to restore", 2, 4),
    "battery": ("Spent cells to recycle safely", 1, 2),
}
LEGACY_MAX = 200

# R4-GR-7 carbon capture retrofit. All three numbers are this game's own.
CCS_FEE = {"coal": 45, "gas": 35}
CCS_EMISSIONS_CUT = 0.8
CCS_OUTPUT_PENALTY = 0.2
CCS_UPKEEP = 2

# target: (fee, what it becomes)
REPOWER_FEE = {"gas": 30, "biomass": 40}
BIOMASS_CAPACITY = PLANT_CAPACITY["coal"]
BIOMASS_EMISSIONS = 0.75  # per unit of capacity per round: a game number, half of this game's gas
BIOMASS_UPKEEP = 2  # fuel, funds per unit per round
BIOMASS_REFUND = 15
WORKS_MAX = 200

def _clean_ccs(raw):
    number = clean_int(0, WORKS_MAX)
    raw = raw if isinstance(raw, dict) else {}
    return {t: number(raw.get(t, 0)) for t in CCS_FEE}


feature_field("ccs_units", lambda: {t: 0 for t in CCS_FEE}, _clean_ccs)
# R4-GR-8 community solar: small rooftop sets whose capacity trickles in.
COMMUNITY_SET_COST = 20
COMMUNITY_SET_CAPACITY = 2
COMMUNITY_PER_ROUND = 4  # capacity that can come online in one round
COMMUNITY_MAX_SETS = 100

feature_field("community_sets", lambda: 0, clean_int(0, COMMUNITY_MAX_SETS))
feature_field("community_online", lambda: 0, clean_int(0, COMMUNITY_MAX_SETS * COMMUNITY_SET_CAPACITY))
feature_field("biomass_units", lambda: 0, clean_int(0, WORKS_MAX))
feature_field("works_message", lambda: "", clean_text(240))


class GridStateWorks:
    """Plant works methods for GridState (mixed in by grid_state.py)."""

    def works_blocker(self):
        """Why no plant work can be done right now ("" = it can, funds aside)."""
        if self.scenario == "moon_base":
            return "Plant works are not offered on the Moon base."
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

    def ccs_fitted(self, plant_type):
        """Standing units of this fossil type that have capture fitted (never more than are standing)."""
        return min(self.ccs_units[plant_type], self.plant_counts[plant_type])

    def retrofit_capture(self, plant_type):
        fee = CCS_FEE.get(plant_type)
        if fee is None or self.works_blocker() or self.funds < fee:
            return False
        if self.ccs_fitted(plant_type) >= self.plant_counts[plant_type]:
            return False
        self.funds -= fee
        self.lifetime_build_spend += fee
        self.undo_record = None
        self.ccs_units = {**self.ccs_units, plant_type: self.ccs_fitted(plant_type) + 1}
        return True

    def buy_community_solar(self):
        if self.works_blocker() or self.funds < COMMUNITY_SET_COST or self.community_sets >= COMMUNITY_MAX_SETS:
            return False
        self.funds -= COMMUNITY_SET_COST
        self.lifetime_build_spend += COMMUNITY_SET_COST
        self.undo_record = None
        self.community_sets += 1
        self.renewable_unlocked = True
        return True

    def community_waiting(self):
        """Capacity bought but not yet online."""
        return max(0, self.community_sets * COMMUNITY_SET_CAPACITY - self.community_online)

    def works_capacity(self):
        return self.biomass_units * BIOMASS_CAPACITY + self.community_online

    def works_emissions(self):
        captured = sum(self.ccs_fitted(t) * PLANT_CAPACITY[t] * EMISSIONS_FACTOR[t] for t in CCS_FEE) * CCS_EMISSIONS_CUT
        return self.biomass_units * BIOMASS_CAPACITY * BIOMASS_EMISSIONS - captured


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


@capacity_adjuster
def capture_energy(state, capacity):
    """Capture equipment uses part of the plant's own output."""
    return capacity - sum(state.ccs_fitted(t) * PLANT_CAPACITY[t] for t in CCS_FEE) * CCS_OUTPUT_PENALTY


@after_retire_hook
def capture_leaves_with_the_plant(state, plant_type):
    if plant_type in CCS_FEE and state.ccs_units[plant_type] > state.plant_counts[plant_type]:
        state.ccs_units = {**state.ccs_units, plant_type: state.plant_counts[plant_type]}


@round_end_hook
def capture_running_cost(state, info):
    state.ccs_units = {t: state.ccs_fitted(t) for t in CCS_FEE}  # a damaged or broken plant takes its capture with it
    pay_upkeep(state, sum(state.ccs_units.values()) * CCS_UPKEEP, "Carbon capture running costs: {:.0f} funds last round.")


@round_end_hook
def community_solar_arrives(state, info):
    state.community_online += min(state.community_waiting(), COMMUNITY_PER_ROUND)


def _clean_legacy(raw):
    out = []
    for entry in raw if isinstance(raw, list) else []:
        if isinstance(entry, dict) and is_name(entry.get("plant"), LEGACY):
            left = clean_int(0, LEGACY[entry["plant"]][2])(entry.get("left"))
            if left:
                out.append({"plant": entry["plant"], "left": left})
    return out[:LEGACY_MAX]


feature_field("legacy_on", lambda: False, clean_bool)
feature_field("legacy_lines", list, _clean_legacy)


@after_retire_hook
def leave_a_legacy(state, plant_type):
    if state.legacy_on and plant_type in LEGACY and len(state.legacy_lines) < LEGACY_MAX:
        state.legacy_lines = state.legacy_lines + [{"plant": plant_type, "left": LEGACY[plant_type][2]}]


@round_end_hook
def pay_legacy(state, info):
    if not state.legacy_lines:
        return
    due = sum(LEGACY[line["plant"]][1] for line in state.legacy_lines)
    state.legacy_lines = [
        {"plant": line["plant"], "left": line["left"] - 1} for line in state.legacy_lines if line["left"] > 1
    ]
    pay_upkeep(state, due, "Legacy clean-up of retired plants: {:.0f} funds last round.")
