"""Neighbour trading (FY-27, answers La40): computer-run neighbouring grids, off until the player turns it on.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

Each round one neighbour makes one fixed, take-it-or-leave-it offer (no haggling, no luck: the offers are a fixed cycle by
round number). "Buy" offers take your spare power; "sell" offers cover your shortfall. The link between the grids carries at
most NEIGHBOUR_LINK_UNITS units. The deal is settled at the end of the round on what the grid really did, after storage and
the regional grid have had their share. No page code here (see grid_neighbours_ui.py).
"""

from grid_rules import REGIONAL_REVENUE_PER_UNIT_SHARED, REVENUE_PER_UNIT_MET
from grid_state_features import clean_bool, clean_int, clean_number, clean_text, feature_field, note_money, round_end_hook

NEIGHBOUR_LINK_UNITS = 2
NEIGHBOUR_UNIT_CAPACITY = 10
NEIGHBOUR_LINK = NEIGHBOUR_LINK_UNITS * NEIGHBOUR_UNIT_CAPACITY

# (neighbour, "buy" = they buy your spare / "sell" = they cover your shortfall, price per unit of capacity,
#  emissions per unit they sell you). Sell prices stay under REVENUE_PER_UNIT_MET (2), so an import is always worth something.
NEIGHBOUR_OFFERS = (
    ("Northvale", "buy", 1.4, 0.0),
    ("Port Ellery", "sell", 1.2, 1.5),
    ("the Highland Co-op", "buy", 1.0, 0.0),
    ("Northvale", "sell", 1.5, 1.5),
    ("Port Ellery", "buy", 1.6, 0.0),
    ("the Highland Co-op", "sell", 1.7, 0.0),
)

feature_field("neighbours_on", lambda: False, clean_bool)
feature_field("neighbour_accept_round", lambda: 0, clean_int(0, 10 ** 6))
feature_field("neighbour_deals", lambda: 0, clean_int(0, 10 ** 6))
feature_field("neighbour_earned", lambda: 0.0, clean_number())
feature_field("neighbour_paid", lambda: 0.0, clean_number())
feature_field("neighbour_message", lambda: "", clean_text(240))


def neighbour_offer(round_number):
    name, kind, price, emissions = NEIGHBOUR_OFFERS[(round_number - 1) % len(NEIGHBOUR_OFFERS)]
    return {"name": name, "kind": kind, "price": price, "emissions": emissions}


class GridStateNeighbours:
    """Neighbour-trading methods for GridState (mixed in by grid_state.py)."""

    def neighbours_allowed(self):
        return not (self.campaign_level or self.challenge)

    def set_neighbours(self, on):
        if on and not self.neighbours_allowed():
            return False
        self.neighbours_on = bool(on)
        self.neighbour_accept_round = 0
        return True

    def current_offer(self):
        return neighbour_offer(self.round_number)

    def offer_accepted(self):
        return self.neighbours_on and self.neighbour_accept_round == self.round_number

    def accept_offer(self):
        """Take this round's offer (or, pressed again, take it back)."""
        if not self.neighbours_on or not self.neighbours_allowed():
            return False
        self.neighbour_accept_round = 0 if self.offer_accepted() else self.round_number
        return True


@round_end_hook
def neighbour_settle(state, info):
    if not state.neighbours_on or state.neighbour_accept_round != info["round"] or not state.neighbours_allowed():
        return
    offer = neighbour_offer(info["round"])
    storage = state.last_arbitrage or {}
    charged = storage.get("units", 0.0) if storage.get("mode") == "charge" else 0.0
    discharged = storage.get("units", 0.0) if storage.get("mode") == "discharge" else 0.0
    shared = 0.0
    if state.regional_grid_connected and state.last_round_recap:
        shared = state.last_round_recap["regional"] / REGIONAL_REVENUE_PER_UNIT_SHARED
    state.neighbour_accept_round = 0
    if offer["kind"] == "buy":
        units = min(NEIGHBOUR_LINK, max(0.0, info["capacity"] - info["demand"] - charged - shared))
        if units <= 0:
            state.neighbour_message = f"No spare power, so nothing went to {offer['name']}."
            return
        money = units * offer["price"]
        state.funds += money
        state.neighbour_earned += money
        note_money(state, "neighbour_earned", money, 1)
        state.neighbour_message = f"Sold {units:.0f} units to {offer['name']} for {money:.0f} funds."
    else:
        units = min(NEIGHBOUR_LINK, max(0.0, info["demand"] - info["capacity"] - discharged))
        if units <= 0:
            state.neighbour_message = f"No shortfall, so nothing came from {offer['name']}."
            return
        income = units * REVENUE_PER_UNIT_MET
        cost = units * offer["price"]
        state.funds = max(0.0, state.funds + income - cost)
        state.emissions += units * offer["emissions"]
        state.neighbour_earned += income
        state.neighbour_paid += cost
        note_money(state, "neighbour_earned", income, 1)
        note_money(state, "neighbour_paid", cost, -1)
        dirty = f" It added {units * offer['emissions']:.0f} emissions." if offer["emissions"] else " It was clean power."
        state.neighbour_message = f"Bought {units:.0f} units from {offer['name']}: +{income:.0f} revenue, -{cost:.0f} paid.{dirty}"
    state.neighbour_deals += 1
