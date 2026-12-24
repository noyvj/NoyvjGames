"""AI Mistakes -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or rolls dice: Pip's
answers are a pure function of each case's fixed examples (models.py).

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                       the current view
  pick {case}                go to a case (every chapter and case is open from the start)
  next / prev                next: the next case not yet checked (or simply the next); prev: the one before
  verdict {mistake: bool}    Fine or Mistake
  kind {kind}                which kind of mistake (only after a right Mistake verdict)
  change {op, id}            the Fix step: op "remove", "add" or "relabel" (pressing the same one again undoes it); "reset" puts all back
  retry                      check this case again from the start (your best mark stays)
  hint {rung}                the player opened a suggestion rung: "nudge", "hint" or "answer"
  show_me                    after the answer rung: make the case's proving change
  difficulty {level}         easy | normal | hard (never saved; only changes the suggestion ladder)
  reset                      start over (everything)
"""

import json

import cases
import progress
import render


difficulty = "normal"            # told by the page; a per-browser choice that is never saved, so reset and load leave it alone


class Game:
    def __init__(self):
        self.p = progress.Progress()
        self.message = ""
        self.say = ""

    def view(self, message="", ok=True, say=None):
        self.message = message
        self.say = say if say is not None else message
        return {
            "ok": ok, "message": message, "say": self.say, "case": render.case_view(self.p, progress.TOP_RUNG[difficulty]), "difficulty": difficulty, "totals": render.totals(self.p),
            "wall": render.wall(self.p), **render.extras(self.p),
        }

    def act(self, request):
        action = request.get("action")
        p = self.p
        if action == "difficulty":
            return self.set_difficulty(request.get("level"))
        if action == "open":
            return self.view()
        if action == "reset":
            self.__init__()
            return self.view("Starting over.")
        if action == "pick":
            cid = request.get("case")
            if not isinstance(cid, str) or cid not in cases.BY_ID:
                return self.view("There is no such case.", ok=False)
            if cid != p.current:
                p.enter(cid)
            return self.view()
        if action in ("next", "prev"):
            return self._step(1 if action == "next" else -1)
        if action == "verdict":
            says = request.get("mistake")
            if not isinstance(says, bool):
                return self.view("Say Fine or Mistake.", ok=False)
            ok, text = p.verdict(says)
            return self.view(text, ok=ok)
        if action == "kind":
            ok, text = p.pick_kind(request.get("kind"))
            return self.view(text, ok=ok)
        if action == "change":
            op = request.get("op")
            if op not in ("remove", "add", "relabel", "reset"):
                return self.view("That change is not possible.", ok=False)
            ok, text = p.change(op, request.get("id"))
            return self.view(text, ok=ok)
        if action == "retry":
            p.retry()
            return self.view("Checking this case again. Your best mark is safe.")
        if action == "hint":
            ok = p.hint(request.get("rung"), difficulty)
            return self.view("", ok=ok)
        if action == "show_me":
            ok, text = p.show_me(difficulty)
            return self.view(text, ok=ok)
        return {"error": "unknown action " + repr(action)}

    def set_difficulty(self, level):
        global difficulty
        if level not in progress.TOP_RUNG:
            return self.view("That is not a difficulty.", ok=False)
        difficulty = level
        return self.view("")

    def _step(self, way):
        order = cases.ORDER
        start = order.index(self.p.current)
        if way > 0:
            for step in range(1, len(order)):
                cid = order[(start + step) % len(order)]
                if cid not in self.p.best:
                    self.p.enter(cid)
                    return self.view()
        self.p.enter(order[(start + way) % len(order)])
        return self.view()


game = Game()


def handle(request_json):
    try:
        request = json.loads(request_json)
        request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    return json.dumps(game.act(request))


def get_state():
    return game.p.to_dict()


def load_state(data):
    game.p.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). A no-op under plain CPython."""
    try:
        import js
        refresh = getattr(js.window, "aiMistakesRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
