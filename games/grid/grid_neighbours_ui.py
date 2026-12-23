"""The Neighbour trading panel (FY-27). Part of the split of the old single-file game.py: see "File map" in
games/grid/CLAUDE.md.
"""

from html import escape

from js import document

import grid_runstate as runstate
from grid_neighbours import NEIGHBOUR_LINK, NEIGHBOUR_LINK_UNITS
from grid_rules import REVENUE_PER_UNIT_MET
from grid_ui import action_of, button, panel_open, set_html


def offer_text(offer):
    name = offer["name"][0].upper() + offer["name"][1:]
    if offer["kind"] == "buy":
        return f"{name} offers to buy your spare power at {offer['price']:g} a unit."
    source = "gas-fired (adds emissions)" if offer["emissions"] else "clean hydro"
    return f"{name} offers to cover your shortfall at {offer['price']:g} a unit, {source}. You still earn {REVENUE_PER_UNIT_MET:g}."


def estimate_text(state, offer):
    demand = state.demand + state.boss_spike()
    gap = state.total_capacity() - demand
    units = min(NEIGHBOUR_LINK, max(0.0, gap if offer["kind"] == "buy" else -gap))
    if units <= 0:
        need = "spare power" if offer["kind"] == "buy" else "a shortfall"
        return f"On today's numbers you have no {need.removeprefix('a ')}, so this deal would do nothing."
    verb = "sell about" if offer["kind"] == "buy" else "buy about"
    return f"On today's numbers you would {verb} {units:.0f} units for {units * offer['price']:.0f} funds."


def body_html(state):
    intro = (
        "Computer-run grids next door. Each round one of them makes one take-it-or-leave-it offer; nothing happens unless you "
        f"accept it before advancing. The link carries at most {NEIGHBOUR_LINK_UNITS} units of 10 ({NEIGHBOUR_LINK} capacity)."
    )
    parts = [f'<p class="comparison-message">{intro}</p>']
    if not state.neighbours_allowed():
        parts.append('<p class="comparison-message">Trading is closed during campaign levels and challenges.</p>')
        return "".join(parts)
    switch = "Turn trading off" if state.neighbours_on else "Turn trading on"
    buttons = [button("toggle", switch)]
    if state.neighbours_on:
        offer = state.current_offer()
        parts.append(f'<p class="comparison-message">{escape(offer_text(offer))} {estimate_text(state, offer)}</p>')
        accept = "Accepted (press to take it back)" if state.offer_accepted() else "Accept this offer"
        buttons.insert(0, button("accept", accept, extra=f' aria-pressed="{"true" if state.offer_accepted() else "false"}"'))
    parts.append(f'<div class="panel-buttons">{"".join(buttons)}</div>')
    if state.neighbour_deals or state.neighbour_message:
        history = f"Deals so far: {state.neighbour_deals}, {state.neighbour_earned:.0f} in, {state.neighbour_paid:.0f} paid."
        parts.append(f'<p class="comparison-message" role="status">{escape(state.neighbour_message)} {history}</p>')
    return "".join(parts)


def render_neighbours():
    state = runstate.state
    summary = "Neighbour trading: off"
    if state.neighbours_on:
        summary = "Neighbour trading: offer accepted" if state.offer_accepted() else "Neighbour trading: an offer is waiting"
    document.getElementById("neighbours-summary").innerText = summary
    if panel_open("neighbours-panel"):
        set_html("neighbours-body", body_html(state))


def apply_neighbours_action(event):
    """Toggle trading or accept the offer from a delegated click. Returns True when something changed."""
    action = action_of(event)
    if action == "toggle":
        return runstate.state.set_neighbours(not runstate.state.neighbours_on)
    if action == "accept":
        return runstate.state.accept_offer()
    return False
