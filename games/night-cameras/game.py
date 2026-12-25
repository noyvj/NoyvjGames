"""Night Cameras -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                      the current view
  case {id}                 go to a case (every case is open from the start)
  step {by}                 the case before or after (-1 or 1)
  next                      the next case not yet closed
  watch {n}                 look through camera n (1 to 8)
  frame {t} / frame_step {by}   show frame t (1 to 12), or one before or after
  mark {who,t,room}         cycle a note: seen, not there, maybe, blank (or set it with `mark` 0 to 3)
  note {who}                note that someone on the current picture was seen there at this frame
  clear_notes               empty the notes of this case
  answer {picks}            [{"cause": id, "k": frame}] one per event
  hint                      open the next suggestion (nudge, hint, answer); free
  fresh                     play this case again from blank notes (the best seal is kept)
  difficulty {level}        easy, normal or hard: how much help is shown; never the rules
  reset                     start over (everything)
"""

import json

import cases
import cast
import explain
import notebook
import solver
import state
import view
from world import TIMES

LEVELS = ("easy", "normal", "hard")


class Game:
    def __init__(self):
        self.current = cases.ORDER[0]
        self.cam = 0
        self.frame = 1
        self.work = {}            # case id -> notes, wrong answers, cameras watched, suggestions open, closed
        self.best = {}            # case id -> {"grade": 0 Clean, 1 Steady, 2 Rough, "few": bool}
        self.looks = 0
        self.opinion = False
        self.feedback = ""        # the last wrong answer's reason; not saved
        self.difficulty = "normal"       # the page tells the engine; never saved

    def work_of(self, case_id):
        return self.work.get(case_id) or state.blank_work()

    def mine(self):
        """This case's work, stored so it can be changed."""
        return self.work.setdefault(self.current, state.blank_work())

    def view(self, message="", ok=True):
        return view.whole_view(self, message, ok)

    # ---- moving about --------------------------------------------------------------------------------------------------
    def enter(self, case_id):
        self.current = case_id
        self.cam, self.frame, self.feedback = 0, 1, ""
        data = cases.BY_ID[case_id]
        return self.view("%s. %s" % (data["name"], data["report"]))

    def step(self, by):
        return self.enter(cases.ORDER[(cases.ORDER.index(self.current) + by) % cases.TOTAL])

    def next_open(self):
        here = cases.ORDER.index(self.current)
        for i in range(1, cases.TOTAL + 1):
            case_id = cases.ORDER[(here + i) % cases.TOTAL]
            if case_id not in self.best:
                return self.enter(case_id)
        return self.view("Every case is closed. The building is quiet.")

    # ---- the desk ------------------------------------------------------------------------------------------------------
    def watch(self, n):
        work = self.mine()
        if n not in work["cams"]:
            work["cams"] = sorted(work["cams"] + [n])
            self.looks += 1
        self.cam = n
        return self.view()

    def show(self, t):
        self.frame = t
        return self.view()

    def mark(self, who, t, room, value):
        case = cases.get(self.current)
        text = notebook.key(who, t, room) if isinstance(who, str) and isinstance(room, str) and state.whole(t, 1, 12) else None
        if not text or not notebook.parse(case, text):
            return self.view("That note does not fit this case.", ok=False)
        marks = self.mine()["marks"]
        value = notebook.cycle(marks.get(text, 0)) if value is None else value
        if value:
            marks[text] = value
        else:
            marks.pop(text, None)
        words = notebook.MARK_WORDS.get(value, "Blank")
        return self.view("%s: %s in the %s at %s." % (words, cast.name(who), case.room_name(room), TIMES[t - 1]))

    def note(self, who):
        case = cases.get(self.current)
        if who in case.actors and self.cam:
            camera = case.camera(self.cam)
            room = case.paths[who][self.frame - 1]
            if self.frame not in camera["down"] and room in camera["sees"]:
                return self.mark(who, self.frame, room, notebook.SEEN)
        return self.view("They are not on this picture.", ok=False)

    def clear_notes(self):
        self.mine()["marks"] = {}
        return self.view("Notes cleared.")

    # ---- answering -----------------------------------------------------------------------------------------------------
    def answer(self, picks):
        case = cases.get(self.current)
        work = self.mine()
        if work["done"]:
            return self.view("This case is closed. Press Play again to work it afresh.", ok=False)
        choice = []
        for pick in picks if isinstance(picks, list) else []:
            pick = pick if isinstance(pick, dict) else {}
            who, k = pick.get("cause"), state.whole(pick.get("k"), 1, 12)
            if who not in case.causes or k is None:
                break
            choice.append((who, k))
        if len(choice) != len(case.events):
            return self.view("Choose who and when for each part first.", ok=False)
        if tuple(choice) != solver.truth(case):
            work["wrongs"] += 1
            self.feedback = explain.wrong_answer(case, choice, self.difficulty == "hard")
            return self.view("Not quite. " + self.feedback, ok=False)
        work["done"] = True
        self.feedback = ""
        grade = min(work["wrongs"], 2)
        few = len(work["cams"]) <= len(case.data["key"]) and solver.settles(case, tuple(work["cams"]))
        old = self.best.get(self.current)
        self.best[self.current] = {"grade": grade if old is None else min(grade, old["grade"]), "few": few or bool(old and old["few"])}
        return self.view("Case closed with a %s seal." % view.SEALS[grade])

    def hint(self):
        work = self.mine()
        if work["rungs"] >= 3:
            return self.view("That is every suggestion there is for this case.", ok=False)
        work["rungs"] += 1
        if work["rungs"] == 3:
            self.opinion = True
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[work["rungs"]])

    def fresh(self):
        self.work.pop(self.current, None)
        self.cam, self.frame, self.feedback = 0, 1, ""
        return self.view("Blank notes. Your best seal is kept.")


