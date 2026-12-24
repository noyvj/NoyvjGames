"""Query the Archive -- the thirty-six request slips, six shelves of six. A slip is data:

  id      "c<shelf>s<drawer>"           title, ask (the request in plain words), wants (the columns and the order, so there is one reading)
  tables  the tables it is about        ref (the model answer, run to make the expected table)
  ordered True when the slip asks for an order            near (plausible wrong answers, each of which the tests prove is turned down)
  hint    the clause to use             note (one line the Archive remembers, shown once the slip is filed)

Every slip is open from the start; the numbering is only a suggestion.
"""

import slips_1
import slips_2
import slips_3
import slips_4
import slips_5
import slips_6

SHELVES = (
    {"number": 1, "name": "Looking", "line": "SELECT and FROM: ask for columns from a table.", "slips": slips_1.SLIPS},
    {"number": 2, "name": "Filtering", "line": "WHERE, AND, OR, LIKE: keep only the rows you want.", "slips": slips_2.SLIPS},
    {"number": 3, "name": "Ordering", "line": "ORDER BY, LIMIT, DISTINCT: put the rows in order.", "slips": slips_3.SLIPS},
    {"number": 4, "name": "Counting", "line": "COUNT, SUM, AVG, MIN, MAX: one number from many rows.", "slips": slips_4.SLIPS},
    {"number": 5, "name": "Grouping", "line": "GROUP BY and HAVING: one answer for each group.", "slips": slips_5.SLIPS},
    {"number": 6, "name": "Joining", "line": "JOIN two tables, ask inside a question, find empty cells.", "slips": slips_6.SLIPS},
)


def _all():
    out = []
    for shelf in SHELVES:
        for drawer, slip in enumerate(shelf["slips"], 1):
            full = dict(slip)
            full.update({"shelf": shelf["number"], "drawer": drawer, "ordered": bool(slip.get("ordered"))})
            out.append(full)
    return tuple(out)


ALL = _all()
BY_ID = {s["id"]: s for s in ALL}
IDS = tuple(s["id"] for s in ALL)
TOTAL = len(ALL)


def on_shelf(number):
    return [s for s in ALL if s["shelf"] == number]
