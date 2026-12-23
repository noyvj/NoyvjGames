"""Zero-G Shift -- the hint ladder, built on the solver's table for the bay. Three rungs, all free, none touching a record or a medal; each opens only
when the player asks (the page's first button says "Would you like a suggestion?"):

  1 Nudge   which crate to look at first: the first crate the shortest way from HERE sends gliding, and roughly where it is (an area, never a cell)
  2 Hint    the first move of that shortest way, drawn as an arrow on you
  3 Answer  the whole shortest way from here, drawn as a dotted path with numbered stops and listed in words, with a "Play it" button

Every rung is worked out from the position you are in now, not from the start, so a hint stays useful after you have wandered. If the position can no
longer be cleared the ladder says so and points at Step back. Difficulty (the shared picker): Normal is the ladder above; Easy opens the nudge and the hint
together on the first press and "Play it" needs no question first; Hard has no third rung. All of it is a pure function of the bay and the position."""

import rules
import solver

ROW_WORDS = ("top", "middle", "bottom")
COL_WORDS = ("left", "middle", "right")


def area_words(bay, cell):
    """Where on the bay a cell is, as a phrase that reads after "Look": "in the top left of the bay", "along the top of the bay"."""
    x, y = bay.xy(cell)
    v = min(2, y * 3 // bay.h)
    h = min(2, x * 3 // bay.w)
    if v == 1 and h == 1:
        return "in the middle of the bay"
    if v == 1:
        return "on the %s of the bay" % COL_WORDS[h]
    if h == 1:
        return "along the %s of the bay" % ROW_WORDS[v]
    return "in the %s %s of the bay" % (ROW_WORDS[v], COL_WORDS[h])


def rung_cap(difficulty):
    """The last rung on offer: Hard has no answer step."""
    return 2 if difficulty == "hard" else 3


def next_rung(rung, difficulty):
    """The rung one press opens from `rung`, or None when there is nothing more to open. Easy's first press opens rungs 1 and 2 together."""
    cap = rung_cap(difficulty)
    if rung >= cap:
        return None
    if difficulty == "easy" and rung == 0:
        return 2
    return rung + 1


def _walk(bay, state, line):
    """Play `line` from `state`: -> (list of player cells starting with where you are, the infos)."""
    cells, infos = [state[0]], []
    for d in line:
        out = rules.step(bay, state, d)
        if out is None:
            break
        state, info = out
        cells.append(state[0])
        infos.append(info)
    return cells, infos


def nudge_text(bay, state, line):
    _cells, infos = _walk(bay, state, line)
    for info in infos:
        if info["push"]:
            crate = rules.crate_name(info["push"]["kind"])
            return "Look at the %s, %s. It is the first crate the shortest way from here sends gliding." % (crate, area_words(bay, info["push"]["from"]))
    return "Look at the dock pads: the shortest way from here ends with a thrust into position."


def hint_text(line):
    return "Try this: thrust %s. It is drawn as an arrow on you." % rules.DIR_NAMES[line[0]]


def answer_lines(bay, state, line):
    _cells, infos = _walk(bay, state, line)
    return ["Thrust %s. %s" % (rules.DIR_NAMES[info["d"]], rules.move_words(info, bay)) for info in infos]


def view(bay, state, rung, difficulty="normal"):
    cap = rung_cap(difficulty)
    rung = max(0, min(rung, cap))
    out = {"rung": rung, "max": cap, "nudge": "", "hint": "", "answer": False, "answer_lines": [], "can_ask": rung < cap and not bay.cleared(state),
           "difficulty": difficulty, "dead": False, "ghost": None}
    if bay.cleared(state) or rung == 0:
        return out
    line = solver.analysis(bay).line_from(state)
    if line is None:
        out["dead"] = True
        out["nudge"] = "From here the bay can no longer be cleared. Press Step back, or Can I still win? to see which move broke it."
        return out
    out["nudge"] = nudge_text(bay, state, line)
    if rung >= 2:
        out["hint"] = hint_text(line)
        out["ghost"] = {"first": line[0], "path": []}
    if rung >= 3:
        cells, _infos = _walk(bay, state, line)
        out["answer"] = True
        out["answer_lines"] = answer_lines(bay, state, line)
        out["ghost"] = {"first": line[0], "path": cells}
    return out


def play_line(bay, state):
    """The shortest way to clear the bay from `state` (a string of moves), or None when it cannot be cleared from there."""
    return solver.analysis(bay).line_from(state)
