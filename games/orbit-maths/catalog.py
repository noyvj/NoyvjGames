"""Orbit Maths -- the sheets put together: five stages of eight, looked up by id. Each sheet is stamped with its stage (0 to 4) and number (1 to 8)."""

import check
import sheets_real
import sheets_s1
import sheets_s2
import sheets_s3
import sheets_s4
import sheets_s5

STAGES = (
    {"name": "Pad", "blurb": "Ratios, proportions and mixing: getting the tanks and fittings right."},
    {"name": "Liftoff", "blurb": "Speed, distance, time and changing units, from the crawl to the climb."},
    {"name": "Burn", "blurb": "Fuel use, masses, push against weight, and one speed step with the factor given."},
    {"name": "Orbit", "blurb": "Laps: how long the circle is, how fast, how often, and a few averages."},
    {"name": "Transfer", "blurb": "Two ideas at once, and the last checks before launch."},
)
_GROUPS = (sheets_s1.SHEETS, sheets_s2.SHEETS, sheets_s3.SHEETS, sheets_s4.SHEETS, sheets_s5.SHEETS)


def _stamp():
    out = []
    for stage, group in enumerate(_GROUPS):
        for number, sheet in enumerate(group, 1):
            sheet["stage"], sheet["number"] = stage, number
            out.append(sheet)
    return out


def _stamp_real():
    for number, sheet in enumerate(sheets_real.SHEETS, 1):
        sheet["stage"], sheet["number"] = -1, number
    return list(sheets_real.SHEETS)


ALL = _stamp()                 # the forty checklist items
REAL = _stamp_real()           # the twelve Real figures sheets
BY_ID = {s["id"]: s for s in ALL + REAL}
TOTAL = len(ALL)
PER_STAGE = 8


def in_stage(stage):
    return [s for s in ALL if s["stage"] == stage]


def solve(sheet):
    """The exact answer of a number sheet, in its unit."""
    return check.solve_expr(sheet["expr"], sheet["givens"], sheet["unit"])


def option_values(sheet):
    return [check.solve_expr(expr, sheet["givens"], unit) for _label, expr, unit in sheet["options"]]


def winner(sheet):
    """The index of the option a pick sheet asks for."""
    values = option_values(sheet)
    best = max(values) if sheet["want"] == "max" else min(values)
    return values.index(best)
