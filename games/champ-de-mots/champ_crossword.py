"""The daily mots croises (L-6): one small crossword a day, built from vocabulary you are learning (topped up with other
open words), with an English clue per word and a par time. Each word is checked from the clue list; a right one adds to
your practice score ('Daily mots croisés'). Accents are not needed, as is usual in French crosswords. No plot moves.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random
import re
import unicodedata

from js import document

import champ_minigames_clock as clock
from champ_calendar import study_today
from champ_extras import is_open, register_extra, ui_button, ui_text
from champ_model import state
from champ_points import record_practice
from champ_rules import STAGE_SEED
from champ_util import _element


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

CROSSWORD_CLOCK = "crossword"
WORDS_MAX = 8
GRID_MAX = 11
CANDIDATES_MAX = 60
PAR_SECONDS_PER_WORD = 30
ARTICLES = re.compile(r"^(?:l'|l’|le |la |les |un |une |des |du |de la |de l'|de l’)", re.I)
puzzle = {"date": None, "plots": [], "solved": set(), "hints": set(), "seconds": 0, "finished": 0, "message": ""}
_layout_cache = {"key": None, "layout": None}


def plain_letters(text):
    """Upper-case A to Z only: accents dropped and the oe ligature spelled out."""
    text = str(text).replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae")
    folded = unicodedata.normalize("NFD", text)
    return "".join(c for c in folded if not unicodedata.combining(c)).upper()


def crossword_word(fr_text):
    """The letters a French item puts in the grid, or None when it is not one plain word of 3 to 10 letters."""
    text = re.sub(r"\([^)]*\)", "", str(fr_text)).split("/")[0].split(",")[0].strip().rstrip(" .!?…")
    text = ARTICLES.sub("", text).strip()
    letters = plain_letters(text)
    if not re.fullmatch(r"[A-Z]{3,10}", letters):
        return None
    return letters


def clue_for(plot):
    return str(plot.items[0].get("en", "")).strip()


def _usable(plot):
    if plot.topic_type != "vocab" or not state.is_row_unlocked(plot.sequence):
        return False
    word = crossword_word(plot.items[0].get("fr", ""))
    clue = clue_for(plot)
    return bool(word) and bool(clue) and word not in plain_letters(clue)


def candidate_plots(date):
    """Words being learned first (planted plots), then other open words, each group shuffled the same way all day."""
    rng = random.Random(f"crossword-{date}")
    usable = sorted((p for p in state.plots if _usable(p)), key=lambda p: p.plot_id)
    learning = [p for p in usable if p.stage != STAGE_SEED or p.last_reviewed is not None]
    fresh = [p for p in usable if p not in learning]
    rng.shuffle(learning)
    rng.shuffle(fresh)
    chosen, words, clues = [], set(), set()
    for plot in learning + fresh:
        word, clue = crossword_word(plot.items[0]["fr"]), clue_for(plot).lower()
        if word in words or clue in clues:
            continue
        words.add(word)
        clues.add(clue)
        chosen.append(plot)
        if len(chosen) >= CANDIDATES_MAX:
            break
    return chosen


def _fits(grid, word, row, col, across):
    """How many letters the word would share with the grid at this place, or None when it may not go there."""
    dr, dc = (0, 1) if across else (1, 0)
    if (row - dr, col - dc) in grid or (row + dr * len(word), col + dc * len(word)) in grid:
        return None
    crossings = 0
    for i, letter in enumerate(word):
        r, c = row + dr * i, col + dc * i
        if (r, c) in grid:
            if grid[(r, c)][0] != letter or across in grid[(r, c)][1]:
                return None
            crossings += 1
        elif (r + dc, c + dr) in grid or (r - dc, c - dr) in grid:
            return None  # it would touch a neighbouring word side by side
    return crossings if crossings < len(word) else None


def _span(cells):
    rows, cols = [r for r, _c in cells], [c for _r, c in cells]
    return max(rows) - min(rows) + 1, max(cols) - min(cols) + 1


def build_layout(words, limit=WORDS_MAX):
    """Greedy and repeatable: each word crosses the ones already placed. Returns (placed, rows, cols) where placed is a
    list of {"index", "word", "row", "col", "across", "number"}; words that will not fit are left out."""
    grid, placed = {}, []
    for index, word in enumerate(words):
        if len(placed) >= limit:
            break
        best = None
        if not placed:
            best = (0, 0, 0, 0, True)
        else:
            for (r, c), (letter, _dirs) in grid.items():
                for i, ch in enumerate(word):
                    if ch != letter:
                        continue
                    for across in (True, False):
                        row, col = (r, c - i) if across else (r - i, c)
                        crossings = _fits(grid, word, row, col, across)
                        if not crossings:
                            continue
                        end = (row, col + len(word) - 1) if across else (row + len(word) - 1, col)
                        height, width = _span(list(grid) + [(row, col), end])
                        if height > GRID_MAX or width > GRID_MAX:
                            continue
                        key = (-crossings, height * width, row, col, across)
                        if best is None or key < best:
                            best = key
        if best is None:
            continue
        _score, _area, row, col, across = best
        for i, ch in enumerate(word):
            cell = (row, col + i) if across else (row + i, col)
            dirs = grid.get(cell, (ch, set()))[1]
            dirs.add(across)
            grid[cell] = (ch, dirs)
        placed.append({"index": index, "word": word, "row": row, "col": col, "across": across})
    if not placed:
        return [], 0, 0
    top, left = min(r for r, _c in grid), min(c for _r, c in grid)
    for entry in placed:
        entry["row"] -= top
        entry["col"] -= left
    height, width = _span(list(grid))
    starts = sorted({(e["row"], e["col"]) for e in placed})
    for entry in placed:
        entry["number"] = starts.index((entry["row"], entry["col"])) + 1
    return placed, height, width


def _words_of(plot_ids):
    return [crossword_word(state.plots_by_id[pid].items[0]["fr"]) for pid in plot_ids]


def ensure_puzzle():
    """Today's puzzle: kept for the whole day once made (it is saved), a new one on a new date."""
    today = study_today() or "1970-01-01"  # a browser with no readable date keeps one fixed puzzle
    if puzzle["date"] == today and puzzle["plots"]:
        return
    plots = candidate_plots(today)
    placed, _rows, _cols = build_layout([crossword_word(p.items[0]["fr"]) for p in plots])
    puzzle.update({"date": today, "plots": [plots[e["index"]].plot_id for e in placed], "solved": set(), "hints": set(),
                   "seconds": 0, "message": ""})


