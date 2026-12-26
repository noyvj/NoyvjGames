"""What orders-ui.js (chart cards, Desktop and phone tools) asks Python: one JSON snapshot and one action call."""

import json

import trade_runstate as runstate
from trade_blackout import blackout_has
from trade_captains import CAPTAINS
from trade_colony import _system_label_for_colony, active_colony_ids, colony_needing, colony_states
from trade_mapdraw import NODE_POSITIONS, colony_map_label, route_edges
from trade_mapview import render_map
from trade_market import current_sell_price, good_profit_total, price_history, stockpile
from trade_orders import (
    best_destination, can_order, income_per_minute, lane_value, most_valuable_idle, next_destination, route_totals,
    send_all_idle, send_ship, trip_estimate, trip_log,
)
from trade_renderer import render
from trade_research import max_automated_ships
from trade_rules import ALL_COLONIES, GOOD_LABEL, SELL_PRICE
from trade_ships import automated_ship_count, rename_ship, reset_ship_name, ships


def _colony(colony_id):
    colony, state = ALL_COLONIES[colony_id], colony_states[colony_id]
    needs = [{"good": GOOD_LABEL[colony["needs"]], "pct": round(state.need_satisfaction * 100)}]
    if state.is_developed():
        needs.append({"good": GOOD_LABEL[state.secondary_need()], "pct": round(state.secondary_need_satisfaction * 100)})
    held = [colony["produces"], colony["needs"]] + ([state.secondary_need()] if state.is_developed() else [])
    return {
        "id": colony_id, "name": colony["name"], "label": colony_map_label(colony_id),
        "produces": GOOD_LABEL[colony["produces"]], "needs": needs, "developed": state.is_developed(),
        "output": round(state.output_multiplier(), 2), "demanding": state.has_demand(),
        "delivered": round(state.cumulative_delivered),
        "stockpile": [
            {"good": GOOD_LABEL[g], "units": stockpile.get(g, 0),
             "price": current_sell_price(g) if blackout_has("feed") else None}
            for g in held
        ],
    }


def _ship(ship):
    return {
        "id": ship.id, "name": ship.name, "purchased": ship.purchased, "automated": ship.automated,
        "location": ship.location, "origin": ship.origin, "destination": ship.destination,
        "expedition": ship.on_expedition, "canOrder": can_order(ship), "loaded": ship.loaded,
        "cargo": GOOD_LABEL.get(ship.cargo_good), "qty": ship.cargo_qty, "ticks": ship.transit_ticks_remaining,
        "captain": CAPTAINS[ship.captain]["name"] if ship.captain else None,
        "lastRoute": sorted(ship.route_key) if ship.route_key else None, "roundTrips": ship.round_trips,
        "earned": ship.total_earned, "units": ship.units_moved, "owned": ship.ticks_owned,
        "unitsByGood": {GOOD_LABEL[g]: n for g, n in ship.units_by_good.items()},
        "trips": [dict(t, good=GOOD_LABEL[t["good"]]) for t in trip_log.get(ship.id, [])],
    }


def _market():
    lit = blackout_has("feed")
    rows = []
    active = active_colony_ids()
    for good, base in SELL_PRICE.items():
        if not any(ALL_COLONIES[c]["produces"] == good for c in active):
            continue
        rows.append({
            "key": good, "good": GOOD_LABEL[good], "base": base,
            "price": current_sell_price(good) if lit else None, "earned": good_profit_total.get(good, 0),
            "history": [round(m * base, 2) for m in price_history.get(good, [])] if lit else [],
        })
    return rows


def _browser_choices(raw):
    """Assigned routes or priorities as kept in this browser (te-* keys), dropping anything that is not a route or a word."""
    if not isinstance(raw, dict):
        return {}
    return {
        ship_id: value for ship_id, value in raw.items()
        if isinstance(value, str) or (isinstance(value, list) and all(isinstance(c, str) for c in value))
    }


def te_snapshot(extra_json="{}"):
    """Everything the page tools need, as JSON. `extra_json` carries this browser's assigned routes and priorities."""
    extra = json.loads(extra_json)
    assigned, priority = _browser_choices(extra.get("assigned")), _browser_choices(extra.get("priority"))
    active = active_colony_ids()
    colonies = [_colony(c) for c in active if c in colony_states]
    worst = min(colonies, key=lambda c: c["needs"][0]["pct"]) if colonies else None
    best = most_valuable_idle(assigned, priority)
    idle = None
    if best is not None:
        ship, destination, estimate = best
        idle = {"ship": ship.id, "name": ship.name, "from": ship.location, "to": destination, **estimate}
    return json.dumps({
        "colonies": colonies,
        "ships": [_ship(s) for s in ships.values() if s.purchased],
        "lanes": [{"from": a, "to": b, "value": lane_value(a, b)} for a, b in route_edges()],
        "totals": [{"from": a, "to": b, **row} for (a, b), row in route_totals.items()],
        "profit": runstate.total_profit, "perMinute": income_per_minute(),
        "slotsUsed": automated_ship_count(), "slotsMax": max_automated_ships(),
        "nextNeed": None if worst is None else {
            "colony": worst["name"], "good": worst["needs"][0]["good"], "pct": worst["needs"][0]["pct"],
        },
        "idle": idle, "market": _market(), "chainActive": runstate.chain_active is not None,
    })


def galaxy_data():
    """R4-PE-6: what galaxy3d.js draws. Read only."""
    return {
        "colonies": [
            {"id": c, "label": colony_map_label(c), "x": NODE_POSITIONS[c][0], "y": NODE_POSITIONS[c][1],
             "system": _system_label_for_colony(c), "developed": colony_states[c].is_developed()}
            for c in active_colony_ids() if c in colony_states
        ],
        "lanes": [[a, b] for a, b in route_edges()],
        "ships": [
            {"from": s.origin, "to": s.destination,
             "t": round(1 - s.transit_ticks_remaining / s.transit_total_ticks, 3) if s.transit_total_ticks else 0}
            for s in ships.values() if s.purchased and s.in_transit
        ],
    }


def te_do(action, args_json="{}"):
    """One order from the page. Returns JSON; anything that changed the game redraws the page."""
    args = json.loads(args_json)
    if action == "galaxy":
        return json.dumps(galaxy_data())
    if action == "redraw":
        render_map()
        return "null"
    if action == "estimate":
        ship = ships[args.get("ship") or "1"]
        origin, destination = args["from"], args["to"]
        if origin not in active_colony_ids() or destination not in active_colony_ids():
            return "null"
        estimate = trip_estimate(ship, origin, destination)
        estimate["needer"] = colony_needing(ALL_COLONIES[origin]["produces"])
        return json.dumps(estimate)
    if action == "next":
        ship = ships[args["ship"]]
        if not ship.docked:
            return "null"
        destination, why = next_destination(ship, _browser_choices({ship.id: args.get("assigned")}).get(ship.id))
        return json.dumps({"to": destination or best_destination(ship), "why": why})
    result = None
    if action == "send":
        result = send_ship(args["ship"], args["to"])
    elif action == "send_many":
        result = [order for order in (send_ship(i, args["to"]) for i in args["ships"]) if order]
    elif action == "send_all":
        sent, skipped = send_all_idle(_browser_choices(args.get("assigned")), _browser_choices(args.get("priority")))
        result = {"sent": sent, "skipped": skipped}
    elif action == "rename":
        result = rename_ship(args["ship"], args["name"])
    elif action == "reset_name":
        result = reset_ship_name(args["ship"])
    render()
    return json.dumps(result)
