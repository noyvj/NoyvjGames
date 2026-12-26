"""Ship orders for the chart and the phone tools: what a trip is worth, where a ship would go next, sending one or all
idle ships, and this session's trip history. No drawing and no page access; nothing here is saved."""

import trade_runstate as runstate
from trade_blackout import blackout_has
from trade_colony import active_colony_ids, colony_needing, colony_states
from trade_effects import legacy_sale_multiplier
from trade_market import current_sell_price, diplomacy_multiplier
from trade_research import fleet_cargo_multiplier
from trade_rules import ALL_COLONIES, GOOD_LABEL
from trade_ships import colony_premium_multiplier, ships


TRIP_LOG_MAX = 8
INCOME_WINDOW_TICKS = 60
INCOME_MIN_TICKS = 10  # before this many ticks the per-minute figure is spread over ten, so it does not spike

trip_log = {}      # ship id -> list of {"from", "to", "good", "qty", "credits"}, newest last
route_totals = {}  # (origin, destination) -> {"trips", "total", "last"}
income_log = []    # credits earned on each of the last ticks


def orders_reset():
    trip_log.clear()
    route_totals.clear()
    income_log.clear()


def orders_note_trip(ship_id, origin, destination, good, qty, profit):
    """A trip that carried cargo has arrived (qty 0 = lost to a route hazard)."""
    if origin is None or destination is None:
        return
    log = trip_log.setdefault(ship_id, [])
    log.append({"from": origin, "to": destination, "good": good, "qty": qty, "credits": profit})
    del log[:-TRIP_LOG_MAX]
    row = route_totals.setdefault((origin, destination), {"trips": 0, "total": 0, "last": 0})
    row["trips"] += 1
    row["total"] += profit
    row["last"] = profit


def orders_note_income(amount):
    income_log.append(amount)
    del income_log[:-INCOME_WINDOW_TICKS]


def income_per_minute():
    if not income_log:
        return 0
    return int(round(sum(income_log) * INCOME_WINDOW_TICKS / max(len(income_log), INCOME_MIN_TICKS)))


def can_order(ship):
    """A ship you may send by hand: bought, not automated and docked (an expedition counts as away)."""
    return ship.purchased and not ship.automated and ship.docked


def carried_good(ship, origin):
    """The good this ship would take from `origin`: what it already holds there, otherwise what the colony makes."""
    if ship.loaded and ship.location == origin:
        return ship.cargo_good
    return ALL_COLONIES[origin]["produces"]


def trip_estimate(ship, origin, destination):
    """Preview of one trip. `credits` is None while Blackout hides the prices."""
    good = carried_good(ship, origin)
    qty = ship.cargo_qty if ship.loaded and ship.location == origin else ship.cargo_for(origin)
    credits = ship.proceeds_for(good, qty, destination) if blackout_has("feed") else None
    needed = ALL_COLONIES[destination]["needs"] == good
    return {"good": GOOD_LABEL[good], "qty": qty, "credits": credits, "needed": needed,
            "ticks": ship.trip_ticks_for(origin, destination)}


def lane_value(origin, destination):
    """A fleet-neutral figure for shading a route: the colony's own cargo at today's price."""
    good = ALL_COLONIES[origin]["produces"]
    if not blackout_has("feed"):
        return None
    qty = max(1, round(colony_states[origin].cargo_capacity() * fleet_cargo_multiplier()))
    return int(round(qty * current_sell_price(good) * diplomacy_multiplier() * legacy_sale_multiplier()
                     * colony_premium_multiplier(destination)))


def send_ship(ship_id, destination):
    """Load if empty and depart. Returns a short description of the order, or None if it is not possible."""
    ship = ships.get(ship_id)
    if runstate.chain_active is not None or ship is None or not can_order(ship):
        return None
    if destination == ship.location or destination not in active_colony_ids():
        return None
    origin = ship.location
    estimate = trip_estimate(ship, origin, destination)
    if not ship.loaded:
        ship.load()
    if not ship.depart(destination):
        return None
    return {"ship": ship_id, "name": ship.name, "from": origin, "to": destination, **estimate}


def next_destination(ship, assigned=None):
    """(colony, why) for the ship's next run: along its assigned route (there and back), else back along its last
    route. (None, None) if it has neither."""
    reach = set(active_colony_ids())
    here = ship.location
    if (isinstance(assigned, (list, tuple)) and len(assigned) == 2 and assigned[0] != assigned[1]
            and assigned[0] in reach and assigned[1] in reach):
        first, second = assigned
        return (second if here == first else first), "assigned route"
    if ship.route_key and here in ship.route_key:
        others = [c for c in ship.route_key if c != here and c in reach]
        if others:
            return others[0], "last route"
    return None, None


def best_destination(ship):
    """Where this ship's cargo is wanted: the colony that needs it, else the best premium among the others."""
    good = carried_good(ship, ship.location)
    needer = colony_needing(good)
    if needer and needer != ship.location:
        return needer
    others = [c for c in active_colony_ids() if c != ship.location]
    return max(others, key=colony_premium_multiplier) if others else None


def idle_ships(priority=None):
    """Manual ships waiting in dock, priority ships first."""
    rank = {"high": 0, "normal": 1, "low": 2}
    priority = priority or {}
    waiting = [s for s in ships.values() if can_order(s)]
    return sorted(waiting, key=lambda s: (rank.get(str(priority.get(s.id, "normal")), 1), s.id))


def most_valuable_idle(assigned=None, priority=None):
    """(ship, destination, estimate) for the idle ship whose next run is worth the most, or None."""
    choices = []
    for order, ship in enumerate(idle_ships(priority)):
        destination, _why = next_destination(ship, (assigned or {}).get(ship.id))
        destination = destination or best_destination(ship)
        if destination is None:
            continue
        estimate = trip_estimate(ship, ship.location, destination)
        choices.append((-(estimate["credits"] or estimate["qty"]), order, ship, destination, estimate))
    if not choices:
        return None
    _value, _order, ship, destination, estimate = min(choices, key=lambda c: (c[0], c[1]))
    return ship, destination, estimate


def send_all_idle(assigned=None, priority=None):
    """Sends every idle ship along its own route. Returns (sent, skipped) lists for the summary."""
    sent, skipped = [], []
    for ship in idle_ships(priority):
        destination, why = next_destination(ship, (assigned or {}).get(ship.id))
        if destination is None:
            skipped.append({"ship": ship.id, "name": ship.name, "at": ship.location, "reason": "has no route yet"})
            continue
        order = send_ship(ship.id, destination)
        if order is None:
            skipped.append({"ship": ship.id, "name": ship.name, "at": ship.location, "reason": "could not depart"})
        else:
            order["why"] = why
            sent.append(order)
    return sent, skipped
