"""Undo and redo for the purchases of the cycle in progress (never saved, emptied when a cycle runs or the chain changes).

_run_action() calls history_begin() before and history_end() after every action; an action that changed what has been
bought becomes one step. Stepping back gives the funds back and restores only what purchases change, so nothing else
(modes, Assist, the narrator, the records already filed) is rewritten."""

import copy

import loop_runstate as runstate
from loop_rules import BUY_LABELS, CIRCULARITY_INVESTMENTS

HISTORY_MAX = 100
BOUGHT = (  # what a purchase changes; funds and lifetime spend are moved by the difference instead
    "circularity_investment", "trade_link_investment", "regional_trade_investment", "overseas_trade_investment", "culture_level",
    "redesign_level", "waste_focus", "insurance_used", "insurance_armed", "landfill_rigs", "lab_bay", "widen", "buys_now",
)
MONEY = ("funds", "lifetime_investment_spend")
FIRST_CLOSE = ("first_loop_closed_cycle", "first_close_extracted", "first_close_trade_free")
steps = []  # [(label, before, after)] oldest first
done = [0]  # how many of the steps are applied (the rest can be redone)
_where = [None, None]  # the chain object and cycle number the steps belong to


def history_clear():
    steps.clear()
    done[0] = 0


def history_sync():
    """Drops the steps when the chain or its cycle is not the one they were made on."""
    chain = runstate.chain
    if _where[0] is not chain or _where[1] != chain.cycle_number:
        history_clear()
        _where[0], _where[1] = chain, chain.cycle_number


def _grab(chain):
    return {name: copy.deepcopy(getattr(chain, name)) for name in BOUGHT + MONEY + FIRST_CLOSE}


def history_begin():
    history_sync()
    return (runstate.chain, runstate.chain.cycle_number, _grab(runstate.chain))


def _label(before, after):
    parts = []
    for measure, spec in CIRCULARITY_INVESTMENTS.items():
        for key, text in (("circularity_investment", f"+{{}} {spec['label']}"), ("redesign_level", f"Redesign {spec['label']}"),
                          ("widen", f"Widen {spec['label']}")):
            more = after[key][measure] - before[key][measure]
            if more:
                parts.append(text.format(more))
    for kind in ("trade", "regional", "overseas"):
        key = {"trade": "trade_link_investment"}.get(kind, f"{kind}_trade_investment")
        if after[key] != before[key]:
            parts.append(f"+{after[key] - before[key]} {BUY_LABELS[kind]}")
    for key, text in (("culture_level", "Culture campaign"), ("landfill_rigs", "Dig rig"), ("lab_bay", "Lab bay")):
        if after[key] != before[key]:
            parts.append(text)
    if after["insurance_armed"] != before["insurance_armed"]:
        parts.append("Streak insurance")
    if after["waste_focus"] != before["waste_focus"]:
        focus = after["waste_focus"]
        parts.append(f"Focus on {CIRCULARITY_INVESTMENTS[focus]['label']}" if focus else "Focus cleared")
    cost = before["funds"] - after["funds"]
    return ", ".join(parts) + (f" (−{cost:.0f})" if cost > 0 else "")


def history_end(token):
    chain, cycle, before = token
    if runstate.chain is not chain or chain.cycle_number != cycle:
        history_sync()
        return
    after = _grab(chain)
    if all(after[name] == before[name] for name in BOUGHT):
        return
    del steps[done[0]:]
    steps.append((_label(before, after), before, after))
    del steps[:-HISTORY_MAX]
    done[0] = len(steps)


def _apply(to, other):
    chain = runstate.chain
    for name in MONEY:
        setattr(chain, name, getattr(chain, name) + to[name] - other[name])
    for name in BOUGHT:
        setattr(chain, name, copy.deepcopy(to[name]))
    for name in FIRST_CLOSE:
        if to[name] != other[name]:  # this very step closed the loop for the first time
            setattr(chain, name, to[name])


def history_go(count):
    """Makes `count` steps applied, undoing or redoing one at a time. True when anything moved."""
    history_sync()
    target = max(0, min(len(steps), int(count)))
    moved = target != done[0]
    while done[0] > target:
        done[0] -= 1
        _, before, after = steps[done[0]]
        _apply(before, after)
    while done[0] < target:
        _, before, after = steps[done[0]]
        _apply(after, before)
        done[0] += 1
    return moved


def history_list():
    history_sync()
    return {"labels": [step[0] for step in steps], "done": done[0]}
