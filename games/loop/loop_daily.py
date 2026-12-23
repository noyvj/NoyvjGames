"""GH-7 Daily Seed chain. One scenario per UTC date for everybody (goods category, starting damage, shock calendar), from
shared/seed.py's daily seed, the same way Signal picks its daily puzzle. It is played on a side chain like a puzzle level
(the player's own chain is set aside, nothing earns or records), runs DAILY_CYCLES cycles, and keeps a personal best per
date in this browser (localStorage, never in a save). There is no streak and nothing is lost by missing a day."""

import json

import seed as seed_lib

import loop_runstate as runstate
from loop_bridge import _window
from loop_model import ChainState
from loop_planner import plan_clear
from loop_rules import (
    BUY_KINDS, DAILY_CYCLES, DAILY_DAMAGE_PCTS, DAILY_KEEP, DAILY_STRIKE_FIRST, DAILY_STRIKE_LAST,
    ENVIRONMENTAL_DAMAGE_SCALE, GOODS_CATEGORIES, PRODUCTION_TARGET, SHOCK_STRIKE_CYCLES, STARTING_FUNDS, STRIKE_PARTNERS,
    shock_name,
)

DAILY_KEY = "loop-daily-v1"
_memory = {}  # the bests when the browser has no storage (and under pytest)


def daily_scenario(date_text):
    """Everything the date fixes. Raises ValueError for text that is not a real YYYY-MM-DD date."""
    seed = seed_lib.daily_seed("loop", date_text)
    rng = seed_lib.Rng(seed).fork("scenario")
    category = rng.choice(sorted(GOODS_CATEGORIES))
    damage = rng.choice(DAILY_DAMAGE_PCTS)
    strike = rng.randint(DAILY_STRIKE_FIRST, DAILY_STRIKE_LAST)
    partner = rng.choice(STRIKE_PARTNERS)
    taken = range(strike, strike + SHOCK_STRIKE_CYCLES)
    price, demand = rng.sample([c for c in range(2, DAILY_CYCLES + 1) if c not in taken], 2)
    plan = {
        price: {"kind": "price_spike", "step": 1, "length": 1, "start": price},
        demand: {"kind": "demand_surge", "step": 1, "length": 1, "start": demand},
    }
    for step, cycle in enumerate(taken, 1):
        plan[cycle] = {"kind": "port_strike", "partner": partner, "step": step, "length": SHOCK_STRIKE_CYCLES, "start": strike}
    return {"date": date_text, "seed": seed, "category": category, "damage": damage, "plan": plan}


def schedule_text(plan):
    """'cycle 3 price spike, cycles 5 to 7 port strike at the Trade Link, cycle 11 demand surge'."""
    parts = []
    for cycle in sorted(plan):
        shock = plan[cycle]
        if shock["step"] != 1:
            continue
        where = f"cycle {cycle}" if shock["length"] == 1 else f"cycles {cycle} to {cycle + shock['length'] - 1}"
        name = shock_name(shock)
        parts.append(f"{where} {name[0].lower()}{name[1:]}")
    return ", ".join(parts)


def daily_level(date_text):
    """The side-chain description (the same shape as a puzzle level; goal None means "play every cycle")."""
    return {
        "id": "daily", "kind": "daily", "daily": date_text, "title": f"Daily chain {date_text}", "allowed": BUY_KINDS,
        "goal": None, "limit": DAILY_CYCLES, "max_extracted": None, "bottleneck": False,
    }


def enter_daily(date_text):
    """Sets the chain in play aside (once) and starts the date's chain. False for a date that is not one."""
    try:
        scenario = daily_scenario(date_text)
    except ValueError:
        return False
    if runstate.parked_chain is None:
        runstate.parked_chain = runstate.chain
    chain = ChainState()
    chain.puzzle = daily_level(date_text)
    chain.funds = STARTING_FUNDS
    chain.target = PRODUCTION_TARGET
    chain.goods_category = chain.picked_category = scenario["category"]
    chain.legacy_damage = scenario["damage"] / 100.0 * ENVIRONMENTAL_DAMAGE_SCALE
    chain.market_shocks = True
    chain.shock_plan = scenario["plan"]
    runstate.chain = chain
    plan_clear()
    return True


