"""GI-8 District Planner: a separate, optional puzzle. Place homes blocks, schools and clinics on a small lot; what
stands beside what scores. It never touches the region, the save, achievements or bests of the main game; each lot's
layout and best score stay in this browser."""

import json

from js import document

import drift_runstate as runstate
from drift_pages import _read_local_storage_item, _write_local_storage_item

DISTRICT_STORAGE_KEY = "drift-district-v1"
# kind -> (name, letter, rows, columns, how many the kit holds)
DISTRICT_PIECES = {
    "homes": ("Homes block", "H", 1, 2, 5),
    "school": ("School", "S", 2, 2, 2),
    "clinic": ("Clinic", "C", 2, 1, 2),
}
DISTRICT_ROWS, DISTRICT_COLUMNS = 5, 6
# site id -> (name, cells nothing can be built on, what they are)
DISTRICT_SITES = {
    "flat": ("Open lot", (), ""),
    "river": ("River bend", ((0, 3), (1, 3), (2, 2), (3, 2)), "the river"),
    "hill": ("Hill corner", ((0, 0), (0, 1), (1, 0), (4, 5)), "steep ground"),
}
HOMES_POINTS, SCHOOL_POINTS, CLINIC_POINTS, HUB_POINTS = 10, 6, 4, 5


def _blank():
    return {"site": "flat", "pick": "homes", "turned": False, "layouts": {}, "best": {}}


def piece_cells(kind, row, column, turned):
    _name, _letter, rows, columns, _count = DISTRICT_PIECES[kind]
    if turned:
        rows, columns = columns, rows
    return [(row + r, column + c) for r in range(rows) for c in range(columns)]


def fits(site, layout, kind, row, column, turned):
    """True when the piece lies wholly on free, buildable ground and the kit still has one."""
    if sum(1 for p in layout if p[0] == kind) >= DISTRICT_PIECES[kind][4]:
        return False
    taken = set(DISTRICT_SITES[site][1])
    for piece in layout:
        taken.update(piece_cells(*piece))
    return all(
        0 <= r < DISTRICT_ROWS and 0 <= c < DISTRICT_COLUMNS and (r, c) not in taken
        for r, c in piece_cells(kind, row, column, turned)
    )


def clean_layout(site, raw):
    out = []
    for piece in raw if isinstance(raw, list) else []:
        if (isinstance(piece, list) and len(piece) == 4 and piece[0] in DISTRICT_PIECES
                and all(type(n) is int for n in piece[1:3]) and type(piece[3]) is bool and fits(site, out, *piece)):
            out.append(list(piece))
    return out


def _beside(a, b):
    """True when two pieces share an edge."""
    cells = set(piece_cells(*b))
    return any((r + dr, c + dc) in cells for r, c in piece_cells(*a) for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)))


def score_layout(layout):
    """{"score", "homes", "schooled", "cared", "hubs", "services"} for a list of placed pieces."""
    homes = [p for p in layout if p[0] == "homes"]
    services = [p for p in layout if p[0] != "homes"]
    schooled = sum(1 for h in homes if any(s[0] == "school" and _beside(h, s) for s in services))
    cared = sum(1 for h in homes if any(s[0] == "clinic" and _beside(h, s) for s in services))
    hubs = sum(1 for s in services if sum(1 for h in homes if _beside(h, s)) >= 2)
    score = len(homes) * HOMES_POINTS + schooled * SCHOOL_POINTS + cared * CLINIC_POINTS + hubs * HUB_POINTS
    return {"score": score, "homes": len(homes), "schooled": schooled, "cared": cared, "hubs": hubs,
            "services": len(services)}


def district_goals(result):
    """[(text, met)] for the three goals; each needs the whole kit of homes, schools and clinics placed."""
    all_homes = result["homes"] == DISTRICT_PIECES["homes"][4]
    all_services = result["services"] == DISTRICT_PIECES["school"][4] + DISTRICT_PIECES["clinic"][4]
    return [
        ("Every homes block beside a school", all_homes and result["schooled"] == result["homes"]),
        ("Every homes block beside a clinic", all_homes and result["cared"] == result["homes"]),
        ("Every school and clinic beside two homes blocks", all_services and result["hubs"] == result["services"]),
    ]


def load_district():
    data = _blank()
    try:
        raw = json.loads(_read_local_storage_item(DISTRICT_STORAGE_KEY) or "{}")
    except (TypeError, ValueError):
        return data
    if not isinstance(raw, dict):
        return data
    if isinstance(raw.get("site"), str) and raw["site"] in DISTRICT_SITES:
        data["site"] = raw["site"]
    layouts, best = raw.get("layouts"), raw.get("best")
    for site in DISTRICT_SITES:
        if isinstance(layouts, dict):
            data["layouts"][site] = clean_layout(site, layouts.get(site))
        if isinstance(best, dict) and type(best.get(site)) is int and best[site] > 0:
            data["best"][site] = best[site]
    return data


district = load_district()


def _layout():
    return district["layouts"].setdefault(district["site"], [])


