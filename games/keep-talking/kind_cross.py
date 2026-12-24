"""Plate Crossing: walk a flooded floor from the sill to the hatch, stepping only on plates that will hold.

Panel: a 4 by 4 floor of marked plates, where you start and where the hatch is. Manual: which marks will hold, and whether two plates in a row may share a mark.
Exactly one route that never revisits a plate obeys the rules. Answer: the moves as U, D, L, R letters."""

import words

KIND = "cross"
NAME = "Plate Crossing"
SIZE = 4
MOVES = (("U", -1, 0), ("D", 1, 0), ("L", 0, -1), ("R", 0, 1))
MOVE_WORDS = {"U": "up", "D": "down", "L": "left", "R": "right"}


def neighbours(cell):
    r, c = divmod(cell, SIZE)
    for letter, dr, dc in MOVES:
        rr, cc = r + dr, c + dc
        if 0 <= rr < SIZE and 0 <= cc < SIZE:
            yield letter, rr * SIZE + cc


def solve(panel, manual, limit=3):
    """Every simple route (move strings) the rules allow, up to `limit`."""
    safe = set(manual["safe"])
    grid, start, hatch = panel["grid"], panel["start"], panel["hatch"]
    out = []

    def walk(cell, seen, moves, last):
        for letter, nxt in neighbours(cell):
            if nxt in seen or len(out) >= limit:
                continue
            if nxt == hatch:
                out.append(moves + letter)
                continue
            mark = grid[nxt]
            if mark not in safe or (manual["no_repeat"] and mark == last):
                continue
            seen.add(nxt)
            walk(nxt, seen, moves + letter, mark)
            seen.discard(nxt)

    walk(start, {start}, "", None)
    return out


def _path(rng, start, hatch):
    """A random simple walk from start to hatch, as (cells, moves)."""
    while True:
        cells, moves, cell = [start], "", start
        while cell != hatch and len(cells) <= 10:
            steps = [(letter, n) for letter, n in neighbours(cell) if n not in cells]
            if not steps:
                break
            letter, cell = rng.choice(steps)
            cells.append(cell)
            moves += letter
        if cell == hatch and 4 <= len(moves) <= 9:
            return cells, moves


ALL_MANUALS = tuple({"safe": [a, b], "no_repeat": r} for i, a in enumerate(words.PLATE_MARKS) for b in words.PLATE_MARKS[i + 1:] for r in (False, True))


def panel_could_fool(panel, answer):
    """True when some other sheet would give this same floor a different single route, so the panel alone cannot work it out."""
    return any(len(found) == 1 and found[0] != answer for found in (solve(panel, man, limit=2) for man in ALL_MANUALS))


def generate(rng):
    while True:
        start = (SIZE - 1) * SIZE + rng.below(SIZE)
        hatch = rng.below(SIZE)
        safe = sorted(rng.sample(words.PLATE_MARKS, 2), key=words.PLATE_MARKS.index)
        no_repeat = rng.chance(0.5)
        manual = {"safe": safe, "no_repeat": no_repeat}
        for _ in range(30):
            cells, moves = _path(rng, start, hatch)
            grid = [rng.choice(words.PLATE_MARKS) for _ in range(SIZE * SIZE)]
            first = rng.below(2)
            for n, cell in enumerate(cells[1:-1]):
                grid[cell] = safe[(first + n) % 2] if no_repeat else rng.choice(safe)
            grid[start] = grid[hatch] = ""
            panel = {"grid": grid, "start": start, "hatch": hatch}
            if solve(panel, manual) == [moves] and panel_could_fool(panel, moves):
                return {"kind": KIND, "panel": panel, "manual": manual, "answer": moves}


def view_panel(m):
    return dict(m["panel"], grid=list(m["panel"]["grid"]), size=SIZE)


def rule_lines(manual):
    lines = ["Only plates marked {%s} or {%s} will hold your weight." % tuple(manual["safe"])]
    if manual["no_repeat"]:
        lines.append("Never step onto a plate with the same mark as the one you are standing on.")
    else:
        lines.append("Two plates in a row may share a mark.")
    return lines


def view_manual(m):
    return [{"title": "Crossing the floor", "lines": rule_lines(m["manual"]), "list": []},
            {"title": "Moving", "lines": ["Move up, down, left or right, one plate at a time, and never onto a plate twice. The sill you start on and the hatch "
                                          "have no mark and always hold."], "list": []}]


def entry(m):
    return {"type": "moves", "label": "Which way do you walk?", "options": [{"value": k, "text": MOVE_WORDS[k].capitalize()} for k in "ULDR"]}


def answer_words(answer):
    return "Walk %s." % ", ".join(MOVE_WORDS[ch] for ch in answer)


def parts_right(answer, given):
    n = 0
    for a, b in zip(answer, given or ""):
        if a != b:
            break
        n += 1
    return n, len(answer)


def _place(cell):
    r, c = divmod(cell, SIZE)
    return "row %d, column %d" % (r + 1, c + 1)


def questions(m, seat):
    if seat == "manual":
        p = m["panel"]
        out = [("ends", "Where do we start, and where is the hatch?",
                "You are on %s. The hatch is on %s. Rows count from the top, columns from the left." % (_place(p["start"]), _place(p["hatch"])))]
        for r in range(SIZE):
            row = []
            for c in range(SIZE):
                cell = r * SIZE + c
                row.append("{%s}" % p["grid"][cell] if p["grid"][cell] else ("the sill" if cell == p["start"] else "the hatch"))
            out.append(("row%d" % r, "What is on row %d?" % (r + 1), "Row %d, left to right: %s." % (r + 1, ", ".join(row))))
        return out
    lines = rule_lines(m["manual"])
    return [("safe", "Which plates hold?", lines[0]), ("repeat", "Anything else I should avoid?", lines[1])]


def hints(m, seat, pair):
    nudge = "Cross out every plate that will not hold before you look for a way through."
    hint = "The first step is %s." % MOVE_WORDS[m["answer"][0]]
    if not pair:
        return nudge, "%s %s" % (rule_lines(m["manual"])[0], hint), [answer_words(m["answer"])]
    if seat == "panel":
        p = m["panel"]
        rows = ["row %d: %s" % (r + 1, ", ".join("{%s}" % x if x else "blank" for x in p["grid"][r * SIZE:(r + 1) * SIZE])) for r in range(SIZE)]
        return nudge, "Read the floor out one row at a time.", ["Your half: start %s, hatch %s; %s." % (_place(p["start"]), _place(p["hatch"]), "; ".join(rows))]
    return nudge, "Read your partner which plates hold.", ["Your half: %s" % " ".join(rule_lines(m["manual"]))]
