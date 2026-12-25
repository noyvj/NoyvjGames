"""R4-PI-8: a friend's saved harbour as your sister settlement, to compare choices. No chat and nothing is sent: the page
reads the one save code you type (harbour.js) and only a few checked numbers from it are kept."""

import json

from tide_bridge import _clamped_int, _finite_number
from tide_keep import button, field, hset, note, section

# label, key, how to show it
_ROWS = (
    ("Season", "season", "{:.0f}"), ("Funds", "funds", "{:.0f}"), ("Output units", "output", "{:.0f}"),
    ("Reduction units", "reduction", "{:.0f}"), ("Adaptation units", "adaptation", "{:.0f}"), ("Ocean acidity", "acidity", "{:.1f}"),
    ("Sea level", "sea_level", "{:.0f}"), ("Cumulative damage", "damage", "{:.0f}"), ("People", "population", "{:.0f}"),
)


def friend_summary(data):
    """The few numbers compared, from a saved game's data; None when it does not look like a Tide save."""
    if not isinstance(data, dict):
        return None
    capacity = data.get("capacity")
    if not isinstance(capacity, dict) or not _finite_number(data.get("season"), 1, 10**6):
        return None
    out = {"season": float(data["season"])}
    for key, value in (("funds", data.get("funds")), ("acidity", data.get("acidity")), ("sea_level", data.get("sea_level")),
                       ("damage", data.get("cumulative_damage")), ("population", data.get("population"))):
        out[key] = float(value) if _finite_number(value, 0, 10**9) else 0.0
    for key in ("output", "reduction", "adaptation"):
        out[key] = float(_clamped_int(capacity.get(key), 0, 10**5))
    return out


def _clean_friend(value):
    if not isinstance(value, dict):
        return {}
    keys = {key for _l, key, _f in _ROWS}
    if set(value) != keys or not all(_finite_number(value[k], 0, 10**9) for k in keys):
        return {}
    return {k: float(value[k]) for k in keys}


field("friend", {}, _clean_friend)


def mine(state):
    return friend_summary({"season": state.season, "funds": state.funds, "acidity": state.acidity, "sea_level": state.sea_level,
                           "cumulative_damage": state.cumulative_damage, "population": state.population, "capacity": state.capacity})


def set_friend(state, save_json):
    """Called by the page with the friend's save data as JSON text. Returns a sentence."""
    try:
        summary = friend_summary(json.loads(str(save_json)))
    except ValueError:
        summary = None
    if summary is None:
        return "That code does not hold a Tide harbour."
    hset(state, "friend", summary)
    return "Your friend's harbour is now your sister settlement. Open this panel to compare."


def friend_table(state):
    friend = state.harbour.get("friend")
    if not friend:
        return note("No sister settlement yet.")
    own = mine(state)
    rows = "".join(f"<tr><th scope=\"row\">{label}</th><td>{fmt.format(own[key])}</td><td>{fmt.format(friend[key])}</td></tr>"
                   for label, key, fmt in _ROWS)
    walls = friend["adaptation"] - own["adaptation"]
    tip = ("Your friend has built more sea defence than you." if walls > 0
           else "You have built more sea defence than your friend." if walls < 0 else "You have built the same sea defence.")
    return (f'<table class="hb-table"><thead><tr><th scope="col">Measure</th><th scope="col">You</th><th scope="col">Friend</th></tr></thead>'
            f"<tbody>{rows}</tbody></table>" + note(tip) + f'<div class="hb-row">{button("friend", "forget", "Forget this sister settlement")}</div>')


def friend_body(state):
    return ('<label for="friend-code">Friend\'s save code</label><div class="hb-row">'
            '<input id="friend-code" type="text" maxlength="60" autocomplete="off">'
            '<button type="button" class="secondary" data-friend-load="1">Load it</button></div>'
            '<p class="comparison-message" id="friend-status" role="status"></p>' + friend_table(state))


def friend_act(state, name, arg):
    hset(state, "friend", {})
    return "Sister settlement forgotten."


section("friend", "life", "A friend's harbour", "Type a friend's save code to compare your choices side by side. Read only, no chat.", friend_body, friend_act)
