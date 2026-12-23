"""Conjugation matrix (L-10): a grid of the six persons by three verbs (parler, avoir, faire, present tense) with about half the
cells blank. Type the missing forms and press Check; correct cells lock in, the others stay open for another try. Completing a
whole row, column or diagonal is a 'line' (shown as combos). A count-up clock (the minigame-side clock, nothing is lost when
it runs on) shows the time taken. Each checked cell is one practice-score entry ('Conjugation matrix'). No plot moves.
The forms come straight from the catalog's own conjugation tables (tests compare every cell with them).
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from js import document

import champ_minigames_clock as clock
import champ_runstate as runstate
from champ_catalog import CATALOG
from champ_extras import register_extra, ui_button, ui_text
from champ_points import record_practice
from champ_proficiency import PROFICIENCY_RNG
from champ_qbuild import normalize_answer
from champ_util import _element


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

MATRIX_CLOCK = "matrix"
PERSONS = ("je", "tu", "il/elle/on", "nous", "vous", "ils/elles")
VERB_TABLES = (("parler", "fren151-w2-grammar003"), ("avoir", "fren151-w3-grammar001"), ("faire", "fren152-w8-grammar-fs09"))
BLANKS = 9
matrix = {"phase": "setup", "forms": [], "blanks": [], "solved": [], "wrong": [], "lines": [], "message": "", "seconds": 0}


def verb_forms():
    """[[the six forms of parler], [avoir], [faire]] with the pronoun removed, read from the catalog."""
    wanted = dict((table_id, verb) for verb, table_id in VERB_TABLES)
    found = {}
    for week in CATALOG["weeks"]:
        for topic in week["topics"]:
            if topic["id"] in wanted:
                forms = []
                for item in topic["items"]:
                    text = item["fr"].strip().lower()
                    forms.append(text[2:] if text.startswith("j'") else text.split(" ", 1)[1])  # drop the pronoun
                found[wanted[topic["id"]]] = forms
    return [found[verb] for verb, _id in VERB_TABLES]


def cell_lines():
    """Every line of three or more cells as lists of (row, column): six rows, three columns and the diagonals."""
    rows, columns = len(PERSONS), len(VERB_TABLES)
    lines = [[(r, c) for c in range(columns)] for r in range(rows)]
    lines += [[(r, c) for r in range(rows)] for c in range(columns)]
    for start in range(rows - columns + 1):
        lines.append([(start + i, i) for i in range(columns)])
        lines.append([(start + i, columns - 1 - i) for i in range(columns)])
    return lines


def completed_lines(done_cells):
    return [i for i, line in enumerate(cell_lines()) if all(cell in done_cells for cell in line)]


def start_matrix(rng=None):
    rng = PROFICIENCY_RNG if rng is None else rng
    cells = [(r, c) for r in range(len(PERSONS)) for c in range(len(VERB_TABLES))]
    blanks = sorted(rng.sample(cells, BLANKS))
    matrix.update({"phase": "play", "forms": verb_forms(), "blanks": blanks, "solved": [], "wrong": [], "lines": [],
                   "message": "", "seconds": 0})
    clock.clock_start(MATRIX_CLOCK)


def shown_cells():
    """Cells that are filled in for the player: every non-blank cell and every solved blank."""
    blanks = set(map(tuple, matrix["blanks"]))
    return {(r, c) for r in range(len(PERSONS)) for c in range(len(VERB_TABLES)) if (r, c) not in blanks} | set(map(tuple, matrix["solved"]))


def check_cells(given):
    """given: {(row, column): text} for the open blanks. Correct cells lock in, each checked cell is a practice entry,
    and any line completed by this check is added to the combos. Returns the number of newly correct cells."""
    newly = 0
    wrong = []
    for cell, text in given.items():
        cell = tuple(cell)
        if cell not in set(map(tuple, matrix["blanks"])) or list(cell) in matrix["solved"] or not str(text).strip():
            continue
        expected = matrix["forms"][cell[1]][cell[0]]
        good = normalize_answer(text, fold_accents=not runstate.ACCENT_SENSITIVE) == normalize_answer(expected, fold_accents=not runstate.ACCENT_SENSITIVE)
        record_practice("matrix", good)
        if good:
            matrix["solved"].append(list(cell))
            newly += 1
        else:
            wrong.append(list(cell))
    matrix["wrong"] = wrong
    before = set(matrix["lines"])
    matrix["lines"] = completed_lines(shown_cells())
    gained = len(set(matrix["lines"]) - before)
    if len(matrix["solved"]) == BLANKS:
        matrix["seconds"] = clock.clock_stop(MATRIX_CLOCK)
        matrix["phase"] = "done"
        matrix["message"] = ""
    elif wrong:
        matrix["message"] = "Some cells are not right yet: they stay open, try again whenever you like."
    elif newly:
        matrix["message"] = f"{newly} right." + (f" {gained} line{'s' if gained != 1 else ''} completed!" if gained else "")
    return newly


def close_matrix():
    clock.clock_stop(MATRIX_CLOCK)
    matrix.update({"phase": "setup", "message": ""})


def clock_text(seconds):
    return f"{seconds // 60}:{seconds % 60:02d}"


def _on_tick(finished):
    matrix["seconds"] = clock.clock_seconds(MATRIX_CLOCK)
    try:
        _element("matrix-time-line").innerText = f"Time: {clock_text(matrix['seconds'])}"
    except (KeyError, AttributeError):  # the fake page raises, a real page gives None
        pass


clock.clock_listen(MATRIX_CLOCK, _on_tick)


def _read_inputs():
    given = {}
    for r, c in matrix["blanks"]:
        if [r, c] in matrix["solved"]:
            continue
        try:
            given[(r, c)] = _element(f"matrix-cell-{r}-{c}").value
        except (KeyError, AttributeError):  # the fake page raises, a real page gives None
            pass
    return given


def _render_grid(body):
    solved = set(map(tuple, matrix["solved"]))
    blanks = set(map(tuple, matrix["blanks"]))
    wrong = set(map(tuple, matrix["wrong"]))
    grid = ui_text("div", "", "matrix-grid")
    grid.setAttribute("role", "group")
    grid.setAttribute("aria-label", "Conjugation grid: persons by verbs")
    grid.appendChild(ui_text("span", "", "matrix-head"))
    for verb, _id in VERB_TABLES:
        grid.appendChild(ui_text("span", verb, "matrix-head"))
    for r, person in enumerate(PERSONS):
        grid.appendChild(ui_text("span", person, "matrix-head"))
        for c, (verb, _id) in enumerate(VERB_TABLES):
            if (r, c) in blanks and (r, c) not in solved:
                field = document.createElement("input")
                field.id = f"matrix-cell-{r}-{c}"
                field.setAttribute("type", "text")
                field.setAttribute("aria-label", f"{person}, {verb}" + (", not right yet" if (r, c) in wrong else ""))
                field.className = "matrix-input" + (" matrix-input--again" if (r, c) in wrong else "")
                grid.appendChild(field)
            else:
                grid.appendChild(ui_text("span", matrix["forms"][c][r], "matrix-cell" + (" matrix-cell--solved" if (r, c) in solved else "")))
    body.appendChild(grid)


def _render_body(body):
    if matrix["phase"] == "setup":
        body.appendChild(ui_text(
            "p", "Fill in the missing present-tense forms of parler, avoir and faire. Check as often as you like: the right "
            "cells stay, the others wait for another try. A finished row, column or diagonal is a combo. The clock only counts up.",
            "practice-note"))
        body.appendChild(ui_button("Start a grid", start_matrix, "matrix-start-button", "primary"))
        return
    line = ui_text("p", f"Time: {clock_text(clock.clock_seconds(MATRIX_CLOCK) if matrix['phase'] == 'play' else matrix['seconds'])}", "status-line")
    line.id = "matrix-time-line"
    body.appendChild(line)
    _render_grid(body)
    body.appendChild(ui_text("p", f"Cells filled: {len(matrix['solved'])} of {BLANKS}. Lines completed: {len(matrix['lines'])}.", "dashboard-practice-row"))
    if matrix["message"]:
        status = ui_text("p", matrix["message"], "status-line")
        status.id = "matrix-message"
        body.appendChild(status)
    if matrix["phase"] == "play":
        body.appendChild(ui_button("Check my answers", lambda: check_cells(_read_inputs()), "matrix-check-button", "primary"))
    else:
        body.appendChild(ui_text("p", f"Grid finished in {clock_text(matrix['seconds'])} with {len(matrix['lines'])} lines completed.", "status-line"))
        body.appendChild(ui_button("Another grid", start_matrix, "matrix-again-button", "primary"))


register_extra("matrix", "Conjugation matrix", "🧮", _render_body, on_close=close_matrix)