# --- personal bests (this browser only) --------------------------------------------------------------------------------
def _int(value, low, high):
    return type(value) is int and low <= value <= high


def clean_bests(raw):
    """Stored bests {date: {"score", "pct", "closed"}} with anything unreadable dropped, newest DAILY_KEEP dates."""
    clean = {}
    if not isinstance(raw, dict):
        return clean
    for date_text, row in raw.items():
        try:
            seed_lib.daily_seed("loop", date_text)
        except ValueError:
            continue
        if not (isinstance(row, dict) and _int(row.get("score"), -10**9, 10**9) and _int(row.get("pct"), 0, 100)):
            continue
        closed = row.get("closed")
        clean[date_text] = {"score": row["score"], "pct": row["pct"], "closed": closed if _int(closed, 1, DAILY_CYCLES) else None}
    return {key: clean[key] for key in sorted(clean)[-DAILY_KEEP:]}


def load_bests():
    window = _window()
    if window is None:
        return clean_bests(_memory)
    try:
        return clean_bests(json.loads(window.localStorage.getItem(DAILY_KEY) or "{}"))
    except Exception:  # noqa: BLE001 -- blocked storage or damaged text
        return clean_bests(_memory)


def save_bests(bests):
    _memory.clear()
    _memory.update(bests)
    window = _window()
    if window is None:
        return
    try:
        window.localStorage.setItem(DAILY_KEY, json.dumps(bests))
    except Exception:  # noqa: BLE001 -- the best then lasts for this visit
        pass


def note_daily_result():
    """After a cycle: a finished, unassisted daily chain keeps the date's best. Returns True when the day was finished."""
    chain = runstate.chain
    if chain.puzzle is None or not chain.puzzle.get("daily") or chain.puzzle_outcome() != "done":
        return False
    date_text = chain.puzzle["daily"]
    score, pct = round(chain.score()), round(100 * chain.lifetime_circular_fraction())
    bests = load_bests()
    old = bests.get(date_text)
    if not chain.assist_used and (old is None or score > old["score"]):
        bests[date_text] = {"score": score, "pct": pct, "closed": chain.first_loop_closed_cycle}
        save_bests(clean_bests(bests))
    window = _window()
    hook = getattr(window, "loopDailyDone", None) if window is not None else None
    if hook is not None:
        hook(date_text, score, f"score {score}, {pct}% circular")
    return True


# --- words -------------------------------------------------------------------------------------------------------------
def goal_text():
    level = runstate.chain.puzzle
    scenario = daily_scenario(level["daily"])
    goods = GOODS_CATEGORIES[scenario["category"]]["label"].lower()
    return (
        f"{level['title']}: the same scenario for everyone on this date. A chain of {goods}, starting with "
        f"{scenario['damage']}% environmental damage already done. Score as high as you can in {DAILY_CYCLES} cycles. "
        f"Shocks: {schedule_text(scenario['plan'])}. Your own chain is set aside; nothing you do here changes it."
    )


def best_text(date_text):
    """The date's best, then up to five earlier days so a result can be set beside your own history."""
    bests = load_bests()
    mine = bests.get(date_text)
    text = f"Your best for this date: {mine['score']} ({mine['pct']}% circular)." if mine else "No best for this date yet."
    others = [f"{d} {bests[d]['score']}" for d in sorted(bests, reverse=True) if d != date_text][:5]
    return text + (" Earlier days: " + ", ".join(others) + "." if others else "")


def progress_text():
    chain = runstate.chain
    used = len(chain.circular_fraction_log)
    date_text = chain.puzzle["daily"]
    if chain.puzzle_outcome():
        tail = " Assist was on, so it is not kept as a best." if chain.assist_used else ""
        head = f"Day finished: score {chain.score():.0f}, {100 * chain.lifetime_circular_fraction():.0f}% circular.{tail}"
    else:
        head = f"Cycle {used + 1} of {DAILY_CYCLES}. Score so far {chain.score():.0f}."
    return f"{head} {best_text(date_text)}"
