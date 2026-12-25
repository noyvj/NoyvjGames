"""R4-PI-24: chart-reading puzzles. Two compass bearings and one depth sounding fix where the lighthouse stands.
Eight hand-checked charts, six squares across; tap a square and Check. Close (one square off) counts, nothing is timed
and there is no luck. The places are invented; north is the top of the chart."""

import math

from tide_keep import button, has_keep, keep_add, keep_ids, note, section

SIZE = 6
TOLERANCE = 15  # degrees either side of a reading
# (name, (landmark A, square), (landmark B, square), answer square, bearing from A, bearing from B, depths row by row)
CHARTS = (
    ("Home Bay", ("the chapel", 0), ("the net shed", 5), 8, 115, 250, "124348125376114546144375142677122656"),
    ("Gull Sound", ("the watch hut", 30), ("the old mast", 5), 9, 35, 245, "225376322676115375324666244456122658"),
    ("Salt Narrows", ("the chapel", 1), ("the kiln", 24), 22, 135, 75, "114458132456134546235457324466113456"),
    ("Kettle Reach", ("the net shed", 35), ("the flagpole", 6), 14, 315, 115, "135456124658323675244567134355133358"),
    ("Cormorant Deep", ("the kiln", 2), ("the watch hut", 33), 19, 200, 315, "243658314475123575313678215356112668"),
    ("Long Shoal", ("the chapel", 0), ("the old mast", 29), 27, 145, 270, "333655322455123476135456122348325557"),
    ("North Stair", ("the flagpole", 31), ("the net shed", 4), 13, 0, 235, "134668123456222445133347325455223465"),
    ("Widow's Elbow", ("the watch hut", 12), ("the kiln", 3), 28, 115, 165, "222466324565323365132666223375143458"),
)
_ui = {"chart": 0, "pick": None, "said": ""}


def bearing(from_square, to_square):
    """Compass degrees from one square to another; north is the top row."""
    east = to_square % SIZE - from_square % SIZE
    north = from_square // SIZE - to_square // SIZE
    return round(math.degrees(math.atan2(east, north))) % 360


def agrees(a, b):
    return abs((a - b + 180) % 360 - 180) <= TOLERANCE


def depth(chart, square):
    return int(chart[6][square])


def fits(chart):
    """Every square that matches both bearings and the sounding (a test proves there is exactly one per chart)."""
    (_na, a), (_nb, b) = chart[1], chart[2]
    return [s for s in range(SIZE * SIZE) if s not in (a, b) and agrees(bearing(a, s), chart[4])
            and agrees(bearing(b, s), chart[5]) and depth(chart, s) == depth(chart, chart[3])]


def check(chart, square):
    """(solved, sentence) for a chosen square."""
    answer = chart[3]
    if square == answer:
        return True, "Exactly there. The lamp is lit."
    if max(abs(square // SIZE - answer // SIZE), abs(square % SIZE - answer % SIZE)) == 1:
        return True, (f"Close enough: the light stands at row {answer // SIZE + 1}, column {answer % SIZE + 1}, "
                      "one square from yours.")
    (name_a, a), (name_b, b) = chart[1], chart[2]
    return False, (f"Not quite. From {name_a} your square bears {bearing(a, square):03d}\u00b0 and from {name_b} "
                   f"{bearing(b, square):03d}\u00b0, with {depth(chart, square)} m of water. Try again.")


def _cell(chart, square, solved):
    row, col = divmod(square, SIZE)
    (name_a, a), (name_b, b) = chart[1], chart[2]
    where = f"Row {row + 1}, column {col + 1}"
    if square in (a, b):
        letter, name = ("A", name_a) if square == a else ("B", name_b)
        return f'<span class="chart-cell chart-cell--land" role="img" aria-label="{where}: {letter}, {name}">{letter}</span>'
    chosen = _ui["pick"] == square
    light = solved and square == chart[3]
    face = f"{'&#9728; ' if light else '&#9733; ' if chosen else ''}{depth(chart, square)}"
    return button("charts", "pick", face, arg=square, pressed=chosen, cls="secondary chart-cell",
                  title=f"{where}: {depth(chart, square)} metres{', the lighthouse' if light else ''}{', chosen' if chosen else ''}")


def charts_body(state):
    index = _ui["chart"]
    chart = CHARTS[index]
    name, (name_a, _a), (name_b, _b), _answer, deg_a, deg_b, _depths = chart
    solved = has_keep("charts", str(index))
    tabs = "".join(button("charts", "chart", ("\u2713 " if has_keep("charts", str(i)) else "") + str(i + 1), arg=i,
                          pressed=i == index, title=f"Chart {i + 1}: {c[0]}") for i, c in enumerate(CHARTS))
    cells = "".join(_cell(chart, s, solved) for s in range(SIZE * SIZE))
    return (f'<div class="hb-row" role="group" aria-label="Chart">{tabs}</div>'
            + note(f"<strong>{name}</strong>: the light bears {deg_a:03d}\u00b0 from A ({name_a}) and {deg_b:03d}\u00b0 "
                   f"from B ({name_b}). The leadline found {depth(chart, chart[3])} m of water under it.")
            + note("North is up: 000\u00b0 north, 090\u00b0 east, 180\u00b0 south, 270\u00b0 west. Bearings are within "
                   f"{TOLERANCE}\u00b0. The numbers on the chart are depths in metres.")
            + f'<div class="chart-board" style="--chart-cols:{SIZE}" role="group" aria-label="Sea chart">{cells}</div>'
            + f'<div class="hb-row">{button("charts", "check", "Check", off=_ui["pick"] is None)}</div>'
            + (note(_ui["said"]) if _ui["said"] else "")
            + note(f"Charts read: {len(keep_ids('charts'))} of {len(CHARTS)}."))


def charts_act(state, name, arg):
    if name == "chart" and arg.isdigit() and int(arg) < len(CHARTS):
        _ui.update(chart=int(arg), pick=None, said="")
        return f"Chart {int(arg) + 1}: {CHARTS[int(arg)][0]}."
    chart = CHARTS[_ui["chart"]]
    if name == "pick" and arg.isdigit() and int(arg) < SIZE * SIZE and int(arg) not in (chart[1][1], chart[2][1]):
        _ui.update(pick=int(arg), said="")
        return f"Row {int(arg) // SIZE + 1}, column {int(arg) % SIZE + 1} chosen."
    if name != "check" or _ui["pick"] is None:
        return ""
    solved, _ui["said"] = check(chart, _ui["pick"])
    if solved:
        keep_add("charts", str(_ui["chart"]))
    return _ui["said"]


section("charts", "puzzles", "Chart reading", "Two bearings and a depth: tap where the lighthouse stands.", charts_body,
        charts_act)
