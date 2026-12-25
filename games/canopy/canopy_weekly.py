"""FY-D6: Canopy's side of the weekly hub-wide challenge (shared/weekly.js and shared/weekly.py).

Canopy's modifier is a "patchwork forest", read from the main grid as it stands: 8 plots that were cleared and replanted have
grown back with wildlife on them, and no plot is bare or still replanting, all at the same moment. It uses only clearing,
replanting and waiting, so there is nothing to set up and no tick count to beat. A level, challenge run, scenario or Forest Lab
forest is not judged. Nothing here changes a number, a save or a rule."""

import weekly as weekly_lib

import canopy_runstate as runstate
from canopy_rules import BARE, RECOVERED, REPLANTING, SCENARIO_NONE, lab_active
from canopy_worldvars import CHALLENGE_NONE

WEEKLY_MODIFIERS = ("canopy_patchwork",)
PATCHWORK_PLOTS = 8


def _own_forest():
    return (runstate.current_level is None and runstate.land_map is None and runstate.current_challenge == CHALLENGE_NONE
            and runstate.current_scenario == SCENARIO_NONE and not lab_active())


def check_patchwork(ctx=None):
    if not _own_forest():
        return False, "This challenge is read from your own forest: not a level, challenge, scenario or Forest Lab run.", ""
    plots = [plot for plot in runstate.plots if not plot.blocked]
    back = sum(1 for plot in plots if plot.state == RECOVERED and plot.has_wildlife())
    gaps = sum(1 for plot in plots if plot.state in (BARE, REPLANTING))
    done = back >= PATCHWORK_PLOTS and gaps == 0
    ticks = ["✓" if back >= PATCHWORK_PLOTS else "○", "✓" if gaps == 0 else "○"]
    text = (f"{ticks[0]} {back} regrown plots with wildlife (need {PATCHWORK_PLOTS}); "
            f"{ticks[1]} {gaps} bare or replanting (need 0).")
    return done, text, ""


weekly_adapter = weekly_lib.Adapter("canopy", {"canopy_patchwork": check_patchwork})
_listening = []


def sync_weekly(render_fn):
    """Called at the end of render(): shows the card and checks the challenge."""
    if not _listening:
        _listening.append(weekly_lib.listen(render_fn))
    weekly_adapter.sync()