def layout():
    """The placed entries of the current puzzle, each with its plot."""
    key = tuple(puzzle["plots"])
    if _layout_cache["key"] != key:
        placed, rows, cols = build_layout(_words_of(puzzle["plots"]), limit=len(puzzle["plots"]))
        for entry in placed:
            entry["plot_id"] = puzzle["plots"][entry["index"]]
        _layout_cache.update({"key": key, "layout": (placed, rows, cols)})
    return _layout_cache["layout"]


def is_complete():
    return bool(puzzle["plots"]) and len(puzzle["solved"]) >= len(puzzle["plots"])


def elapsed_seconds():
    return puzzle["seconds"] + clock.clock_seconds(CROSSWORD_CLOCK)


def par_seconds():
    return PAR_SECONDS_PER_WORD * len(puzzle["plots"])


def _resume_clock():
    if not is_complete() and not clock.clock_active(CROSSWORD_CLOCK):
        clock.clock_start(CROSSWORD_CLOCK)


def _pause_clock():
    puzzle["seconds"] += clock.clock_stop(CROSSWORD_CLOCK)


def on_open():
    ensure_puzzle()
    _resume_clock()


def check_word(plot_id, given):
    """Check one clue's answer: True, False, or None when there is nothing to check."""
    if plot_id not in puzzle["plots"] or plot_id in puzzle["solved"]:
        return None
    typed = crossword_word(given)
    if not str(given).strip():
        puzzle["message"] = "Type a word first."
        return None
    target = crossword_word(state.plots_by_id[plot_id].items[0]["fr"])
    correct = typed == target
    record_practice("crossword", correct)
    if not correct:
        puzzle["message"] = "Not that word. The crossing letters may help: try again, nothing is lost."
        return False
    puzzle["solved"].add(plot_id)
    puzzle["message"] = f"Yes: {state.plots_by_id[plot_id].items[0]['fr']}."
    if is_complete():
        _pause_clock()
        puzzle["finished"] += 1
        under = "under par" if puzzle["seconds"] <= par_seconds() else "finished, par or not"
        puzzle["message"] = f"Grid complete in {time_text(puzzle['seconds'])} (par {time_text(par_seconds())}): {under}."
    return True


