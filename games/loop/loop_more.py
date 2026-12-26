"""R4-PL: the state the More to do panel (more.js) reads and the actions it can take. What it keeps of its own lives in
localStorage["loop-more-v1"] on this device; the chain's numbers are only read."""

import copy
import json

import loop_city
import loop_runstate as runstate
from loop_bridge import _window
from loop_crewrules import (
    CITY, COUNTED_KEEP, CYCLES_PER_LEVEL, MAX_LEVEL, MAX_XP, ROBOTS, STATIONS, STRATEGIES, classify, clean_store,
    level_for,
)
from loop_handlers import restart_chain
from loop_renderer import render
from loop_rules import BUY_KINDS, CIRCULARITY_INVESTMENTS, EXTRACTION_COST_PER_UNIT

STORE_KEY = "loop-more-v1"
# What the panel (more.js) calls by name; boot.js copies these into the page's Python when the packs load (LZ-4).
PAGE_NAMES = (
    "more_state", "crew_assign", "station_set", "city_start", "city_leave", "city_buy", "city_advance", "pickup_note",
)


def _storage():
    return getattr(_window(), "localStorage", None)


def _load():
    try:
        raw = _storage().getItem(STORE_KEY)
        return clean_store(json.loads(str(raw)) if raw else {})
    except Exception:  # noqa: BLE001 -- storage may be blocked or hand-edited
        return clean_store({})


def _save(store):
    try:
        _storage().setItem(STORE_KEY, json.dumps(store))
    except Exception:  # noqa: BLE001 -- a nicety: losing it never breaks the game
        pass


def _answer(ok, text):
    return json.dumps({"ok": ok, "text": text})


def _credit_crew(store, chain):
    """Turns up new robots and gives the crew on duty their share of the cycles finished since last time."""
    for key, station, *_rest, needs in ROBOTS:
        if chain.circularity_investment[station] >= needs and key not in store["robots"]:
            store["robots"][key] = 0
            store["crew"].setdefault(station, key)
    cycles = chain.cycle_number - store["credited"]
    if cycles > 0:
        for station, key in store["crew"].items():
            if chain.circularity_investment[station] > 0:
                store["robots"][key] = min(MAX_XP, store["robots"].get(key, 0) + cycles)
    store["credited"] = chain.cycle_number


def _readout(chain, station):
    """The level 5 perk: what one more unit at this station is worth right now."""
    label = CIRCULARITY_INVESTMENTS[station]["label"]
    cost, each = chain.unit_cost(station), chain.supply_per_unit(station)
    text = f"{label}: {chain.circularity_investment[station]} owned. One more costs {cost:.0f} and supplies {each:g} a cycle."
    if chain.new_extraction_needed() > 0 and each > 0:
        saving = min(each, chain.new_extraction_needed()) * EXTRACTION_COST_PER_UNIT * chain.price_multiplier()
        text += f" It pays for itself in about {max(1, round(cost / saving + 0.499))} cycle(s)."
    else:
        text += " The loop is closed, so extra supply would be sold as surplus."
    return text


def _crew(store, chain):
    perks = {s for k, s, *_r in ROBOTS if level_for(store["robots"].get(k, 0)) >= MAX_LEVEL and k in store["robots"]}
    stations = []
    for station in STATIONS:
        robots = []
        for key, at, name, quirk, needs in ROBOTS:
            if at != station:
                continue
            found = key in store["robots"]
            xp = store["robots"].get(key, 0)
            robots.append({
                "id": key, "name": name, "quirk": quirk, "found": found, "needs": needs, "level": level_for(xp),
                "next": 0 if level_for(xp) >= MAX_LEVEL else CYCLES_PER_LEVEL - xp % CYCLES_PER_LEVEL,
                "on": store["crew"].get(station) == key,
            })
        stations.append({
            "id": station, "label": CIRCULARITY_INVESTMENTS[station]["label"], "robots": robots,
            "perk": _readout(chain, station) if station in perks else "",
        })
    levels = sum(level_for(xp) for xp in store["robots"].values())
    return {
        "stations": stations, "found": len(store["robots"]), "of": len(ROBOTS), "max": MAX_LEVEL,
        "percent": round(100 * levels / (len(ROBOTS) * MAX_LEVEL)),
    }


def crew_assign(key):
    store = _load()
    for robot, station, name, *_rest in ROBOTS:
        if robot == key and key in store["robots"]:
            with runstate.real_chain():
                _credit_crew(store, runstate.chain)  # what the old robot earned stays with it
            store["crew"][station] = key
            _save(store)
            return _answer(True, f"{name} is on duty.")
    return _answer(False, "That robot has not turned up yet.")


def _note_strategies(store, chain):
    """Counts each closed chain once, under every strategy it matches. Tuned (custom) chains are left out."""
    closed = chain.first_loop_closed_cycle
    if closed is None or chain.tuning or not chain.is_loop_closed():
        return
    mark = f"{runstate.chains_completed_count}:{chain.goods_category}:{closed}:{chain.first_close_extracted or 0:.1f}"
    if mark in store["counted"]:
        return
    store["counted"] = (store["counted"] + [mark])[-COUNTED_KEEP:]
    partners = (chain.trade_link_investment, chain.regional_trade_investment, chain.overseas_trade_investment)
    for key in classify(
        chain.circularity_investment, {s: chain.measure_supply(s) for s in STATIONS}, chain.imported_supply(),
        partners, closed, chain.culture_level, chain.waste_focus,
    ):
        store["strategies"][key] = store["strategies"].get(key, 0) + 1


