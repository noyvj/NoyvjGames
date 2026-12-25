"""R4-SO-6: who ships what to whom, for the trade map."""

from sol_ft import view
from sol_rules import PLANETS, TRADE_ROUTE_RESTORE_PER_SEC, planet_state
from sol_why import name_of, open_worlds


def trade_flows():
    flows = []
    for sender in PLANETS:
        for destination, routes in planet_state[sender]["trade_routes"].items():
            if routes > 0 and destination in PLANETS:
                flows.append({"from": sender, "to": destination, "routes": routes,
                              "cargo": PLANETS[sender]["resource_name"],
                              "rate": round(routes * TRADE_ROUTE_RESTORE_PER_SEC, 2)})
    return flows


def _trade_data():
    opened = open_worlds()
    return {"worlds": [{"key": p, "name": name_of(p), "open": p in opened} for p in PLANETS], "flows": trade_flows()}


view("trade", _trade_data)