def give_hint(plot_id):
    if plot_id in puzzle["plots"] and plot_id not in puzzle["solved"]:
        puzzle["hints"].add(plot_id)


def shown_letters():
    """(row, col) -> letter for every letter the player has earned: solved words, and first letters asked for."""
    shown = {}
    for entry in layout()[0]:
        word = entry["word"]
        count = len(word) if entry["plot_id"] in puzzle["solved"] else (1 if entry["plot_id"] in puzzle["hints"] else 0)
        for i in range(count):
            cell = (entry["row"], entry["col"] + i) if entry["across"] else (entry["row"] + i, entry["col"])
            shown[cell] = word[i]
    return shown


def pattern_for(entry):
    shown = shown_letters()
    letters = []
    for i in range(len(entry["word"])):
        cell = (entry["row"], entry["col"] + i) if entry["across"] else (entry["row"] + i, entry["col"])
        letters.append(shown.get(cell, "_"))
    return " ".join(letters)


def time_text(seconds):
    return f"{seconds // 60}:{seconds % 60:02d}"


def _timer_text():
    return f"Time {time_text(elapsed_seconds())}, par {time_text(par_seconds())}"


def _on_tick(finished):
    try:
        _element("crossword-time-line").innerText = _timer_text()
    except (KeyError, AttributeError):  # the fake page raises, a real page gives None
        pass


clock.clock_listen(CROSSWORD_CLOCK, _on_tick)


def _draw_grid(body):
    placed, rows, cols = layout()
    shown = shown_letters()
    numbers = {(e["row"], e["col"]): e["number"] for e in placed}
    cells = set()
    for entry in placed:
        for i in range(len(entry["word"])):
            cells.add((entry["row"], entry["col"] + i) if entry["across"] else (entry["row"] + i, entry["col"]))
    grid = document.createElement("div")
    grid.className = "crossword-grid"
    grid.style.gridTemplateColumns = f"repeat({cols}, minmax(0, 1fr))"
    grid.style.maxWidth = f"{cols * 2.2}rem"
    grid.setAttribute("aria-hidden", "true")  # the clue list below carries the same letters as text
    for r in range(rows):
        for c in range(cols):
            cell = ui_text("span", shown.get((r, c), ""), "cw-cell" if (r, c) in cells else "cw-blank")
            if (r, c) in numbers:
                cell.setAttribute("data-number", str(numbers[(r, c)]))
            grid.appendChild(cell)
    body.appendChild(grid)


