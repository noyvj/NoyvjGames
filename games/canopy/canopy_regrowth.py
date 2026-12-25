"""R4-CA-3: natural regrowth, an opt-in Settings switch (off by default). A bare plot beside three or more mature plots
catches drifting seed and, after a while, starts recovering on its own, free and more slowly than a replant. It rests in
the Pacifist and Scorched Start challenges and while a Replant contract is on the board."""

import canopy_runstate as runstate
from canopy_helpers import _log_event, _plot_ref, ui_pref
from canopy_rules import BARE, RECOVERY_TICKS, _edge_neighbours, _is_mature_standing
from canopy_worldvars import (
    CHALLENGE_PACIFIST, CHALLENGE_SCORCHED, UI_PREF_REGROWTH, contract_board, rival_claims,
)

REGROWTH_NEIGHBOURS = 3  # mature plots needed beside a bare one
REGROWTH_SEED_TICKS = 30  # seed drifts this long before it takes root
REGROWTH_RECOVERY_TICKS = 2 * RECOVERY_TICKS  # then it recovers at half the pace of a replant

regrowth_progress = {}  # plot index -> ticks of drifting seed (never saved)


def regrowth_enabled():
    return ui_pref(UI_PREF_REGROWTH) == "true"


def regrowth_paused_reason():
    """"" when regrowth may work, else why it is resting."""
    if runstate.current_challenge in (CHALLENGE_PACIFIST, CHALLENGE_SCORCHED):
        return "natural regrowth rests during the Pacifist and Scorched Start challenges"
    if any(contract.get("type") == "replant" for contract in contract_board):
        return "natural regrowth rests while a Replant contract is on your board"
    return ""


def has_seed_source(plot):
    """True for a bare plot with enough mature plots beside it."""
    if plot.blocked or plot.state != BARE or plot.index in rival_claims:
        return False
    neighbours = [runstate.plots[i] for i in _edge_neighbours(plot.index) if i < len(runstate.plots)]
    return sum(1 for n in neighbours if not n.blocked and _is_mature_standing(n)) >= REGROWTH_NEIGHBOURS


def seeding(plot):
    """True while seed is drifting onto this plot right now (the switch on, nothing pausing it)."""
    return regrowth_enabled() and not regrowth_paused_reason() and has_seed_source(plot)


def regrowth_note(plot):
    """Words for the plot's card ("" when regrowth has nothing to say about it)."""
    if not regrowth_enabled() or not has_seed_source(plot):
        return ""
    reason = regrowth_paused_reason()
    if reason:
        return reason
    share = round(100 * regrowth_progress.get(plot.index, 0) / REGROWTH_SEED_TICKS)
    return f"seed is drifting in from the mature plots beside it ({share}% of the way to taking root, free)"


def advance_regrowth():
    """The per-tick hook."""
    if not regrowth_enabled() or regrowth_paused_reason():
        regrowth_progress.clear()
        return
    for plot in runstate.plots:
        if not has_seed_source(plot):
            regrowth_progress.pop(plot.index, None)
            continue
        regrowth_progress[plot.index] = regrowth_progress.get(plot.index, 0) + 1
        if regrowth_progress[plot.index] >= REGROWTH_SEED_TICKS and plot.replant():
            plot.replant_ticks_remaining = plot.replant_ticks_total = REGROWTH_RECOVERY_TICKS
            del regrowth_progress[plot.index]
            _log_event("regrowth", f"Drifted seed took root on {_plot_ref(plot.index)}: it is regrowing on its own", plot.index)
