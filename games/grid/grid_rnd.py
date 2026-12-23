"""R&D lab (GC-20): put funds into solar, wind or hydro research. Each try has odds of a breakthrough that permanently
speeds that plant's cost curve (each build then cuts its price a little more); a dead end refunds half the spend and raises
the next try's odds, and after four dead ends in a row the next try is certain, so no luck is ever needed.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

The lab is also a branch of the career upgrade tree (FY-26, grid_rules.py): Lab bench (cheaper tries), Research archive
(bigger refunds) and Proven methods (no dead ends at a higher price), read here from `perks`. Without them nothing changes.

Which tries succeed comes from the run's seed (`stream("rnd", attempt number)`), so a seed replays the same lab. No page code
here (see grid_features_ui.py). The effect is read by `_learning_curve_cost` in grid_state.py through `rnd_decay_bonus()`.
"""

from grid_rules import PLANT_LABEL
from grid_state_features import clean_int, feature_field, clean_text

RND_TYPES = ("solar", "wind", "hydro")
RND_BASE_COST = 80
RND_COST_PER_LEVEL = 40
RND_BASE_ODDS = 0.25
RND_ODDS_PER_DEAD_END = 0.20
RND_GUARANTEE_AFTER = 4
RND_REFUND_FRACTION = 0.5
RND_MAX_LEVEL = 3
RND_DECAY_STEP = 0.015  # each breakthrough takes this off the cost decay (0.95 -> 0.935 -> 0.92 -> 0.905)
# FY-26: the R&D lab branch of the career upgrade tree (perk ids in grid_rules.py).
LAB_BENCH_COST_MULTIPLIER = 0.75
LAB_ARCHIVE_REFUND_FRACTION = 0.75
LAB_METHODS_COST_MULTIPLIER = 1.6
LAB_PERKS = (("lab_bench", "Lab bench"), ("lab_archive", "Research archive"), ("lab_methods", "Proven methods"))


def _clean_counts(high):
    inner = clean_int(0, high)

    def clean(raw):
        if not isinstance(raw, dict):
            return {t: 0 for t in RND_TYPES}
        return {t: inner(raw.get(t)) for t in RND_TYPES}
    return clean


feature_field("rnd_levels", lambda: {t: 0 for t in RND_TYPES}, _clean_counts(RND_MAX_LEVEL))
feature_field("rnd_dead_ends", lambda: {t: 0 for t in RND_TYPES}, _clean_counts(RND_GUARANTEE_AFTER))
feature_field("rnd_attempts", lambda: 0, clean_int(0, 10 ** 6))
feature_field("rnd_message", lambda: "", clean_text(240))


class GridStateRnd:
    """R&D lab methods for GridState (mixed in by grid_state.py)."""

    def rnd_decay_bonus(self, plant_type):
        """How much faster the cost curve of this type runs (0 before any breakthrough)."""
        return RND_DECAY_STEP * self.rnd_levels.get(plant_type, 0)

    def rnd_cost(self, plant_type):
        cost = RND_BASE_COST + RND_COST_PER_LEVEL * self.rnd_levels[plant_type]
        if "lab_bench" in self.perks:
            cost *= LAB_BENCH_COST_MULTIPLIER
        if "lab_methods" in self.perks:
            cost *= LAB_METHODS_COST_MULTIPLIER
        return cost

    def rnd_refund_fraction(self):
        return LAB_ARCHIVE_REFUND_FRACTION if "lab_archive" in self.perks else RND_REFUND_FRACTION

    def rnd_odds(self, plant_type):
        """The chance the next try succeeds: 1.0 once the guarantee counter has run out."""
        dead = self.rnd_dead_ends[plant_type]
        if "lab_methods" in self.perks or dead >= RND_GUARANTEE_AFTER:
            return 1.0
        return min(1.0, RND_BASE_ODDS + RND_ODDS_PER_DEAD_END * dead)

    def rnd_tries_to_guarantee(self, plant_type):
        """Dead ends in a row it would take before the next try is certain (0 = the next try is certain)."""
        if "lab_methods" in self.perks:
            return 0
        return max(0, RND_GUARANTEE_AFTER - self.rnd_dead_ends[plant_type])

    def can_invest_rnd(self, plant_type):
        return (
            plant_type in RND_TYPES and self.rnd_levels[plant_type] < RND_MAX_LEVEL
            and self.funds >= self.rnd_cost(plant_type)
        )

    def invest_rnd(self, plant_type, roll=None):
        """Spend funds on one try. roll (0..1) is for tests; normally the run's seeded stream decides. Returns
        "breakthrough", "dead_end" or None (not possible: nothing is spent)."""
        if not self.can_invest_rnd(plant_type):
            return None
        cost = self.rnd_cost(plant_type)
        odds = self.rnd_odds(plant_type)
        self.rnd_attempts += 1
        if roll is None:
            roll = self.stream("rnd", self.rnd_attempts).random()
        label = PLANT_LABEL[plant_type]
        self.funds -= cost
        if roll < odds:
            self.rnd_levels[plant_type] += 1
            self.rnd_dead_ends[plant_type] = 0
            self.rnd_message = (
                f"Breakthrough! {label} research paid off: every {label} plant now gets cheaper a little faster, for good."
            )
            return "breakthrough"
        refund = cost * self.rnd_refund_fraction()
        self.funds += refund
        self.rnd_dead_ends[plant_type] += 1
        self.rnd_message = f"Dead end for {label}: {refund:.0f} of the {cost:.0f} came back, and the next try has better odds."
        return "dead_end"
