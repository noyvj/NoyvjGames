"""R4-PS-23: the break-it lab, open after the game is finished. Push toy numbers to absurd values; every funny
breakage goes in the log. Nothing here touches the real game."""

import math

import sol_runstate as runstate
from sol_ft import clean_ids, field, refuse, state, view
from sol_rules import _prestige_available, _sandbox_active

START = {"miners": 5.0, "stock": 100.0, "price": 10.0, "ecology": 80.0}


def _ratio(a, b):
    """Division the way a careless spreadsheet does it: no errors, just nonsense."""
    if b:
        return a / b
    return math.nan if not a else math.copysign(math.inf, a)


OPERATIONS = [  # (id, button, toy changed, function of its value)
    ("boom", "Multiply", "miners", lambda v: v * 1e40),
    ("halve", "Halve", "miners", lambda v: v / 2),
    ("spend", "Overspend", "stock", lambda v: v - 1e6),
    ("square", "Square", "stock", lambda v: v * v),
    ("discount", "Discount", "price", lambda v: v - 25),
    ("divide", "Divide", "price", lambda v: _ratio(v, 0)),
    ("heal", "Overheal", "ecology", lambda v: v + 500),
    ("wither", "Wither", "ecology", lambda v: v - 500),
    ("nothing", "Nothing", "ecology", lambda v: _ratio(v - v, 0)),
]
# (id, test on the toys, what the log says)
BREAKAGES = [
    ("half", lambda t: math.isfinite(t["miners"]) and t["miners"] != int(t["miners"]),
     "You own half a miner. It is doing half a job, resentfully."),
    ("atoms", lambda t: t["miners"] > 1e80, "More miners than atoms in the observable universe. Parking is difficult."),
    ("endless", lambda t: math.isinf(t["miners"]), "Infinite miners. The last one is still queueing to clock in."),
    ("debt", lambda t: t["stock"] < 0, "Negative stock: the warehouse owes the universe some iron."),
    ("rich", lambda t: math.isinf(t["stock"]) and t["stock"] > 0, "Stock is infinite. The auditors have gone home."),
    ("paid", lambda t: math.isfinite(t["price"]) and t["price"] < 0, "The price is negative. The shop pays you to leave with a miner."),
    ("priceless", lambda t: math.isinf(t["price"]), "Something costs infinity. It had better be good."),
    ("lush", lambda t: t["ecology"] > 100, "Ecology above 100%. The plants have started on the furniture."),
    ("antilife", lambda t: t["ecology"] < 0, "Ecology below zero. The moss is now taking things back."),
    ("nan", lambda t: any(math.isnan(v) for v in t.values()),
     "Not a Number. The gauge has stopped believing in gauges."),
    ("maybe", lambda t: math.isnan(t["ecology"]) or math.isnan(t["price"]), "You asked a question the colony could not answer."),
]
BREAK_IDS = [b[0] for b in BREAKAGES]

field("breakages", list, clean_ids(BREAK_IDS))
toys = dict(START)


def lab_open():
    return bool(runstate.best_run_ticks is not None or _prestige_available() or _sandbox_active()
                or runstate.prestige_level > 0)


def _push(op_id):
    op = next((o for o in OPERATIONS if o[0] == op_id), None)
    if not lab_open() or op is None:
        return refuse("The lab opens once the whole system is terraformed.")
    toys[op[2]] = op[3](toys[op[2]])
    fresh = [(bid, words) for bid, met, words in BREAKAGES if bid not in state["breakages"] and met(toys)]
    state["breakages"].extend(bid for bid, _w in fresh)
    return " ".join(words for _b, words in fresh)


def _mend(_text):
    toys.update(START)
    return "Mended. Good as new, if new was fine."


def _show(value):
    if math.isnan(value):
        return "NaN"
    if math.isinf(value):
        return "∞" if value > 0 else "−∞"
    return f"{value:.3g}" if abs(value) >= 1e6 else f"{value:g}"


def _lab_data():
    return {
        "open": lab_open(), "toys": {k: _show(v) for k, v in toys.items()},
        "operations": [{"id": o[0], "label": o[1], "toy": o[2]} for o in OPERATIONS],
        "log": [words for bid, _m, words in BREAKAGES if bid in state["breakages"]], "total": len(BREAKAGES),
    }


view("breakit", _lab_data, push=_push, mend=_mend)
