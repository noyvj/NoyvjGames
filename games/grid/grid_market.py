"""Energy market (GC-18): with the market switched on, what a unit of met demand earns is the SPOT price, a multiplier that
random-walks a little each round (seeded, so a seed replays the same market). You can sign a supply contract that locks
today's price for four rounds and adds a 10% delivery bonus whenever you meet all of the demand, or just keep riding the
spot price. Contract or spot, the choice only moves revenue: no round ever costs you anything beyond a lower price.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

Opt-in (`market_enabled`, off by default; off means a multiplier of exactly 1). No page code here (see grid_features_ui.py).
"""

from grid_state_features import (
    clean_bool, clean_number, feature_field, revenue_multiplier, round_end_hook,
)

MARKET_MIN_PRICE = 0.6
MARKET_MAX_PRICE = 1.6
MARKET_STEP = 0.15
MARKET_PULL = 0.1  # how strongly the price is drawn back toward 1.0 each round
CONTRACT_ROUNDS = 4
CONTRACT_BONUS = 0.10
MARKET_HISTORY_MAX = 8


def _clean_contract(raw):
    if not isinstance(raw, dict):
        return None
    price = raw.get("price")
    left = raw.get("left")
    ok_price = isinstance(price, (int, float)) and not isinstance(price, bool) and MARKET_MIN_PRICE <= price <= MARKET_MAX_PRICE
    ok_left = isinstance(left, int) and not isinstance(left, bool) and 1 <= left <= CONTRACT_ROUNDS
    return {"price": float(price), "left": left} if ok_price and ok_left else None


def _clean_history(raw):
    if not isinstance(raw, list):
        return []
    out = [float(v) for v in raw if isinstance(v, (int, float)) and not isinstance(v, bool) and MARKET_MIN_PRICE <= v <= MARKET_MAX_PRICE]
    return out[-MARKET_HISTORY_MAX:]


feature_field("market_enabled", lambda: False, clean_bool)
feature_field("market_price", lambda: 1.0, clean_number(MARKET_MIN_PRICE, MARKET_MAX_PRICE))
feature_field("market_contract", lambda: None, _clean_contract)
feature_field("market_history", list, _clean_history)
feature_field("market_contract_earned", lambda: 0.0, clean_number(0.0, 10.0 ** 9))  # what contracts gained over the spot price
feature_field("market_contract_cost", lambda: 0.0, clean_number(0.0, 10.0 ** 9))  # what they gave up (both stay at or above 0)


class GridStateMarket:
    """Energy market methods for GridState (mixed in by grid_state.py)."""

    def toggle_market(self):
        self.market_enabled = not self.market_enabled
        return self.market_enabled

    def market_unit_price(self):
        """The multiplier this round's met demand earns: the locked price under a contract, else the spot price."""
        if not self.market_enabled:
            return 1.0
        return self.market_contract["price"] if self.market_contract else self.market_price

    def can_sign_contract(self):
        return self.market_enabled and self.market_contract is None

    def sign_contract(self):
        """Lock the current spot price for CONTRACT_ROUNDS rounds. False when not possible."""
        if not self.can_sign_contract():
            return False
        self.market_contract = {"price": float(self.market_price), "left": CONTRACT_ROUNDS}
        return True


@revenue_multiplier
def market_revenue_multiplier(state, capacity, demand):
    if not state.market_enabled:
        return 1.0
    factor = state.market_unit_price()
    if state.market_contract and capacity >= demand:
        factor *= 1 + CONTRACT_BONUS
    return factor


@round_end_hook
def market_after_round(state, info):
    if not state.market_enabled:
        return
    played_price = state.market_unit_price()
    if state.market_contract:
        # what the contract earned over riding the spot price this round (can be negative: that is the trade-off)
        base = min(info["capacity"], info["demand"]) * state.revenue_per_unit
        bonus = 1 + CONTRACT_BONUS if info["capacity"] >= info["demand"] else 1.0
        difference = base * (played_price * bonus - state.market_price)
        if difference >= 0:
            state.market_contract_earned += difference
        else:
            state.market_contract_cost -= difference
        state.market_contract["left"] -= 1
        if state.market_contract["left"] <= 0:
            state.market_contract = None
    history = (state.market_history + [round(state.market_price, 2)])[-MARKET_HISTORY_MAX:]
    state.market_history = history
    rng = state.stream("market", info["round"])
    step = (rng.random() * 2 - 1) * MARKET_STEP + (1.0 - state.market_price) * MARKET_PULL
    state.market_price = round(max(MARKET_MIN_PRICE, min(MARKET_MAX_PRICE, state.market_price + step)), 2)
