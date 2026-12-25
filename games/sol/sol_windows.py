"""R4-PS-26: transfer windows. Pick a destination from Earth and a departure day so the planets line up for a
half-orbit (Hohmann) transfer. A booked window makes the next three depot shipments lose less. Travel stays free.
Orbits are treated as circles; starting positions on day 0 are invented."""

import math

from sol_depot import shipment_hooks
from sol_ft import add_hook, clean_int, field, refuse, state, view
from sol_rules import planet_state
from sol_econ import update_resource_display

AU = {"Venus": 0.723, "Mars": 1.524, "Ceres": 2.766, "Jupiter": 5.203, "Saturn": 9.55, "Pluto": 39.48}  # stored
START_LEAD = {"Venus": 250, "Mars": 130, "Ceres": 300, "Jupiter": 40, "Saturn": 200, "Pluto": 10}  # degrees ahead of Earth
TOLERANCE = 5
EXTRA_TOLERANCE = 15
EXTRA_FUEL_IRON = 100
SHIPMENTS = 3
BOOKED_KEEP = 0.85
STEPS = (-100, -10, -1, 1, 10, 100)

live = {}  # destination -> semi-major axis (AU) read by the page this visit
_plan = {"to": "Mars", "day": 0, "extra": False}

field("window_ships", lambda: 0, clean_int(SHIPMENTS), keep=False)
add_hook("depot", "Transfer window", lambda _planet: BOOKED_KEEP / 0.70 if state["window_ships"] > 0 else 1)


def _used_shipment(_world):
    state["window_ships"] = max(0, state["window_ships"] - 1)


shipment_hooks.append(_used_shipment)


def axis(to):
    return live.get(to, AU[to])


def figures(to):
    """(years in flight, angle the target must lead by at departure, days between windows)."""
    a = axis(to)
    flight = 0.5 * math.sqrt(((1 + a) / 2) ** 3)
    period = a ** 1.5
    need = (180 - 360 * flight / period + 180) % 360 - 180
    return flight, need, 365.25 / abs(1 - 1 / period)


def lead(to, day):
    """How far ahead of Earth the destination is on that day, in degrees (-180 to 180)."""
    rate = 360 / (365.25 * axis(to) ** 1.5) - 360 / 365.25
    return (START_LEAD[to] + rate * day + 180) % 360 - 180


def gap(to, day):
    return (lead(to, day) - figures(to)[1] + 180) % 360 - 180


def _to(text):
    if text not in AU:
        return refuse("Unknown destination.")
    _plan.update(to=text, day=0)
    return ""


def _step(text):
    if text not in {str(s) for s in STEPS}:
        return refuse("Unknown step.")
    _plan["day"] = max(0, min(200_000, _plan["day"] + int(text)))
    return ""


def _fuel(_text):
    _plan["extra"] = not _plan["extra"]
    return ""


def _book(_text):
    limit = EXTRA_TOLERANCE if _plan["extra"] else TOLERANCE
    if abs(gap(_plan["to"], _plan["day"])) > limit:
        return refuse("The planets are not lined up on that day.")
    if _plan["extra"]:
        earth = planet_state["Earth"]
        if earth["resource_count"] < EXTRA_FUEL_IRON:
            return refuse(f"Extra fuel costs {EXTRA_FUEL_IRON} Iron on Earth.")
        earth["resource_count"] -= EXTRA_FUEL_IRON
        update_resource_display("Earth")
    state["window_ships"] = SHIPMENTS
    return f"Window booked: your next {SHIPMENTS} depot shipments keep {round(BOOKED_KEEP * 100)}%."


def _distances(text):
    """"Mars=1.5237;..." from the page. A value far from the stored one is ignored."""
    for part in text.split(";")[:20]:
        name, _, value = part.partition("=")
        try:
            number = float(value)
        except ValueError:
            continue
        if name in AU and abs(number - AU[name]) < AU[name] * 0.05:
            live[name] = number
    return ""


def _window_data():
    to, day = _plan["to"], _plan["day"]
    flight, need, cycle = figures(to)
    return {
        "destinations": list(AU), "to": to, "day": day, "extra": _plan["extra"], "au": round(axis(to), 3),
        "live": to in live, "flight": round(flight * 365.25), "cycle": round(cycle), "need": round(need),
        "lead": round(lead(to, day)), "gap": round(gap(to, day)),
        "limit": EXTRA_TOLERANCE if _plan["extra"] else TOLERANCE, "fuel": EXTRA_FUEL_IRON,
        "booked": state["window_ships"], "steps": list(STEPS),
    }


view("windows", _window_data, to=_to, step=_step, fuel=_fuel, book=_book, distances=_distances)
