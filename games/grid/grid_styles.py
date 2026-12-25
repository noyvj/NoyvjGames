"""R4-PG-5 operator styles (owner decision La1: goal lists only). Engineer, Economist and Campaigner each have six goals
from things the game already counts. All three lists are open at once, no style locks or changes a number; choosing one
only highlights its dashboard numbers. A finished list earns its badge."""

import grid_runstate as runstate
from grid_after_action import on_after_action
from grid_book import book_get, book_put, book_set, recording
from grid_deck import btn, notice, panel, para
from grid_rules import PLANT_TYPES, RENEWABLE_TYPES


def _types_standing(state):
    return sum(1 for t in PLANT_TYPES if state.plant_counts[t])


def _clean_when_big(state):
    return round((1 - state.fossil_share()) * 100) if state.total_capacity() >= 100 else 0


# style: (name, badge, dashboard ids it highlights, ((goal id, goal, need, have(state)), ...))
STYLES = {
    "engineer": ("Engineer", "\U0001F527 Engineer's badge", ("capacity-display", "demand-display", "streak-display"), (
        ("capacity", "Reach 250 capacity", 250, lambda s: int(s.total_capacity())),
        ("streak", "Go 6 rounds with no brownout or damage", 6, lambda s: s.best_clean_streak),
        ("perfect", "Make 4 perfect rounds in a row", 4, lambda s: s.best_perfect_streak),
        ("care", "Carry out maintenance 5 times", 5, lambda s: s.maintenance_actions_count),
        ("battery", "Build 3 batteries", 3, lambda s: s.cumulative_built["battery"]),
        ("mix", "Have 5 kinds of plant standing", 5, _types_standing),
    )),
    "economist": ("Economist", "\U0001F4B0 Economist's badge", ("funds-display", "demand-display"), (
        ("funds", "Hold 800 funds at once", 800, lambda s: int(s.funds)),
        ("revenue", "Earn 3000 revenue in one run", 3000, lambda s: int(s.lifetime_revenue)),
        ("saver", "Invest in demand response once", 1, lambda s: s.demand_response_level),
        ("cheap", "Build 8 of one renewable to drive its price down", 8,
         lambda s: max(s.cumulative_built[t] for t in RENEWABLE_TYPES)),
        ("response", "Invest in demand response 3 times", 3, lambda s: s.demand_response_level),
        ("thrift", "Reach round 12 having spent under 200 on damage and repairs", 12,
         lambda s: s.round_number if s.lifetime_disruption_spend < 200 else 0),
    )),
    "campaigner": ("Campaigner", "\U0001F4E3 Campaigner's badge", ("fossil-share-display", "emissions-display"), (
        ("half", "Reach 50% clean with 100 capacity or more", 50, _clean_when_big),
        ("most", "Reach 90% clean with 100 capacity or more", 90, _clean_when_big),
        ("trio", "Build solar, wind and hydro in one run", 3,
         lambda s: sum(1 for t in RENEWABLE_TYPES if s.cumulative_built[t])),
        ("out", "Run 100 capacity with no fossil plants", 100,
         lambda s: int(s.total_capacity()) if s.fossil_share() == 0 else 0),
        ("calm", "Go 10 rounds with no brownout or damage", 10, lambda s: s.best_clean_streak),
        ("long", "Reach round 20", 20, lambda s: s.round_number),
    )),
}
HIGHLIGHT_IDS = ("capacity-display", "demand-display", "streak-display", "funds-display", "fossil-share-display",
                 "emissions-display")


def goal_done(style, goal_id):
    return book_get(f"style:{style}:{goal_id}") > 0


def style_progress(style):
    goals = STYLES[style][3]
    return sum(1 for goal in goals if goal_done(style, goal[0])), len(goals)


@on_after_action
def record_styles():
    state = runstate.state
    if not recording(state):
        return
    for style, (_name, _badge, _ids, goals) in STYLES.items():
        for goal_id, _text, need, have in goals:
            if have(state) >= need:
                book_set(f"style:{style}:{goal_id}", 1)


def chosen_style():
    value = book_get("pref:style")
    names = list(STYLES)
    return names[int(value) - 1] if 0 < value <= len(names) else ""


@notice
def highlight_numbers():
    """No line of its own: it marks the chosen style's numbers on each redraw."""
    from js import document  # noqa: PLC0415
    style = chosen_style()
    lit = STYLES[style][2] if style else ()
    for element_id in HIGHLIGHT_IDS:
        element = document.getElementById(element_id)
        if element_id in lit:
            element.classList.add("style-highlight")
        else:
            element.classList.remove("style-highlight")
    return ""


def styles_body():
    chosen = chosen_style()
    out = para("Pick a style to highlight its numbers on the dashboard. It changes nothing else: every goal in all three "
               "lists can be done in any order, whichever you pick.")
    for style, (name, badge, _ids, goals) in STYLES.items():
        done, total = style_progress(style)
        out += f'<h4>{name}: {done} of {total}{" · " + badge + " earned" if done == total else ""}</h4>'
        out += btn("style-pick", "Highlighting these numbers" if chosen == style else f"Highlight {name} numbers", style,
                   pressed=chosen == style)
        out += "<ul>" + "".join(
            f"<li>{'✔' if goal_done(style, goal_id) else '○'} {text}"
            + ("" if goal_done(style, goal_id) else f" ({min(need, have(runstate.state))} of {need})") + "</li>"
            for goal_id, text, need, have in goals) + "</ul>"
    return out


def _pick(arg, value):
    names = list(STYLES)
    if arg in names:
        book_put("pref:style", None if chosen_style() == arg else names.index(arg) + 1)


panel("styles-panel", "deck-goals", "Operator styles", styles_body, actions={"style-pick": _pick},
      summary=lambda: "Operator styles (" + ", ".join(
          f"{STYLES[s][0]} {style_progress(s)[0]}/{style_progress(s)[1]}" for s in STYLES) + ")")
