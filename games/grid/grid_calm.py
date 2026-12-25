"""R4-GR-12 calm view: only the basics until a first renewable and a first battery are built. A per-device choice
(prefs "calm_view"), never part of a save. CSS in deck.css does the hiding through the class on #game."""

from js import document

import grid_runstate as runstate
from grid_deck import btn, notice, panel, para
from grid_prefs import set_pref
from grid_rules import RENEWABLE_TYPES


def first_steps_done(state):
    built = state.cumulative_built
    return built["battery"] > 0 and any(built[t] > 0 for t in RENEWABLE_TYPES)


def calm_active():
    return bool(runstate.prefs.get("calm_view")) and not first_steps_done(runstate.state)


def is_new_player():
    state, career = runstate.state, runstate.career
    return career["runs"] == 0 and state.round_number == 1 and not state.has_built()


@notice
def calm_offer():
    """Also keeps the page's class in step on every redraw."""
    game = document.getElementById("game")
    if calm_active():
        game.classList.add("calm-view")
    else:
        game.classList.remove("calm-view")
    if runstate.prefs.get("calm_offer_done") or runstate.prefs.get("calm_view") or not is_new_player():
        return ""
    return (para("New to Grid? The calm view shows only the basics until you have built a first renewable and a first "
                 "battery.", "callout") + btn("calm-yes", "Use the calm view") + btn("calm-no", "No thanks"))


def calm_body():
    on = bool(runstate.prefs.get("calm_view"))
    out = para("Hides the advanced rows and panels (nuclear, hydro and the extra systems) until you have built your "
               "first renewable and your first battery. Switch it off any time. Kept on this device only.")
    out += btn("calm-toggle", "Calm view: ON" if on else "Calm view: OFF", pressed=on)
    if on and first_steps_done(runstate.state):
        out += para("You have built both, so everything is showing.")
    return out


def _toggle(arg, value):
    set_pref("calm_view", not runstate.prefs.get("calm_view"))


def _yes(arg, value):
    set_pref("calm_view", True)
    set_pref("calm_offer_done", True)


def _no(arg, value):
    set_pref("calm_offer_done", True)


panel("calm-panel", "deck-goals", "Calm view", calm_body,
      actions={"calm-toggle": _toggle, "calm-yes": _yes, "calm-no": _no})
