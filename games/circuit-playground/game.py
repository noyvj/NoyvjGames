"""Circuit Playground -- the engine's single entry point.

The page (app*.js) sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are the
shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                        the current view
  layout {cols}               how many spaces across the board is drawn (3, 4 or 6); never saved
  place {kind, slot?}         put a part in a space (the first free one when none is given)
  remove {slot} | move {slot, to} | flip {slot} | value {slot, value}
  toggle {slot}               a switch (or a push button, held down or let go)
  hold {slot, down}           a push button under a finger
  pot {slot, pos}             the potentiometer's dial, 0 to 10
  wire {a, b} | unwire {a, b} join or part two ends ("3a"); joining two ends that are already joined parts them
  step | discharge {slot}     move the capacitors one Step on, or empty one
  undo | clear                clear keeps everything found and can be undone
  job {id} | job_leave        work on a Workbench job (it completes by itself when every check is met)
  job_fresh                   an empty board for the job (can be undone)
  difficulty {level}          easy | normal | hard (never saved; only changes the hint ladder)
  hint                        the next rung of the job's ladder: nudge, half a board, the whole board
  place_answer                put the suggested board down (only once the third rung is open; can be undone)
  reset                       forget everything and start again
"""

import json

import achievements
import board as boards
import discoveries
import hints
import jobs
import parts
import readings
import render
import solver
import state
import view
import watch

bench = state.Bench()
cols = 4
difficulty = "normal"            # told by the page; a per-browser choice that is never saved, so reset and load leave it alone
_undo = []
UNDO_LIMIT = 100


def _solve():
    return solver.solve(bench.board)


def _view(message="", ok=True):
    sol = _solve()
    news = watch.observe(bench, sol)
    out = view.build(bench, sol, cols, " ".join([message] + news).strip(), ok, bool(_undo), news, hints.TOP_RUNG[difficulty])
    return out


def _no(message):
    return _view(message, ok=False)


def _remember():
    _undo.append(bench.board.to_text())
    del _undo[:-UNDO_LIMIT]


def _part(request, *kinds):
    slot = request.get("slot")
    part = bench.board.parts.get(slot) if type(slot) is int else None
    if part is None or (kinds and part.kind not in kinds):
        return None
    return part


def _release_buttons():
    for p in bench.board.of("button"):
        p.closed = False


def place(request):
    kind, slot = request.get("kind"), request.get("slot")
    if kind not in parts.PLACEABLE:
        return _no("There is no such part.")
    if slot is not None and type(slot) is not int:
        return _no("There is no such space.")
    if bench.board.free_slot() is None:
        return _no("The board is full: %d parts. Remove one to make room." % parts.SLOTS)
    before = bench.board.to_text()
    part = bench.board.place(kind, slot)
    if part is None:
        return _no("That space is taken.")
    _undo.append(before)
    reply = _view("%s is on the board, in space %d." % (part.label(), part.slot + 1))
    reply["placed"] = part.slot
    return reply


def remove(request):
    part = _part(request)
    if part is None:
        return _no("There is nothing in that space.")
    _remember()
    bench.board.remove(part.slot)
    return _view("%s is off the board. Undo puts it back." % part.label())


def move(request):
    part, to = _part(request), request.get("to")
    if part is None or type(to) is not int or not 0 <= to < parts.SLOTS:
        return _no("That move is not possible.")
    if to == part.slot:
        return _no("%s is already there." % part.label())
    _remember()
    bench.board.move(part.slot, to)
    reply = _view("%s moved to space %d." % (part.label(), to + 1))
    reply["placed"] = to
    return reply


def flip(request):
    part = _part(request)
    if part is None or part.kind in ("ground", "wire"):
        return _no("That part cannot be turned round.")
    _remember()
    part.flip = not part.flip
    return _view("%s is turned round; its wires stay on the same ends." % part.label())


def value(request):
    part = _part(request)
    if part is None or parts.values(part.kind) is None:
        return _no("That part has no value to change.")
    for v in parts.values(part.kind):
        if str(v) == str(request.get("value")):
            if v == part.value:
                return _view()
            _remember()
            part.value = v
            return _view("%s is now %s." % (part.label(), parts.value_text(part.kind, v)))
    return _no("That value is not in the box.")


def toggle(request):
    part = _part(request, *parts.SWITCHES)
    if part is None:
        return _no("That is not a switch.")
    if part.kind == "switch":
        _remember()
    part.closed = not part.closed
    return _view("%s is %s." % (part.label(), readings.word(part, _solve())))


def hold(request):
    part = _part(request, "button")
    if part is None:
        return _no("That is not a push button.")
    part.closed = bool(request.get("down"))
    return _view("%s is %s." % (part.label(), "held down" if part.closed else "up"))


def pot(request):
    part = _part(request, "pot")
    pos = request.get("pos")
    if part is None or type(pos) is not int or not 0 <= pos <= 10:
        return _no("The dial goes from 0 to 10.")
    if pos != part.pos:
        _remember()
        part.pos = pos
    return _view("%s dial at %d of 10." % (part.label(), pos))


