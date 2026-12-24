"""Query the Archive -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()`
are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source, and a query only runs when
a `search` request asks for it (never on load).

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open              the current view
  slip {id}         put a slip on the desk ("desk" is the free desk, with no slip)
  next              the next slip not yet filed
  draft {text}      remember what is in the editor (runs nothing)
  search {text}     run the query, show its table and, on a slip, check it
  hint              open the next rung of this slip's hint ladder (nudge, hint, answer); free
  use               put the answer in the editor (only once the answer rung is open)
  fresh             a filed slip: clear the page for another attempt (nothing filed is lost)
  difficulty {level}  easy | normal | hard (never saved; only changes the suggestion ladder)
  reset             start over (everything)
"""

import json

import archive
import check
import drawer
import guard
import hints
import info
import record as records
import slips
import sqltext
import views

DESK = records.DESK


difficulty = "normal"            # told by the page; a per-browser choice that is never saved, so reset and load leave it alone


class Game:
    def __init__(self):
        self.record = records.fresh()
        self._clear()

    def _clear(self):
        """What is on screen but never saved: the last table and what the Archive said about it."""
        self.result = None
        self.verdict = None

    @property
    def current(self):
        return self.record["current"]

    @property
    def slip(self):
        return slips.BY_ID.get(self.current)

    def open_slip(self, slip_id):
        if slip_id != DESK and slip_id not in slips.BY_ID:
            return self.view("There is no such slip.", ok=False)
        self.record["current"] = slip_id
        self._clear()
        if slip_id == DESK:
            return self.view("The free desk: ask anything you like. Nothing is checked and nothing is filed.")
        return self.view("Slip on the desk: %s." % self.slip["title"])

    def next_slip(self):
        ids = list(slips.IDS)
        start = ids.index(self.current) + 1 if self.current in ids else 0
        for slip_id in ids[start:] + ids[:start]:
            if slip_id not in self.record["filed"]:
                return self.open_slip(slip_id)
        return self.view("Every slip is filed. The free desk is always open.", ok=False)

    def draft(self, text):
        if not isinstance(text, str) or len(text) > guard.MAX_LENGTH:
            return self.view("", ok=False)
        if text:
            self.record["drafts"][self.current] = text
        else:
            self.record["drafts"].pop(self.current, None)
        return self.view()

    # ---- searching -------------------------------------------------------------------------------------------------
    def _collect(self, text, tables):
        """Count the clauses and tables a Search used; -> the clauses that are new."""
        new = [w for w in drawer.used(text) if w not in self.record["clauses"]]
        self.record["clauses"] = [n for n in drawer.NAMES if n in self.record["clauses"] or n in new]
        self.record["tables"] = [t for t in archive.TABLES if t in self.record["tables"] or t in tables]
        return new

    def _refusal(self, refused):
        if refused["kind"] == "write":
            self.record["refused"] = True
        title = {"write": "The Archive does not forget", "steps": "Stopped before it ran away"}.get(refused["kind"], "The Archive could not answer")
        self.verdict = {"kind": "error", "title": title, "text": refused["message"], "raw": refused["raw"], "backup": "", "note": ""}
        return self.view(refused["message"])

    def search(self, text):
        if not isinstance(text, str):
            return self.view("Write a question first.", ok=False)
        if len(text) <= guard.MAX_LENGTH:
            self.draft(text)
        self._clear()
        slip = self.slip
        refused = guard.check_text(text)
        if refused is None or refused["kind"] != "empty":
            self.record["searches"] += 1
        if slip is None:
            result = guard.run(check.database(archive.REAL), text)
            if not result["ok"]:
                return self._refusal(result)
            self.result = result
            new = self._collect(text, result["tables"])
            table = views.result_table(result)
            self.verdict = {"kind": "free", "title": "The Archive answers", "text": table["count"] + ".", "raw": "", "backup": "",
                            "note": _collected(new)}
            return self.view("%s. %s" % (table["count"], _collected(new)))
        judged = check.judge(slip, text)
        if not judged["ran"]:
            return self._refusal(judged)
        self.result = judged["result"]
        new = self._collect(text, judged["result"]["tables"])
        if not judged["passed"]:
            self.record["miss"][slip["id"]] = self.record["miss"].get(slip["id"], 0) + 1
            self.verdict = {"kind": "wrong", "title": "Not yet", "text": judged["why"] + " Nothing is lost.", "raw": "", "backup": judged["backup"],
                            "note": _collected(new)}
            return self.view("Not yet. %s" % judged["why"])
        return self._file(slip, text, judged, new)

    def _file(self, slip, text, judged, new):
        slip_id, record = slip["id"], self.record
        first = slip_id not in record["filed"]
        record["filed"][slip_id] = text
        helped = record["helped"].get(slip_id, 0)
        marks = []
        if not record["miss"].get(slip_id) and helped < 3:
            marks += _add(record, "clean", slip_id, "right on the first Search")
        if not helped:
            marks += _add(record, "unaided", slip_id, "no hints")
        if helped < 3 and 0 < sqltext.length(text) <= check.tidy_length(slip):
            marks += _add(record, "tidy", slip_id, "a tidy query")
        title = "Stamped and filed" if first else "Still right"
        note = " ".join(x for x in ("Marked: %s." % ", ".join(marks) if marks else "", _collected(new)) if x)
        self.verdict = {"kind": "filed", "title": title, "text": "Archive note: " + slip["note"], "raw": "", "backup": judged["backup"], "note": note}
        return self.view("%s: %s. %s" % (title, slip["title"], note))

    # ---- hints ------------------------------------------------------------------------------------------------------
    def hint(self):
        if self.slip is None:
            return self.view("Hints belong to a slip. Pick one from the stacks.", ok=False)
        rung = self.record["helped"].get(self.current, 0)
        if rung >= hints.TOP_RUNG[difficulty]:
            return self.view("Hard has no answer step: the nudge and the hint are all there is." if difficulty == "hard" else "That is every hint there is for this slip.", ok=False)
        rung = 2 if difficulty == "easy" and rung == 0 else rung + 1
        self.record["helped"][self.current] = rung
        self.record["rungs"][self.current] = max(rung, self.record["rungs"].get(self.current, 0))
        return self.view(("Nudge opened.", "Hint opened.", "Answer opened.")[rung - 1])

    def use(self):
        if self.slip is None or min(self.record["helped"].get(self.current, 0), hints.TOP_RUNG[difficulty]) < 3:
            return self.view("Open the answer first.", ok=False)
        self.record["drafts"][self.current] = self.slip["ref"]
        return self.view("The answer is in the editor. Press Search to see what it finds.")

    def fresh(self):
        if self.slip is None or self.current not in self.record["filed"]:
            return self.view("Only a filed slip can have a fresh page.", ok=False)
        for key in ("miss", "helped", "drafts"):
            self.record[key].pop(self.current, None)
        self._clear()
        return self.view("A fresh page for %s. It stays filed whatever happens." % self.slip["title"])

    # ---- the view ---------------------------------------------------------------------------------------------------
    def editor_text(self):
        return self.record["drafts"].get(self.current, "")

    def view(self, message="", ok=True):
        shown, summary, goals = views.achievement_views(self.record)
        cards, _chips = drawer.view(self.record["clauses"], 6)
        return {"ok": ok, "message": message, "current": self.current, "slip": views.slip_card(self.record), "editor": self.editor_text(),
                "result": views.result_table(self.result), "verdict": self.verdict, "stacks": views.stacks(self.record), "index": views.index(),
                "drawer": cards, "chips": views.chips(self.record), "totals": views.totals(self.record), "hint": views.hint_box(self.record, hints.TOP_RUNG[difficulty]), "difficulty": difficulty,
                "achievements": shown, "achievements_summary": summary, "goals": goals, "info": info.view()}


