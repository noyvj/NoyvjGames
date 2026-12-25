"""R4-PL-5: Circular City missions. Each is played on its own small chain held here, so the chain in the game, its
save and its records are never touched. The districts built are kept by loop_more.py."""

from loop_crewrules import CITY, CITY_CYCLES, city_goal_lines
from loop_model import ChainState
from loop_rules import CIRCULARITY_INVESTMENTS

_NAMES = {"trade": "Local Trade Link", "regional": "Regional Partner", "overseas": "Overseas Consortium"}
_run = {}  # {"index", "chain"} while a mission is under way


def start(index):
    if not 0 <= index < len(CITY):
        return False
    chain = ChainState()
    chain.funds = float(CITY[index][2])
    _run.clear()
    _run.update({"index": index, "chain": chain})
    return True


def leave():
    _run.clear()


def _over(chain):
    return chain.cycle_number > CITY_CYCLES


def buy(kind):
    if not _run or _over(_run["chain"]) or kind not in CITY[_run["index"]][3]:
        return False
    return bool(_run["chain"].invest_many(kind, 1))


def _goals():
    chain = _run["chain"]
    share = int(chain.circular_fraction_log[-1] * 100) if _over(chain) else int(chain.circular_fraction_this_cycle() * 100)
    return city_goal_lines(CITY[_run["index"]][4], share, int(round(chain.total_extracted)), int(chain.funds))


def advance():
    """Runs one cycle; returns "won", "short" or "on" (None when no mission is running or it is over)."""
    if not _run or _over(_run["chain"]):
        return None
    _run["chain"].advance_cycle()
    if not _over(_run["chain"]):
        return "on"
    return "won" if all(met for _words, met in _goals()) else "short"


def index():
    return _run.get("index")


def view():
    """The mission under way, for the panel, or None."""
    if not _run:
        return None
    chain = _run["chain"]
    name, story, _funds, kinds, _goal = CITY[_run["index"]]
    lines = _goals()
    return {
        "name": name, "story": story, "cycle": min(chain.cycle_number, CITY_CYCLES), "of": CITY_CYCLES,
        "over": _over(chain), "won": _over(chain) and all(met for _w, met in lines),
        "funds": int(chain.funds), "share": int(chain.circular_fraction_this_cycle() * 100),
        "extracted": int(round(chain.total_extracted)),
        "goals": [{"words": words, "met": met} for words, met in lines],
        "buys": [{
            "kind": kind, "name": CIRCULARITY_INVESTMENTS[kind]["label"] if kind in CIRCULARITY_INVESTMENTS else _NAMES[kind],
            "cost": int(chain.unit_cost(kind)), "gives": chain.supply_per_unit(kind) if kind in CIRCULARITY_INVESTMENTS else None,
            "owned": chain.circularity_investment.get(kind, None) if kind in CIRCULARITY_INVESTMENTS
            else {"trade": chain.trade_link_investment, "regional": chain.regional_trade_investment,
                  "overseas": chain.overseas_trade_investment}[kind],
            "can": not _over(chain) and chain.funds >= chain.unit_cost(kind),
        } for kind in kinds],
    }
