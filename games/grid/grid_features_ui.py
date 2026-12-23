"""Page text for the newer features that have a GridState mixin (town support, then storms, the R&D lab, the market ...).
Kept apart from those modules because GridState itself must not need the page (`js`): tests and the shadow grid build
a GridState with no page at all. Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

from js import document

import grid_runstate as runstate
from grid_town import TOWN_PHASED_FEE, TOWN_RETRAIN_GAIN, town_text


def render_town():
    state = runstate.state
    document.getElementById("town-text").innerText = town_text(state)
    document.getElementById("town-summary").innerText = (
        f"Town support: {state.town_support}/100 ({state.town_word()})" if state.town_started else "Town support"
    )
    meter = document.getElementById("town-meter")
    meter.value = state.town_support
    meter.hidden = not state.town_started
    retrain = document.getElementById("town-retrain-button")
    retrain.innerText = f"Fund retraining ({state.town_retrain_cost():.0f}): +{TOWN_RETRAIN_GAIN} support"
    retrain.disabled = not state.can_fund_retraining()
    retrain.title = "Needs the town to have been tested, support below 100 and enough funds."
    phased = document.getElementById("town-phased-button")
    phased.innerText = f"Phased closures: {'ON' if state.town_phased else 'OFF'}"
    phased.title = (
        f"On: each coal or gas plant you retire costs {TOWN_PHASED_FEE} more and halves the support hit."
    )