def _strategies(store):
    found = store["strategies"]
    return {
        "found": len(found), "of": len(STRATEGIES), "percent": round(100 * len(found) / len(STRATEGIES)),
        "list": [{"name": name, "how": how, "count": found.get(key, 0)} for key, name, how in STRATEGIES],
    }


# R4-PL-4: the stop left by the visit before this one, read once before this visit writes its own.
_last_visit = []
_PARTNER_NAMES = {"trade": "Local Trade Link", "regional": "Regional Partner", "overseas": "Overseas Consortium"}
MARKS = (25, 50, 75, 100)


def _previous_stop():
    if not _last_visit:
        _last_visit.append(_load()["stop"])
    return _last_visit[0]


def _progressed(chain):
    return chain.cycle_number > 1 or chain.lifetime_investment_spend > 0


def _share(chain):
    return int(chain.circular_fraction_this_cycle() * 100)


def next_step(chain):
    """The one cheapest move toward the next quarter of a closed loop."""
    if chain.is_loop_closed():
        return "Your loop is closed: advance a cycle to add to your closed-loop streak."
    kinds = [k for k in BUY_KINDS if chain.allows(k) and k != chain.blocked_partner()]
    if not kinds:
        return "Advance a cycle when you are ready."
    kind = min(kinds, key=chain.unit_cost)
    cost = chain.unit_cost(kind)
    name = CIRCULARITY_INVESTMENTS[kind]["label"] if kind in CIRCULARITY_INVESTMENTS else _PARTNER_NAMES[kind]
    mark = next(m for m in MARKS if m > _share(chain))
    if chain.funds < cost:
        return f"Easy first move: advance a cycle. Then {name} ({cost:.0f} funds) is your cheapest step toward {mark}%."
    trial = copy.deepcopy(chain)
    trial.invest_many(kind, 1)
    return (f"Cheapest step toward {mark}% circular: one {name} for {cost:.0f} funds "
            f"(you go from {_share(chain)}% to {_share(trial)}%).")


def pickup_note():
    """R4-PL-4: the welcome back line; empty on a first visit."""
    previous = _previous_stop()
    if previous is None:
        return json.dumps({"text": "", "cycle": 0})
    with runstate.real_chain():
        chain = runstate.chain
        if not _progressed(chain):
            return json.dumps({"cycle": 0, "text": f"Welcome back. Last time you stopped at cycle {previous['cycle']}, "
                                                   f"{previous['share']}% circular. Load your save to carry on."})
        text = f"Welcome back. You stopped at cycle {chain.cycle_number}, {_share(chain)}% circular. {next_step(chain)}"
        return json.dumps({"text": text, "cycle": chain.cycle_number})


def _station(chain):
    return {"on": chain.station, "fresh": chain.cycle_number == 1 and chain.lifetime_investment_spend == 0}


def station_set(on):
    """R4-PL-2: moves to the scrap station or back. A chain already under way is filed first and a new one starts
    there; going home only changes the look."""
    if runstate.parked_chain is not None:
        return _answer(False, "Finish the side run first.")
    if not on:
        runstate.chain.station = False
        text = "Back in the home yard. The chain is as you left it."
    else:
        fresh = _station(runstate.chain)["fresh"]
        if not fresh:
            restart_chain()
        runstate.chain.station = True
        text = "Docked. Same rules, more stars." if fresh else "Docked, with a new chain. The old one is in Past Chains."
    render()
    return _answer(True, text)


def _city(store):
    built = store["city"]
    return {
        "built": len(built), "of": len(CITY), "percent": round(100 * len(built) / len(CITY)), "run": loop_city.view(),
        "list": [{"index": i, "name": row[0], "story": row[1], "done": i in built} for i, row in enumerate(CITY)],
    }


def city_start(index):
    if not loop_city.start(index):
        return _answer(False, "There is no such district.")
    return _answer(True, "")


def city_leave():
    loop_city.leave()
    return _answer(True, "")


def city_buy(kind):
    if not loop_city.buy(kind):
        return _answer(False, "Not enough funds for that yet.")
    return _answer(True, "")


def city_advance():
    result = loop_city.advance()
    if result is None:
        return _answer(False, "That mission is over.")
    if result == "short":
        return _answer(False, "Eight cycles, and not quite. Start again whenever you like.")
    if result == "won":
        store = _load()
        name = CITY[loop_city.index()][0]
        if loop_city.index() not in store["city"]:
            store["city"] = sorted(store["city"] + [loop_city.index()])
            _save(store)
        return _answer(True, f"{name} joins the city.")
    return _answer(True, "")


def more_state():
    """Everything the More to do panel shows, as one JSON string."""
    _previous_stop()
    store = _load()
    before = json.dumps(store, sort_keys=True)
    with runstate.real_chain():
        if _progressed(runstate.chain):
            store["stop"] = {"cycle": runstate.chain.cycle_number, "share": _share(runstate.chain)}
        _credit_crew(store, runstate.chain)
        _note_strategies(store, runstate.chain)
        data = {"crew": _crew(store, runstate.chain), "station": _station(runstate.chain), "strategies": _strategies(store)}
        data["city"] = _city(store)
    if json.dumps(store, sort_keys=True) != before:
        _save(store)
    return json.dumps(data)
