"""Orbit Maths -- the sheets put together: five stages of eight, looked up by id. Each sheet is stamped with its stage (0 to 4) and number (1 to 8)."""

import check
import sheets_s1

STAGES = (
    {"name": "Pad", "blurb": "Ratios, proportions and mixing: getting the tanks and fittings right.", "part": "launch mount"},
)
_GROUPS = (sheets_s1.SHEETS,)


def _stamp():
    out = []
    for stage, group in enumerate(_GROUPS):
        for number, sheet in enumerate(group, 1):
            sheet["stage"], sheet["number"] = stage, number
            out.append(sheet)
    return out


ALL = _stamp()
BY_ID = {s["id"]: s for s in ALL}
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
