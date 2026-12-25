"""Made for you: R4-PN-10, word flow boards. Join each French word to its English meaning with a path across a 5 by 5
grid; paths cannot cross. A right pair waters its plot. Every layout is stored with one full solution (LAYOUTS), so each
board can be finished.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random

from js import document
from pyodide.ffi import create_proxy

import champ_extras
from champ_extras import ui_button, ui_text
from champ_mine import register_tool, water_words, whole
from champ_model import state
from champ_points import record_practice


SIZE = 5
# each layout: four paths that do not cross (cells numbered 0 to 24, left to right, top to bottom)
LAYOUTS = (
    ((0, 1, 6, 7, 8), (9, 14, 19, 24, 23, 22, 21, 16), (5, 10, 15, 20), (11, 12, 13, 18)),
    ((22, 23, 24, 19, 14, 9, 4, 3), (2, 7, 8, 13, 18, 17, 16), (12, 11, 6, 1, 0), (21, 20, 15, 10, 5)),
    ((2, 3, 8, 13), (23, 24, 19, 14, 9, 4), (18, 17, 12, 7, 6, 1), (11, 10, 5, 0)),
    ((19, 24, 23, 22, 21), (5, 0, 1, 2, 7, 8, 9, 14), (13, 12, 17, 16), (6, 11, 10, 15, 20)),
    ((0, 5, 10, 15), (19, 24, 23, 22, 21, 20), (3, 2, 1, 6, 11, 12), (18, 13, 14, 9, 4)),
    ((12, 17, 18, 23, 24), (6, 7, 8, 9, 14, 19), (16, 11, 10, 5, 0), (15, 20, 21, 22)),
    ((3, 4, 9, 14), (8, 7, 12, 11, 16, 15, 20), (21, 22, 23, 24, 19), (2, 1, 0, 5, 10)),
    ((3, 2, 1, 6), (18, 13, 14, 9, 4), (17, 16, 11, 10, 5, 0), (23, 22, 21, 20, 15)),
)
FRENCH_MAX = 9
ENGLISH_MAX = 10
flow = {"board": 0, "solved": 0, "pairs": [], "ends": {}, "paths": [], "linked": set(), "scored": set(), "pick": None,
        "note": ""}


def neighbours(cell):
    row, column = divmod(cell, SIZE)
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        if 0 <= row + dr < SIZE and 0 <= column + dc < SIZE:
            yield (row + dr) * SIZE + column + dc


def short_words():
    """[(plot_id, french, english)] short enough to sit in a cell, each spelling and meaning once."""
    found, seen = [], set()
    for plot in state.plots:
        if plot.topic_type not in ("vocab", "phrase"):
            continue
        french, english = plot.items[0].get("fr", ""), plot.items[0].get("en", "")
        if not (0 < len(french) <= FRENCH_MAX and 0 < len(english) <= ENGLISH_MAX):
            continue
        if any(mark in french + english for mark in "/([+") or french.lower() in seen or english.lower() in seen:
            continue
        seen.update((french.lower(), english.lower()))
        found.append((plot.plot_id, french, english))
    return found


def new_board(index, rng=None):
    """Set up layout `index`, using planted words first."""
    rng = rng or random.Random()
    words = short_words()
    planted = [w for w in words if state.plots_by_id[w[0]].last_reviewed is not None]
    pairs = rng.sample(planted, 4) if len(planted) >= 4 else planted + rng.sample(
        [w for w in words[:40] if w not in planted], 4 - len(planted))
    layout = LAYOUTS[index % len(LAYOUTS)]
    ends = {}
    for number, path in enumerate(layout):
        first, last = path[0], path[-1]
        if rng.random() < 0.5:
            first, last = last, first
        ends[first] = (number, "fr")
        ends[last] = (number, "en")
    flow.update({"board": index % len(LAYOUTS), "pairs": pairs, "ends": ends, "paths": [[], [], [], []],
                 "linked": set(), "scored": set(), "pick": None, "note": ""})


def _taken(cell, but):
    return any(cell in path for number, path in enumerate(flow["paths"]) if number != but)


def tap(cell):
    """Tap a square: an end starts that pair's path, a free neighbour extends the chosen path, a square already on it
    cuts the path back to there."""
    if not flow["pairs"]:
        return None
    pick = flow["pick"]
    end = flow["ends"].get(cell)
    path = flow["paths"][pick] if pick is not None else []
    if path and cell in path:
        del flow["paths"][pick][path.index(cell) + 1:]
        flow["linked"].discard(pick)
        return "cut"
    if path and pick not in flow["linked"] and cell in neighbours(path[-1]) and not _taken(cell, pick):
        start_side = flow["ends"][path[0]][1]
        if end is None:
            path.append(cell)
            return "drawn"
        if end[1] != start_side:
            return _arrive(pick, cell, end[0])
    if end is not None:
        number = end[0]
        flow["pick"] = number
        flow["paths"][number] = [cell]
        flow["linked"].discard(number)
        flow["note"] = f"Path {number + 1} started. Step square by square to its partner."
        return "start"
    return None


def _arrive(number, cell, other):
    if other != number:
        record_practice("flow", False)
        flow["paths"][number] = []
        flow["pick"] = None
        flow["note"] = "Those two do not mean the same thing. Try another partner."
        return "wrong"
    flow["paths"][number].append(cell)
    flow["linked"].add(number)
    flow["pick"] = None
    plot_id, french, english = flow["pairs"][number]
    flow["note"] = f"{french} = {english}."
    if number not in flow["scored"]:
        flow["scored"].add(number)
        record_practice("flow", True)
        water_words([plot_id], "flow")
    if len(flow["linked"]) == 4:
        flow["solved"] += 1
        flow["note"] += " Board cleared!"
        return "cleared"
    return "linked"


def start_board():
    new_board(flow["solved"])


def cell_text(cell):
    end = flow["ends"].get(cell)
    if end is not None:
        word = flow["pairs"][end[0]][1 if end[1] == "fr" else 2]
        return f"✓ {word}" if end[0] in flow["linked"] else word
    for number, path in enumerate(flow["paths"]):
        if cell in path:
            return str(number + 1)
    return ""


def _cell_label(cell):
    row, column = divmod(cell, SIZE)
    end = flow["ends"].get(cell)
    text = cell_text(cell)
    what = f"{'French' if end[1] == 'fr' else 'English'} {text}" if end else (f"path {text}" if text else "empty")
    return f"Row {row + 1}, column {column + 1}: {what}"


def _on_arrow(event):
    """Arrow keys move between squares."""
    step = {"ArrowUp": -SIZE, "ArrowDown": SIZE, "ArrowLeft": -1, "ArrowRight": 1}.get(str(event.key))
    target_id = str(event.target.id)
    if step is None or not target_id.startswith("flow-cell-"):
        return
    event.preventDefault()
    cell = int(target_id.rsplit("-", 1)[1])
    if cell + step in neighbours(cell):
        document.getElementById(f"flow-cell-{cell + step}").focus()


def _render(body):
    body.appendChild(ui_text("p", f"Boards cleared: {flow['solved']}.", "status-line"))
    if not flow["pairs"]:
        body.appendChild(ui_button("Open a board", start_board, "flow-start-button", "primary"))
        return
    grid = ui_text("div", "", "mine-flow")
    grid.setAttribute("role", "group")
    grid.setAttribute("aria-label", "Word flow board")
    arrows = create_proxy(_on_arrow)
    grid.addEventListener("keydown", arrows)
    if champ_extras._BUILDING:
        champ_extras._PROXIES[champ_extras._BUILDING[-1]].append(arrows)
    for cell in range(SIZE * SIZE):
        classes = "mine-cell"
        for number, path in enumerate(flow["paths"]):
            if cell in path:
                classes += f" mine-cell--{number + 1}"
        if cell in flow["ends"]:
            classes += " mine-cell--end"
        button = ui_button(cell_text(cell), lambda c=cell: tap(c), f"flow-cell-{cell}", classes)
        button.setAttribute("aria-label", _cell_label(cell))
        grid.appendChild(button)
    body.appendChild(grid)
    if flow["note"]:
        note = ui_text("p", flow["note"], "status-line")
        note.id = "flow-note"
        note.setAttribute("role", "status")
        body.appendChild(note)
    label = "Next board" if len(flow["linked"]) == 4 else "Different board"
    body.appendChild(ui_button(label, lambda: new_board(flow["board"] + 1), "flow-next-button"))


def _save():
    return {"solved": flow["solved"]} if flow["solved"] else None


def _load(raw):
    flow["solved"] = whole(raw.get("solved")) if isinstance(raw, dict) else 0
    flow.update({"pairs": [], "ends": {}, "paths": [], "linked": set(), "scored": set(), "pick": None, "note": ""})


register_tool("flow", "Word flow boards", "🔗", "Games", _render,
              note="Join each French word to its meaning, square by square. Paths cannot cross. Tap (or use the arrow "
                   "keys and Enter); tap a square on your path to cut it back.", save=_save, load=_load)
