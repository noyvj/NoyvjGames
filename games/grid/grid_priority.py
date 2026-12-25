"""R4-PG-13 shortage priority list: you say who gets power first when there is not enough, and the game tells you in
plain words what that means. It changes no number."""

import grid_runstate as runstate
from grid_deck import btn, notice, panel, para
from grid_state_features import feature_field

# id: (name, share of demand, what a shortfall there means: partly, not at all)
USERS = {
    "hospital": ("Hospital", 0.10, "The hospital runs on its backup generator for some of the day and puts off "
                 "non-urgent operations.", "The hospital is on backup only: operations stop and fuel is being counted."),
    "school": ("School", 0.15, "The school closes early some days and lessons move to the windows.",
               "The school is shut, and somebody at home has to miss work to mind the children."),
    "homes": ("Homes", 0.50, "Homes have rolling cuts: cold dinners, flat phones and food that spoils.",
              "Homes are dark: no heating or fridges, and people on medical machines are at real risk."),
    "factory": ("Factory", 0.25, "The factory drops a shift and some workers lose hours.",
                "The factory stops and its workers are sent home without pay."),
}
DEFAULT_ORDER = tuple(USERS)


def _default():
    return list(DEFAULT_ORDER)


def _clean_shortage_order(raw):
    if isinstance(raw, list) and sorted(str(x) for x in raw) == sorted(DEFAULT_ORDER):
        return list(raw)
    return _default()


feature_field("shortage_order", _default, _clean_shortage_order)


def supply_plan(order, capacity, demand):
    """[(id, fraction of its need met)] filling each user in turn."""
    left, out = max(0.0, capacity), []
    for user in order:
        need = USERS[user][1] * demand
        got = min(need, left)
        left -= got
        out.append((user, got / need if need else 1.0))
    return out


def consequences(order, capacity, demand):
    lines = []
    for user, share in supply_plan(order, capacity, demand):
        name, _share, partly, dark = USERS[user]
        if share >= 0.999:
            lines.append(f"{name}: fully powered.")
        elif share > 0:
            lines.append(f"{name}: {share * 100:.0f}% powered. {partly}")
        else:
            lines.append(f"{name}: no power. {dark}")
    return lines


@notice
def shortage_notice():
    state = runstate.state
    if state.round_number > 1 and state.total_capacity() < state.demand:
        short = state.demand - state.total_capacity()
        return (para(f"Short by {short:.0f}: your priority list decides who waits.", "status-line")
                + btn("open-panel", "See who goes without", "priority-panel"))
    return ""


def priority_body():
    state = runstate.state
    out = para("Put them in the order they get power when there is not enough. This is your plan, not a score: it "
               "changes no number.")
    for index, user in enumerate(state.shortage_order):
        name = USERS[user][0]
        out += (f'<div class="deck-row">{index + 1}. <strong>{name}</strong> '
                + btn("priority-up", f"Move {name} up", index, disabled=index == 0) + "</div>")
    if state.total_capacity() >= state.demand:
        out += para("There is enough for everyone at the moment. If capacity fell to 60% of demand:", "status-line")
        lines = consequences(state.shortage_order, 0.6 * state.demand, state.demand)
    else:
        out += para(f"Right now capacity is {state.total_capacity():.0f} of {state.demand:.0f} needed:", "status-line")
        lines = consequences(state.shortage_order, state.total_capacity(), state.demand)
    return out + "<ul>" + "".join(f"<li>{line}</li>" for line in lines) + "</ul>"


def _up(arg, value):
    order = list(runstate.state.shortage_order)
    index = int(arg)
    if 0 < index < len(order):
        order[index - 1], order[index] = order[index], order[index - 1]
        runstate.state.shortage_order = order


panel("priority-panel", "deck-city", "Shortage priority list", priority_body, actions={"priority-up": _up})
