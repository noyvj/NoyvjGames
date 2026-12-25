"""R4-PI-22: wreck sites. One free survey each season on a square of the sea chart. Six invented wrecks lie on fixed
squares, each with three things to bring up. No real ships, no luck: an empty square says how far off the nearest
unfound wreck is. No town number changes."""

from tide_keep import button, c_ids, c_int, field, hget, hset, keep_add, keep_ids, note, section

COLS, ROWS = 5, 4
# (id, square, name, a quiet line, three things)
WRECKS = (
    ("nettle", 2, "The Nettle", "A herring boat that was tied up one autumn and simply never untied.",
     (("bell", "a small brass bell"), ("net", "a mended net needle"), ("cup", "a blue tin cup"))),
    ("lamp", 9, "The Long Lamp", "A supply boat. Its lantern is still hanging, upright, on the sand.",
     (("lantern", "a green glass lantern"), ("ledger", "a ledger gone soft"), ("key", "a key for no known door"))),
    ("sisters", 10, "The Three Aunts", "A ferry that carried the school to the far shore for one summer only.",
     (("slate", "a child's slate"), ("boot", "one red boot"), ("whistle", "a tin whistle"))),
    ("salt", 13, "The Saltmother", "Her hold still smells of the salt she carried, or seems to.",
     (("scoop", "a wooden salt scoop"), ("coin", "a worn token"), ("shawl", "a knot of blue wool"))),
    ("quiet", 16, "The Quiet Margaret", "A pilot cutter. Someone folded the sails neatly before leaving.",
     (("glass", "a cracked spyglass"), ("chart", "a rolled chart"), ("spoon", "a silver spoon"))),
    ("owl", 19, "The Barn Owl", "A night fisher. The mooring line is cut clean and coiled.",
     (("hook", "a hand-forged hook"), ("button", "a horn button"), ("jar", "a stoppered jar with air in it"))),
)
SITE_BY_SQUARE = {w[1]: w for w in WRECKS}
ITEM_COUNT = sum(len(w[4]) for w in WRECKS)
_ui = {"said": "", "open": ""}


def clean_survey(raw):
    """{"season": last season a survey was spent, "tiles": [squares surveyed in this run]}."""
    if not isinstance(raw, dict):
        return {}
    tiles = c_ids(range(COLS * ROWS))(raw.get("tiles"))
    season = c_int(1, 100000, 0)(raw.get("season"))
    return {"season": season, "tiles": tiles} if season and tiles else {}


field("wreck", {}, clean_survey)


def surveyed(state):
    return list(hget(state, "wreck").get("tiles", []))


def found(state):
    """Sites found now or in an earlier run (the shelf remembers)."""
    have = keep_ids("wrecks")
    tiles = surveyed(state)
    return [w for w in WRECKS if w[0] in have or w[1] in tiles]


def can_survey(state):
    return hget(state, "wreck").get("season") != state.season


def steps_to_nearest(state, square):
    """Squares (up, down, left or right) to the nearest wreck not yet found, or None."""
    known = {w[0] for w in found(state)}
    row, col = divmod(square, COLS)
    gaps = [abs(row - w[1] // COLS) + abs(col - w[1] % COLS) for w in WRECKS if w[0] not in known]
    return min(gaps) if gaps else None


def survey(state, square):
    if not (0 <= square < COLS * ROWS) or not can_survey(state) or square in surveyed(state):
        return ""
    if square in {w[1] for w in found(state)}:
        return ""
    hset(state, "wreck", {"season": state.season, "tiles": surveyed(state) + [square]})
    site = SITE_BY_SQUARE.get(square)
    if site is not None:
        keep_add("wrecks", site[0])
        _ui["open"] = site[0]
        return f"A wreck: {site[2]}."
    away = steps_to_nearest(state, square)
    return "Sand only." if away is None else f"Sand only. The nearest wreck is {away} square{'s' if away != 1 else ''} away."


def wreck_body(state):
    known = {w[1]: w for w in found(state)}
    tiles = surveyed(state)
    ready = can_survey(state) and len(known) < len(WRECKS)
    cells = []
    for square in range(COLS * ROWS):
        row, col = divmod(square, COLS)
        where = f"Row {row + 1}, column {col + 1}"
        if square in known:
            cells.append(button("wreck", "open", "\u2693", arg=known[square][0], cls="secondary chart-cell",
                                title=f"{where}: {known[square][2]}. Look at it."))
        elif square in tiles:
            away = steps_to_nearest(state, square)
            mark = "\u00b7" if away is None else str(away)
            words = "sand" if away is None else f"sand, nearest wreck {away} away"
            cells.append(f'<span class="chart-cell chart-cell--sand" role="img" aria-label="{where}: {words}">{mark}</span>')
        else:
            cells.append(button("wreck", "survey", "?", arg=square, off=not ready, cls="secondary chart-cell",
                                title=f"{where}: unsurveyed. Survey it."))
    detail = ""
    site = next((w for w in known.values() if w[0] == _ui["open"]), None)
    if site is not None:
        sid, _square, name, line, things = site
        have = keep_ids("salvage")
        rows = "".join(
            note(f"\u2713 {label.capitalize()}.") if f"{sid}.{item}" in have
            else f'<div class="hb-row">{button("wreck", "lift", f"Bring up {label}", arg=f"{sid}.{item}")}</div>'
            for item, label in things)
        detail = f'<div class="jar-card">{note(f"<strong>{name}</strong>. {line}")}{rows}</div>'
    status = ("All six wrecks are on the chart." if len(known) == len(WRECKS)
              else "One survey is ready." if ready else "This season's survey is spent. Another next season.")
    return (note(f"{status} A number is how many squares away the nearest unfound wreck lies.")
            + f'<div class="chart-board" role="group" aria-label="Survey chart">{"".join(cells)}</div>'
            + (note(_ui["said"]) if _ui["said"] else "") + detail
            + note(f"Wrecks found: {len(keep_ids('wrecks'))} of {len(WRECKS)}. Things brought up: "
                   f"{len(keep_ids('salvage'))} of {ITEM_COUNT}."))


def wreck_act(state, name, arg):
    if name == "survey" and arg.isdigit():
        _ui["said"] = survey(state, int(arg))
    elif name == "open" and any(w[0] == arg for w in found(state)):
        _ui.update(open="" if _ui["open"] == arg else arg, said="")
    elif name == "lift":
        sid, _, item = arg.partition(".")
        site = next((w for w in found(state) if w[0] == sid), None)
        label = next((label for i, label in site[4] if i == item), None) if site else None
        if label is None or not keep_add("salvage", arg):
            return ""
        _ui["said"] = f"Up comes {label}."
    else:
        return ""
    return _ui["said"]


section("wreck", "shelves", "Wreck sites", "Survey one square each season and salvage what the old boats left.",
        wreck_body, wreck_act)
