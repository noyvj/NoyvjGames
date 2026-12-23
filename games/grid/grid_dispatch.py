"""Daily dispatch (GC-3, answers La38): an optional merit-order puzzle each round, off until the player turns it on.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

The player taps the kinds of plant standing into a queue, cheapest to run first and the battery last (kept for the evening
peak). A correct queue earns full revenue; any other complete queue loses up to DISPATCH_MAX_PENALTY of that round's
revenue, in proportion to the pairs in the wrong order. No queue, a part queue or Skip changes nothing. Carbon pricing makes
coal dearer to run than gas, so the right order changes with it. No page code here (see grid_dispatch_ui.py).
"""

from grid_rules import GENERATION_TYPES
from grid_newplants import NEW_PLANT_ORDER
from grid_state_features import (
    clean_bool, clean_int, clean_text, feature_field, revenue_multiplier, round_end_hook, round_start_hook,
)

DISPATCH_MAX_PENALTY = 0.10
# Running cost per unit of power (equal costs may go in either order). The battery is held back for the peak.
DISPATCH_COSTS = {
    "solar": 0, "wind": 0, "offshore_wind": 0, "hydro": 1, "geothermal": 1, "nuclear": 2, "smr": 2,
    "coal": 3, "gas": 4, "gas_capture": 5, "green_hydrogen": 6, "battery": 7,
}
DISPATCH_CARBON_COAL_COST = 5  # coal's running cost while carbon pricing is on (gas stays at 4)


def _clean_order(raw):
    if not isinstance(raw, list):
        return []
    out = []
    for key in raw[:len(DISPATCH_COSTS)]:
        if isinstance(key, str) and key in DISPATCH_COSTS and key not in out:
            out.append(key)
    return out


feature_field("dispatch_on", lambda: False, clean_bool)
feature_field("dispatch_round", lambda: 0, clean_int(0, 10 ** 6))
feature_field("dispatch_order", list, _clean_order)
feature_field("dispatch_last", list, _clean_order)  # the last queue that was played, for "Same as last time"
feature_field("dispatch_solved", lambda: 0, clean_int(0, 10 ** 6))
feature_field("dispatch_message", lambda: "", clean_text(240))


def dispatch_penalty(order, costs):
    """The share of revenue a complete queue loses: wrong pairs over comparable pairs, times the maximum."""
    wrong = total = 0
    for i, first in enumerate(order):
        for second in order[i + 1:]:
            if costs[first] != costs[second]:
                total += 1
                wrong += costs[first] > costs[second]
    return DISPATCH_MAX_PENALTY * wrong / total if total else 0.0


class GridStateDispatch:
    """Daily-dispatch methods for GridState (mixed in by grid_state.py)."""

    _dispatch_played = None  # this round's (order, penalty), set while the round is worked out; never saved

    def dispatch_keys(self):
        """The kinds of plant standing now, in the page's usual order (not the answer's order)."""
        keys = [t for t in GENERATION_TYPES if self.plant_counts[t] > 0]
        keys += [t for t in NEW_PLANT_ORDER if self.new_plants[t] > 0]
        if self.plant_counts["battery"] > 0:
            keys.append("battery")
        return keys

    def dispatch_cost(self, key):
        if key == "coal" and self.active_policy and self.active_policy["type"] == "carbon_pricing":
            return DISPATCH_CARBON_COAL_COST
        return DISPATCH_COSTS[key]

    def dispatch_queue(self):
        """This round's queue (an older round's queue no longer counts), without plants that are gone."""
        if self.dispatch_round != self.round_number:
            return []
        standing = self.dispatch_keys()
        return [key for key in self.dispatch_order if key in standing]

    def dispatch_skipped(self):
        return self.dispatch_round == self.round_number and not self.dispatch_order

    def dispatch_complete(self):
        standing = self.dispatch_keys()
        return bool(standing) and len(self.dispatch_queue()) == len(standing)

    def dispatch_loss(self):
        """What the queue as it stands would cost, or None while it is not complete."""
        if not self.dispatch_on or not self.dispatch_complete():
            return None
        order = self.dispatch_queue()
        return dispatch_penalty(order, {key: self.dispatch_cost(key) for key in order})

    def toggle_dispatch(self):
        self.dispatch_on = not self.dispatch_on
        return self.dispatch_on

    def _set_queue(self, order):
        self.dispatch_round = self.round_number
        self.dispatch_order = order

    def dispatch_add(self, key):
        if not self.dispatch_on or key not in self.dispatch_keys() or key in self.dispatch_queue():
            return False
        self._set_queue(self.dispatch_queue() + [key])
        return True

    def dispatch_undo(self):
        order = self.dispatch_queue()
        if not order:
            return False
        self._set_queue(order[:-1])
        if not self.dispatch_order:
            self.dispatch_round = 0  # an emptied queue is a fresh start, not a skip
        return True

    def dispatch_clear(self):
        self.dispatch_round, self.dispatch_order = 0, []
        return True

    def dispatch_skip(self):
        if not self.dispatch_on:
            return False
        self._set_queue([])
        return True

    def dispatch_repeat(self):
        """Put the last played queue back (plants that are gone drop out; new ones still need placing)."""
        order = [key for key in self.dispatch_last if key in self.dispatch_keys()]
        if not self.dispatch_on or not order:
            return False
        self._set_queue(order)
        return True


@round_start_hook
def dispatch_before_round(state):
    loss = state.dispatch_loss()
    state._dispatch_played = None if loss is None else (state.dispatch_queue(), loss)


@revenue_multiplier
def dispatch_revenue(state, capacity, demand):
    played = state._dispatch_played
    return 1.0 - played[1] if played else 1.0


@round_end_hook
def dispatch_after_round(state, info):
    played, state._dispatch_played = state._dispatch_played, None
    if not played:
        return
    order, loss = played
    state.dispatch_last = list(order)
    if loss:
        state.dispatch_message = f"Dispatch for round {info['round']}: out of order, {loss * 100:.0f}% of the revenue was lost."
    else:
        state.dispatch_solved += 1
        state.dispatch_message = f"Dispatch for round {info['round']}: cheapest first, full revenue."