def _store():
    _write_local_storage_item(DISTRICT_STORAGE_KEY, json.dumps(district))


def district_action(arg):
    """"pick:<kind>", "turn", "clear", "site:<id>" or "cell:<row>,<column>". Returns the sentence to announce."""
    verb, _, value = arg.partition(":")
    if verb == "pick" and value in DISTRICT_PIECES:
        district["pick"] = value
        message = f"{DISTRICT_PIECES[value][0]} chosen."
    elif verb == "turn":
        district["turned"] = not district["turned"]
        message = "Pieces are turned." if district["turned"] else "Pieces are unturned."
    elif verb == "site" and value in DISTRICT_SITES:
        district["site"] = value
        message = f"{DISTRICT_SITES[value][0]}."
    elif verb == "clear":
        _layout().clear()
        message = "The lot is clear."
    elif verb == "cell":
        message = _press_cell(value)
    else:
        return ""
    _store()
    return message


def _press_cell(value):
    """An occupied cell clears its piece; a free one takes the chosen piece with its top left corner there."""
    try:
        row, column = (int(part) for part in value.split(","))
    except ValueError:
        return ""
    layout = _layout()
    for piece in layout:
        if (row, column) in piece_cells(*piece):
            layout.remove(piece)
            return f"{DISTRICT_PIECES[piece[0]][0]} removed."
    kind, turned = district["pick"], district["turned"]
    if not fits(district["site"], layout, kind, row, column, turned):
        if sum(1 for p in layout if p[0] == kind) >= DISTRICT_PIECES[kind][4]:
            return f"Every {DISTRICT_PIECES[kind][0].lower()} in the kit is already placed."
        return "It does not fit there. Pick its top left square, or turn the piece."
    layout.append([kind, row, column, turned])
    result = score_layout(layout)
    district["best"][district["site"]] = max(result["score"], district["best"].get(district["site"], 0))
    return f"{DISTRICT_PIECES[kind][0]} placed. District score {result['score']}."


def _button(act, text, pressed=None, extra=""):
    state = "" if pressed is None else f' aria-pressed="{"true" if pressed else "false"}"'
    active = " active" if pressed else ""
    return f'<button type="button" class="secondary{active}" data-act="district:{act}"{state}{extra}>{text}</button>'


def _grid_html():
    site, layout = district["site"], _layout()
    held = {}
    for piece in layout:
        for cell in piece_cells(*piece):
            held[cell] = piece[0]
    out = []
    for row in range(DISTRICT_ROWS):
        for column in range(DISTRICT_COLUMNS):
            where = f"Row {row + 1}, column {column + 1}"
            if (row, column) in DISTRICT_SITES[site][1]:
                out.append(f'<span class="district-cell district-blocked" role="img" aria-label="{where}: '
                           f'{DISTRICT_SITES[site][2]}">~</span>')
                continue
            kind = held.get((row, column))
            letter = DISTRICT_PIECES[kind][1] if kind else ""
            what = DISTRICT_PIECES[kind][0] + ", press to remove" if kind else "empty"
            out.append(f'<button type="button" class="district-cell district-{kind or "empty"}" '
                       f'data-act="district:cell:{row},{column}" aria-label="{where}: {what}">{letter}</button>')
    return f'<div class="district-grid">{"".join(out)}</div>'


def render_district():
    open_now = runstate.district_open
    document.getElementById("district-toggle-button").innerText = (
        "Hide District Planner" if open_now else "\U0001f3d8\ufe0f District Planner")
    document.getElementById("district-panel").hidden = not open_now
    if not open_now:
        return
    layout = _layout()
    result = score_layout(layout)
    sites = "".join(_button(f"site:{s}", name, s == district["site"]) for s, (name, _b, _w) in DISTRICT_SITES.items())
    kit = "".join(
        _button(f"pick:{kind}", f"{letter}: {name} ({count - sum(1 for p in layout if p[0] == kind)} left)",
                kind == district["pick"])
        for kind, (name, letter, _r, _c, count) in DISTRICT_PIECES.items()
    )
    goals = "".join(f"<li>{'✓' if met else '○'} {text}{' (met)' if met else ''}</li>" for text, met in district_goals(result))
    best = district["best"].get(district["site"], 0)
    document.getElementById("district-body").innerHTML = (
        f'<p class="panel-note">A side puzzle: it never changes your region. A homes block scores {HOMES_POINTS}, '
        f"+{SCHOOL_POINTS} beside a school, +{CLINIC_POINTS} beside a clinic; a school or clinic beside two homes blocks "
        f"adds {HUB_POINTS}. Beside means sharing an edge.</p>"
        f'<div class="decision-buttons">{sites}</div><div class="decision-buttons">{kit}'
        f"{_button('turn', 'Turn pieces', district['turned'])}{_button('clear', 'Clear the lot')}</div>"
        f"{_grid_html()}"
        f'<p class="comparison-message">District score {result["score"]} (best on this lot {best}).</p><ul>{goals}</ul>'
    )