def wire(request):
    a, b = request.get("a"), request.get("b")
    board = bench.board
    if not board.has_terminal(a) or not board.has_terminal(b):
        return _no("That end does not exist.")
    if a == b:
        return _no("A wire needs two different ends.")
    if board.wired(a, b):
        return unwire(request)
    if len(board.wires) >= boards.MAX_WIRES:
        return _no("That is as many wires as the board holds.")
    _remember()
    _release_buttons()
    board.add_wire(a, b)
    return _view("Wire from %s to %s." % (render.end_label(board, a), render.end_label(board, b)))


def unwire(request):
    a, b = request.get("a"), request.get("b")
    board = bench.board
    if not board.has_terminal(a) or not board.has_terminal(b) or not board.wired(a, b):
        return _no("There is no wire there.")
    _remember()
    board.remove_wire(a, b)
    return _view("Wire removed. Undo puts it back.")


def step(_request):
    if not bench.board.of("capacitor"):
        return _no("Step moves capacitors on. There is none on the board.")
    before = bench.board.to_text()
    target = solver.steady(bench.board)
    if not solver.step(bench.board):
        return _view("One Step: the capacitors are already where they are going.")
    _undo.append(before)
    words = []
    for p in bench.board.of("capacitor"):
        held, goal = p.uv / 1000000.0, float(target.drop[p.slot])
        if abs(goal) >= 1 and abs(held) >= 0.9 * abs(goal) and held * goal > 0:
            bench.flags.add("charged")
        words.append("%s holds %s" % (p.label(), readings.volts(held)))
    return _view("One Step. " + ", ".join(words) + ".")


def discharge(request):
    part = _part(request, "capacitor")
    if part is None:
        return _no("That is not a capacitor.")
    _remember()
    part.uv = 0
    return _view("%s is empty." % part.label())


def undo(_request):
    if not _undo:
        return _no("There is nothing to undo.")
    bench.board = boards.from_text(_undo.pop())
    _release_buttons()
    return _view("Undone.")


def clear(_request):
    if not bench.board.parts:
        return _no("The board is already empty.")
    _remember()
    bench.board = boards.Board()
    return _view("The board is clear. Undo brings it back.")


def pick_job(request):
    job = jobs.BY_ID.get(request.get("id")) if isinstance(request.get("id"), str) else None
    if job is None:
        return _no("There is no such job.")
    bench.job = job["id"]
    return _view("Job: %s. %s" % (job["name"], job["brief"]))


def job_leave(_request):
    bench.job = None
    return _view("Job put down. The board stays as it is.")


def job_fresh(_request):
    if not bench.board.parts:
        return _view("The board is already empty.")
    _remember()
    bench.board = boards.Board()
    return _view("An empty board. Undo brings the old one back.")


def hint(_request):
    if bench.job is None:
        return _no("Pick a Workbench job first: hints are about a job.")
    rung = bench.hints.get(bench.job, 0)
    if rung >= hints.TOP_RUNG[difficulty]:
        return _no("Hard has no whole-board step: the nudge and half a board are all there is." if difficulty == "hard" else
                   "That is every hint there is for this job.")
    rung = 2 if difficulty == "easy" and rung == 0 else rung + 1
    bench.hints[bench.job] = rung
    words = ("Nudge opened.", "Half of a working board is drawn below.", "The whole board is drawn below, with a button to place it.")
    return _view(words[rung - 1])


def place_answer(_request):
    if bench.job is None or min(bench.hints.get(bench.job, 0), hints.TOP_RUNG[difficulty]) < hints.MAX_RUNG:
        return _no("Open all three hint steps first.")
    _remember()
    bench.board = boards.from_text(jobs.BY_ID[bench.job]["ref"])
    bench.helped.add(bench.job)
    return _view("The suggested board is on the bench. Undo brings yours back.")


def layout(request):
    global cols
    if request.get("cols") not in (3, 4, 6):
        return _no("The board is 3, 4 or 6 spaces across.")
    cols = request["cols"]
    return _view()


def reset(_request):
    bench.__init__()
    _undo.clear()
    return _view("Everything is put away. A fresh bench.")


def set_difficulty(request):
    global difficulty
    if request.get("level") not in hints.TOP_RUNG:
        return _no("That is not a difficulty.")
    difficulty = request["level"]
    return _view()


ACTIONS = {"difficulty": set_difficulty, "open": lambda _r: _view(), "layout": layout, "place": place, "remove": remove, "move": move, "flip": flip, "value": value,
           "toggle": toggle, "hold": hold, "pot": pot, "wire": wire, "unwire": unwire, "step": step, "discharge": discharge,
           "undo": undo, "clear": clear, "job": pick_job, "job_leave": job_leave, "job_fresh": job_fresh, "hint": hint,
           "place_answer": place_answer, "reset": reset}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    fn = ACTIONS.get(action) if isinstance(action, str) else None
    if fn is None:
        return json.dumps({"error": "unknown action " + repr(action)})
    return json.dumps(fn(request))


def get_state():
    data = bench.to_dict()
    earned = achievements.earned(achievements.facts(bench))
    if earned:
        data["achievements_earned"] = earned                     # written for the hub's dashboard, never read back
    return data


def load_state(data):
    bench.load(data, jobs.IDS, discoveries.IDS)
    _undo.clear()
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page."""
    try:
        import js
        refresh = getattr(js.window, "circuitPlaygroundRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