def _add(record, key, slip_id, words):
    if slip_id in record[key]:
        return []
    record[key] = [i for i in slips.IDS if i == slip_id or i in record[key]]
    return [words]


def _collected(new):
    return "New in the Clause Drawer: %s." % ", ".join(new) if new else ""


game = Game()


def set_difficulty(level):
    global difficulty
    if level not in hints.TOP_RUNG:
        return game.view("That is not a difficulty.", ok=False)
    difficulty = level
    return game.view("")


def _dispatch(g, action, request):
    if action == "difficulty":
        return set_difficulty(request.get("level"))
    if action == "open":
        return g.view()
    if action == "reset":
        g.__init__()
        return g.view("Starting over.")
    if action == "slip":
        slip_id = request.get("id")
        return g.open_slip(slip_id if isinstance(slip_id, str) else "")
    if action == "next":
        return g.next_slip()
    if action == "draft":
        return g.draft(request.get("text"))
    if action == "search":
        return g.search(request.get("text"))
    if action == "hint":
        return g.hint()
    if action == "use":
        return g.use()
    if action == "fresh":
        return g.fresh()
    return {"error": "unknown action " + repr(action)}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    return json.dumps(_dispatch(game, action, request))


def get_state():
    return records.to_dict(game.record)


def load_state(data):
    game.__init__()
    game.record = records.from_dict(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page."""
    try:
        import js
        refresh = getattr(js.window, "queryArchiveRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
