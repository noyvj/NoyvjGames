"""Autopilot manager (GC-16): a priority list you set (a plant type, or "cheapest renewable", plus the funds to keep in
reserve), followed round after round by a manager you buy with career points (Automation branch of the upgrade tree).
The Autopilot button runs up to five rounds and stops at the first disruption, breakdown, policy offer or grant, exactly like
Auto-advance. The manager only builds: it never retires anything, never spends below your reserve and never changes a number.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

The first manager (`autopilot_basic`) follows 2 rules and builds one unit per rule each round whatever demand is; the smarter one
(`autopilot_smart`) follows 3, builds only as many units as the coming round needs (at most 3) and understands "cheapest
renewable". The practice sandbox has every upgrade, so it can try both. No page code here (see grid_features_ui.py).
"""

from grid_rules import PLANT_TYPES, RENEWABLE_TYPES
from grid_state_features import feature_field

AUTOPILOT_CHOICES = ("cheapest_renewable",) + tuple(PLANT_TYPES)
AUTOPILOT_RESERVES = (0, 100, 200, 400)
AUTOPILOT_MAX_RULES = 3
AUTOPILOT_MAX_BUILDS = 3
AUTOPILOT_RUN_ROUNDS = 5


def _clean_rules(raw):
    if not isinstance(raw, list):
        return []
    out = []
    for rule in raw:
        if not isinstance(rule, dict):
            continue
        plant, reserve = rule.get("plant"), rule.get("reserve")
        if plant in AUTOPILOT_CHOICES and isinstance(reserve, int) and not isinstance(reserve, bool) and reserve in AUTOPILOT_RESERVES:
            out.append({"plant": plant, "reserve": reserve})
    return out[:AUTOPILOT_MAX_RULES]


feature_field("autopilot_rules", list, _clean_rules)


class GridStateAutopilot:
    """Autopilot methods for GridState (mixed in by grid_state.py)."""

    def autopilot_slots(self):
        if "autopilot_smart" in self.perks:
            return 3
        return 2 if "autopilot_basic" in self.perks else 0

    def set_autopilot_rule(self, slot, plant, reserve):
        """Set rule number slot (0-based) to a plant choice and reserve; False when the slot is not unlocked or bad."""
        if not 0 <= slot < self.autopilot_slots() or plant not in AUTOPILOT_CHOICES or reserve not in AUTOPILOT_RESERVES:
            return False
        rules = [dict(rule) for rule in self.autopilot_rules]
        while len(rules) <= slot:
            rules.append({"plant": "cheapest_renewable" if "autopilot_smart" in self.perks else "wind", "reserve": 0})
        if plant == "cheapest_renewable" and "autopilot_smart" not in self.perks:
            return False
        rules[slot] = {"plant": plant, "reserve": reserve}
        self.autopilot_rules = rules
        return True

    def clear_autopilot_rule(self, slot):
        if not 0 <= slot < len(self.autopilot_rules):
            return False
        self.autopilot_rules = [rule for i, rule in enumerate(self.autopilot_rules) if i != slot]
        return True

    def autopilot_target(self):
        """Capacity the smarter manager aims for: next round's demand."""
        return self.demand + self.demand_growth_this_round()

    def _autopilot_pick(self, choice):
        if choice == "cheapest_renewable":
            return min(sorted(RENEWABLE_TYPES), key=self.plant_cost)
        return choice

    def autopilot_step(self):
        """Follow the rules once, in order. Returns the list of plant types built (possibly empty)."""
        slots = self.autopilot_slots()
        if slots == 0 or self.build_block_reason("coal"):
            return []
        smart = "autopilot_smart" in self.perks
        built = []
        for rule in self.autopilot_rules[:slots]:
            plant = self._autopilot_pick(rule["plant"])
            while len(built) < AUTOPILOT_MAX_BUILDS:
                if smart and self.total_capacity() >= self.autopilot_target() and plant != "battery":
                    break
                if self.funds - self.plant_cost(plant) < rule["reserve"] or self.build_block_reason(plant):
                    break
                if not self.build_plant(plant):
                    break
                built.append(plant)
                if not smart or plant == "battery":
                    break
        return built
