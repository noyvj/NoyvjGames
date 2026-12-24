"""QI-56: watch mode. shared/watch-mode.js calls watch_start(), watch_step() every few seconds and watch_stop().

What is watched is a COPY of the chain. The real chain is set aside in runstate.parked_chain, exactly where a puzzle
level puts it, so get_state() (and so every save and autosave) and the achievements keep reading the real one. The
plain caretaker below only buys what a player could, through the chain's own purchase methods. The things a render
would otherwise keep (the narrator's history and the best-chain ghost) are put back or left alone.
"""

import copy

import loop_loading
import loop_runstate as runstate
from loop_narrator import narrator_history
from loop_renderer import render
from loop_rules import CIRCULARITY_INVESTMENTS

WATCH_CYCLES = 30  # then the copy starts again from your chain
WATCH_BUYS = 2  # purchases the caretaker may make in one cycle
WATCH_PARTNERS = 3  # trade links it may add once the loop is closed, to sell the surplus


def watch_is_active():
    return runstate.watch_active


def _new_copy():
    chain = copy.deepcopy(runstate.parked_chain)
    chain.rewind_snapshot = None
    chain.auto_on = False
    runstate.chain = chain
    runstate.watch_started_cycle = chain.cycle_number


def watch_start():
    """Sets the real chain aside and starts watching a copy of it. True when watching."""
    if runstate.watch_active:
        return True
    runstate.watch_previous = (runstate.chain, runstate.parked_chain, list(narrator_history))
    if runstate.parked_chain is None:
        runstate.parked_chain = runstate.chain
    runstate.watch_active = True
    _new_copy()
    render()
    return True


def watch_caretaker():
    """One cycle of decisions, then the cycle itself. Returns the list of things bought, in words."""
    chain = runstate.chain
    bought = []
    for _ in range(WATCH_BUYS):
        if not chain.is_loop_closed():
            kind = min(CIRCULARITY_INVESTMENTS, key=lambda m: chain.unit_cost(m) / chain.supply_per_unit(m))
            if not chain.invest_circularity(kind):
                break
            bought.append(CIRCULARITY_INVESTMENTS[kind]["label"])
        elif chain.trade_link_investment < WATCH_PARTNERS and chain.invest_trade_link():
            bought.append("a trade link")
        else:
            break
    chain.advance_cycle("")
    return bought


def watch_step():
    """One cycle of the watched copy. Returns a short line saying what happened ("" when not watching)."""
    if not runstate.watch_active:
        return ""
    if runstate.chain.cycle_number - runstate.watch_started_cycle >= WATCH_CYCLES:
        _new_copy()
        render()
        return "Starting again from your chain."
    played = runstate.chain.cycle_number
    bought = watch_caretaker()
    render()
    what = "bought " + ", ".join(bought) if bought else "bought nothing"
    share = runstate.chain.circular_fraction_log[-1] * 100
    return f"Cycle {played}: {what}. {share:.0f}% circular, funds {runstate.chain.funds:.0f}."


def watch_stop():
    """Throws the watched copy away: the real chain is back, exactly as it was."""
    if not runstate.watch_active:
        return True
    runstate.chain, runstate.parked_chain, history = runstate.watch_previous
    narrator_history[:] = history
    runstate.watch_previous = None
    runstate.watch_active = False
    render()
    return True


loop_loading.stop_watching = watch_stop  # a loaded save ends watching first