GAME = Game()


def _dispatch(request):
    action = request.get("action")
    if action == "open":
        return GAME.view()
    if action == "case":
        case_id = request.get("id")
        if isinstance(case_id, str) and case_id in cases.BY_ID:
            return GAME.enter(case_id)
        return GAME.view("There is no such case.", ok=False)
    if action == "step":
        by = request.get("by")
        return GAME.step(by if by in (-1, 1) else 1)
    if action == "next":
        return GAME.next_open()
    if action == "watch":
        n = state.whole(request.get("n"), 1, 8)
        return GAME.watch(n) if n else GAME.view("There is no such camera.", ok=False)
    if action == "frame":
        t = state.whole(request.get("t"), 1, 12)
        return GAME.show(t) if t else GAME.view("There is no such frame.", ok=False)
    if action == "frame_step":
        by = request.get("by")
        return GAME.show((GAME.frame - 1 + (by if by in (-1, 1) else 1)) % 12 + 1)
    if action == "mark":
        value = request.get("mark")
        return GAME.mark(request.get("who"), request.get("t"), request.get("room"), None if value is None else state.whole(value, 0, 3, default=0))
    if action == "note":
        return GAME.note(request.get("who"))
    if action == "clear_notes":
        return GAME.clear_notes()
    if action == "answer":
        return GAME.answer(request.get("picks"))
    if action == "hint":
        return GAME.hint()
    if action == "fresh":
        return GAME.fresh()
    if action == "difficulty":
        if request.get("level") in LEVELS:
            GAME.difficulty = request["level"]
        return GAME.view()
    if action == "reset":
        level = GAME.difficulty
        GAME.__init__()
        GAME.difficulty = level
        return GAME.view("Everything is blank again.")
    return {"error": "unknown action"}


def handle(request_json):
    try:
        request = json.loads(request_json)
        if not isinstance(request, dict):
            return json.dumps({"error": "a request is an object"})
        return json.dumps(_dispatch(request))
    except Exception as error:  # a broken request must never stop the page
        return json.dumps({"error": "%s: %s" % (type(error).__name__, error)})


def get_state():
    return state.to_dict(GAME)


def resume_note():
    """One plain line for the hub's "Pick up where you stopped" strip (read by shared/last-played.js). Nothing for a fresh game."""
    if not state.to_dict(GAME):
        return ""
    chapter = cases.CHAPTER_OF[GAME.current]
    number = cases.ORDER.index(GAME.current) - chapter * 6 + 1
    return "Case %d.%d: %s" % (chapter + 1, number, cases.BY_ID[GAME.current]["name"])


def load_state(data):
    if hasattr(data, "to_py"):
        data = data.to_py()
    level = GAME.difficulty
    GAME.__init__()
    GAME.difficulty = level
    state.load(GAME, data)
    try:
        from js import window
        window.nightCamerasRefresh()
    except Exception:
        pass