def _draw_clue(body, entry):
    plot = state.plots_by_id[entry["plot_id"]]
    solved = entry["plot_id"] in puzzle["solved"]
    row = document.createElement("div")
    row.className = "cw-clue"
    direction = "across" if entry["across"] else "down"
    text = f"{entry['number']} {direction} ({len(entry['word'])}): {clue_for(plot)}"
    row.appendChild(ui_text("p", f"{text}: {plot.items[0]['fr']} ✓" if solved else f"{text}  [{pattern_for(entry)}]", "cw-clue-text"))
    if not solved:
        field_id = f"crossword-input-{entry['index']}"
        field = document.createElement("input")
        field.id = field_id
        field.setAttribute("type", "text")
        field.setAttribute("autocomplete", "off")
        field.setAttribute("aria-label", f"Answer for {text}")
        row.appendChild(field)
        row.appendChild(ui_button("Check", lambda pid=entry["plot_id"], f=field: check_word(pid, f.value),
                                  f"crossword-check-{entry['index']}"))
        if entry["plot_id"] not in puzzle["hints"]:
            row.appendChild(ui_button("First letter", lambda pid=entry["plot_id"]: give_hint(pid),
                                      f"crossword-hint-{entry['index']}"))
    body.appendChild(row)


def _render_body(body):
    ensure_puzzle()
    _resume_clock()
    body.appendChild(ui_text(
        "p", "One small crossword a day, from words you are learning. The clues are in English; answer in French. Accents are "
        "not needed, and you can leave the le or la off. The par time is only for fun: nothing is lost for going over.",
        "practice-note"))
    if not puzzle["plots"]:
        body.appendChild(ui_text("p", "There are not enough single words open yet for a grid.", "status-line"))
        return
    line = ui_text("p", _timer_text(), "status-line")
    line.id = "crossword-time-line"
    body.appendChild(line)
    body.appendChild(ui_text("p", f"Solved {len(puzzle['solved'])} of {len(puzzle['plots'])}. Grids finished in all: "
                             f"{puzzle['finished']}.", "dashboard-practice-row"))
    if puzzle["message"]:
        message = ui_text("p", puzzle["message"], "status-line")
        message.id = "crossword-message"
        message.setAttribute("role", "status")
        body.appendChild(message)
    _draw_grid(body)
    for across in (True, False):
        entries = sorted((e for e in layout()[0] if e["across"] == across), key=lambda e: e["number"])
        if entries:
            body.appendChild(ui_text("h3", "Across" if across else "Down", "recap-title"))
            for entry in entries:
                _draw_clue(body, entry)


# --- save -----------------------------------------------------------------


def crossword_state():
    """The saved form, or None while no puzzle has ever been opened."""
    if not puzzle["date"]:
        return None
    return {"date": puzzle["date"], "plots": list(puzzle["plots"]), "solved": sorted(puzzle["solved"]),
            "hints": sorted(puzzle["hints"]), "seconds": elapsed_seconds(), "finished": puzzle["finished"]}


def load_crossword(raw):
    clock.clock_stop(CROSSWORD_CLOCK)
    puzzle.update({"date": None, "plots": [], "solved": set(), "hints": set(), "seconds": 0, "finished": 0, "message": ""})
    if not isinstance(raw, dict):
        return

    def whole(value, high):
        return min(value, high) if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0

    puzzle["finished"] = whole(raw.get("finished"), 100_000)
    date, ids = raw.get("date"), raw.get("plots")
    if not isinstance(date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) or not isinstance(ids, list):
        return
    good = [p for p in ids[:WORDS_MAX] if isinstance(p, str) and p in state.plots_by_id
            and crossword_word(state.plots_by_id[p].items[0].get("fr", ""))]
    placed = build_layout(_words_of(good), limit=WORDS_MAX)[0] if good else []
    if not good or len(good) != len(ids) or len(placed) != len(good) or len(set(good)) != len(good):
        return  # anything that does not rebuild exactly is replaced by a fresh puzzle
    puzzle.update({"date": date, "plots": good, "seconds": whole(raw.get("seconds"), 1_000_000)})
    for key in ("solved", "hints"):
        values = raw.get(key)
        puzzle[key] = {p for p in values if p in good} if isinstance(values, list) else set()
    if is_open("crossword"):
        _resume_clock()


register_extra("crossword", "Daily mots croisés", "✏️", _render_body, on_open=on_open, on_close=_pause_clock)
