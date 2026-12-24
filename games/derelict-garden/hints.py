"""Derelict Garden -- the hint ladder (Nudge, Hint, Answer) and, on Easy, the squares that would help. Nothing here is ever shown unasked, except
Easy's squares, which the player chose by picking Easy."""

import plants
import rules

NEEDS_OF = {p["id"]: p["needs"] for p in plants.ALL}


def cap(level):
    """Hard has no Answer rung."""
    return 2 if level == "hard" else 3


def square_words(board, cell):
    r, c = rules.row_col(board["size"], cell)
    return "row %d, column %d" % (r + 1, c + 1)


def most_demanding(judged):
    """The index of the plant that asks the most among those still wanting something, or None."""
    open_rows = [i for i, row in enumerate(judged) if not all(row["met"])]
    if not open_rows:
        return None
    return max(open_rows, key=lambda i: (len(judged[i]["needs"]), judged[i]["met"].count(False), -i))


def wrong_items(board, placed):
    """(cell, item) pairs of the stored layout that are not on the board yet."""
    return [(cell, item) for cell, item in sorted(board["answer"].items()) if placed.get(cell) != item]


def suggestion(board, placed, judged):
    """The one ghost for the Hint rung: it serves the most demanding plant if it can."""
    missing = wrong_items(board, placed)
    if not missing:
        return None
    index = most_demanding(judged)
    if index is not None:
        pid = judged[index]["plant"]
        for cell, item in missing:
            if item == rules.pot_item(pid):
                return (cell, item)
        answer_rows = rules.judge(board, board["answer"], NEEDS_OF)
        home = answer_rows[index]["cell"]
        wanted = {rules.NEED_FIXTURE.get(n) for n, ok in zip(judged[index]["needs"], judged[index]["met"]) if not ok}
        reach = {"lamp": set(rules.light_line(board, home)), "vent": set(rules.row_and_column(board, home))}
        beside = set(rules.neighbours(board["size"], home))
        for cell, item in missing:
            if item in wanted and cell in reach.get(item, beside):
                return (cell, item)
    return missing[0]


def view(board, placed, judged, rung, level):
    rung = min(rung, cap(level))
    out = {"rung": rung, "cap": cap(level), "nudge": "", "hint": "", "answer": "", "ghosts": []}
    if rung >= 1:
        index = most_demanding(judged)
        if index is None:
            out["nudge"] = "Every plant has what it asks for right now."
        else:
            row = judged[index]
            where = "in its pot, waiting for a bed" if row["cell"] is None else "in " + square_words(board, row["cell"])
            out["nudge"] = "%s, %s, asks the most: %s." % (plants.BY_ID[row["plant"]]["name"], where,
                                                          ", ".join(plants.need_word(n) for n in row["needs"]))
    if rung >= 2:
        found = suggestion(board, placed, judged)
        if found is None:
            out["hint"] = "Everything on the board already matches one full-bloom layout."
        else:
            cell, item = found
            out["hint"] = "%s goes in %s." % (item_name(item), square_words(board, cell))
            out["ghosts"] = [[cell, item]]
    if rung >= 3:
        missing = wrong_items(board, placed)
        out["answer"] = "One full-bloom layout is shown as ghosts. Place them puts it on the board." if missing else "That layout is on the board."
        out["ghosts"] = [[cell, item] for cell, item in missing]
    return out


def item_name(item):
    if item.startswith("pot:"):
        return "The pot of " + plants.BY_ID[item[4:]]["name"]
    return "The " + rules.FIXTURE_NAMES[item].lower()


def helpful(board, placed, judged):
    """item -> the free squares where setting it down would meet something still wanted without spoiling anything. Easy only."""
    before = sum(row["met"].count(True) for row in judged if row["cell"] is not None)
    out = {}
    for item in rules.stock(board):
        squares = []
        for cell in range(board["size"] ** 2):
            if cell in placed or not rules.accepts(board, cell, item):
                continue
            trial = dict(placed)
            trial[cell] = item
            after = rules.judge(board, trial, NEEDS_OF)
            spoiled = any(was and not now for a, b in zip(judged, after) if a["cell"] is not None for was, now in zip(a["met"], b["met"]))
            if not spoiled and sum(row["met"].count(True) for row in after if row["cell"] is not None) > before:
                squares.append(cell)
        out[item] = squares
    return out
