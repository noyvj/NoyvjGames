"""Zero-G Shift -- the engine's single entry point (the Mirror Lab / Hull Repair pattern).

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random
source: where a thrust takes you is a pure function of the bay and the moves played so far.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                    the current view
  pick {bay}              go to a bay (every bay is open from the start)
  next                    go to the next bay not yet cleared
  thrust {d}              one thrust, d is U, D, L or R
  back                    step back one move (straight after a restart it brings the set-aside attempt back)
  restart                 put the bay back to its start (the attempt is set aside, not lost)
  check                   "Can I still win?": says yes or no, and for no which move broke it; never changes the position
  hint                    open the next rung of this bay's hint ladder (nudge, hint, answer); free, counted in the tally
  play_answer             play the shortest way from here (only once the answer rung is open; Hard has none)
  difficulty {level}      easy | normal | hard, told to the engine by the page (a per-browser choice, never saved)
  reset                   start over (everything)
"""

import json

import achievements
import bays
import goals
import hints
import info
import manifest
import notes
import progress
import render
import rules
import solver

TALLY_KEYS = ("moves", "back", "restarts", "hints", "checks")
MAX_COUNT = 10 ** 9
MAX_LINE = 400
SCHEMA = 1
FACT_KEYS = ("long", "hatch", "back_out")
# easy | normal | hard, told to the engine by the page and never saved. Normal is the game as designed; the level only changes the hint ladder
# (see hints.py), never a bay, a rule, a record or a medal.
difficulty = "normal"
DIFFICULTIES = ("easy", "normal", "hard")


def _int(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def valid_prefix(bay, text):
    """The longest start of `text` that is a real played line in `bay` (every move must change something), at most MAX_LINE moves."""
    if not isinstance(text, str):
        return ""
    state, out = bay.start, []
    for ch in text[:MAX_LINE]:
        step = rules.step(bay, state, ch) if ch in rules.DELTA else None
        if step is None:
            break
        state = step[0]
        out.append(ch)
    return "".join(out)


class Game:
    def __init__(self):
        self.cleared = {}                # bay id -> fewest moves it has been cleared in
        self.lines = {}                  # bay id -> the moves played in the current attempt
        self.aside = {}                  # bay id -> the attempt set aside by Restart
        self.tally = {key: 0 for key in TALLY_KEYS}
        self.rungs = {}                  # bay id -> hint rungs opened (1 to 3)
        self.facts = {key: 0 for key in FACT_KEYS}      # the longest slide seen, a crate went through a hatch, a step back after a dead end
        self.pure = set()                # bays cleared in exactly par with no hint
        self.current = bays.ORDER[0]
        self.verdict = None              # the last clearing result (not saved)
        self.last = None                 # the last thrust, for the slide animation (not saved)

    # ---- the current bay -------------------------------------------------------------------------------------------
    @property
    def bay(self):
        return bays.BY_ID[self.current]

    @property
    def line(self):
        return self.lines.get(self.current, "")

    def _state(self):
        got = rules.replay(self.bay, self.line)
        return got[0][-1] if got else self.bay.start

    def _enter(self, bay_id):
        self.current = bay_id
        self.verdict = None
        self.last = None

    # ---- save ------------------------------------------------------------------------------------------------------
    def _facts(self):
        return achievements.facts(self.cleared, self.facts, self.pure)

    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != bays.ORDER[0]:
            data["cur"] = self.current
        if self.cleared:
            data["cleared"] = dict(sorted(self.cleared.items()))
        lines = {bid: s for bid, s in self.lines.items() if s}
        if lines:
            data["lines"] = lines
        aside = {bid: s for bid, s in self.aside.items() if s}
        if aside:
            data["aside"] = aside
        tally = {k: v for k, v in self.tally.items() if v}
        if tally:
            data["tally"] = tally
        rungs = {bid: n for bid, n in self.rungs.items() if n}
        if rungs:
            data["rungs"] = rungs
        facts = {k: v for k, v in self.facts.items() if v}
        if self.pure:
            facts["pure"] = [bid for bid in bays.ORDER if bid in self.pure]
        if facts:
            data["facts"] = facts
        earned = achievements.earned(self._facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back (load() has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own; a bad field falls back to its default. A saved clear must be at least the bay's
        par (nothing shorter exists), and a saved line is cut back to the moves that really play."""
        data = data if isinstance(data, dict) else {}
        raw = data.get("cleared") if isinstance(data.get("cleared"), dict) else {}
        self.cleared = {bid: n for bid, n in ((b.id, _int(raw.get(b.id), b.par, MAX_LINE)) for b in bays.ALL_BAYS) if n is not None}
        for name, field in (("lines", "lines"), ("aside", "aside")):
            raw = data.get(field) if isinstance(data.get(field), dict) else {}
            setattr(self, name, {b.id: valid_prefix(b, raw.get(b.id)) for b in bays.ALL_BAYS if valid_prefix(b, raw.get(b.id))})
        tally = data.get("tally") if isinstance(data.get("tally"), dict) else {}
        self.tally = {key: _int(tally.get(key), default=0) for key in TALLY_KEYS}
        raw = data.get("rungs") if isinstance(data.get("rungs"), dict) else {}
        self.rungs = {bid: _int(n, 1, 3) for bid, n in raw.items() if bid in bays.BY_ID and _int(n, 1, 3)}
        facts = data.get("facts") if isinstance(data.get("facts"), dict) else {}
        self.facts = {"long": _int(facts.get("long"), 0, 200, 0), "hatch": 1 if facts.get("hatch") == 1 else 0, "back_out": 1 if facts.get("back_out") == 1 else 0}
        pure = facts.get("pure") if isinstance(facts.get("pure"), list) else []
        self.pure = {bid for bid in pure if isinstance(bid, str) and bid in self.cleared and self.cleared[bid] <= bays.BY_ID[bid].par}
        cur = data.get("cur")
        self._enter(cur if isinstance(cur, str) and cur in bays.BY_ID else bays.ORDER[0])

    # ---- the view --------------------------------------------------------------------------------------------------
    def _decks_view(self):
        out = []
        for d, deck in enumerate(bays.DECK_LIST):
            items = []
            for bid in deck["bays"]:
                b = bays.BY_ID[bid]
                best = self.cleared.get(bid)
                items.append({"id": bid, "name": b.name, "number": b.number, "cleared": best is not None, "best": best, "par": b.par,
                              "medal": progress.medal(b, best), "current": bid == self.current})
            out.append({"number": d + 1, "id": deck["id"], "name": deck["name"], "blurb": deck["blurb"], "new": deck["new"], "bays": items,
                        "cleared": progress.deck_cleared(self.cleared, d), "par": progress.deck_par(self.cleared, d)})
        return out

    def _bay_view(self, state):
        b = self.bay
        best = self.cleared.get(b.id)
        line = self.line
        done = b.cleared(state)
        hint = hints.view(b, state, self.rungs.get(b.id, 0), difficulty)
        label = "Bay %s, %d columns by %d rows. %d of %d crates docked. %s" % (b.name, b.w, b.h, b.docked_count(state), len(state[1]), " ".join(rules.describe(b, state)))
        return {
            "id": b.id, "name": b.name, "number": b.number, "of": len(bays.DECK_LIST[b.deck]["bays"]), "deck": b.deck + 1,
            "deck_name": bays.DECK_LIST[b.deck]["name"], "deck_new": bays.DECK_LIST[b.deck]["new"] if b.number == 1 else "",
            "rows": list(b.rows), "w": b.w, "h": b.h, "cell": render.U, "pad": render.PAD, "svg": render.bay_svg(b, state, label, hint["ghost"]), "label": label, "hint": hint,
            "words": rules.describe(b, state), "moves": len(line), "line": line, "par": b.par, "best": best, "medal": progress.medal(b, best),
            "docked": b.docked_count(state), "crates": len(state[1]), "clear_now": done, "status": "cleared" if best is not None else "open",
            "can_back": bool(line) or bool(self.aside.get(b.id)), "can_restart": bool(line), "undo_restart": not line and bool(self.aside.get(b.id)),
            "next": progress.next_bay(self.cleared, b.id), "door": b.door or "", "door_open": b.door_open(state[1]),
        }

    def view(self, message="", ok=True):
        state = self._state()
        return {"ok": ok, "message": message, "bay": self._bay_view(state), "verdict": self.verdict, "move": self.last, "decks": self._decks_view(), "manifest": manifest.view(self.cleared, self.current),
                "totals": progress.totals(self.cleared), "tally": dict(self.tally), "goals": goals.next_goals(self.cleared),
                "goals_summary": goals.summary(self.cleared), "info": info.view(), "difficulty": difficulty,
                "achievements": achievements.view(self._facts()), "achievements_summary": achievements.summary(self._facts())}

    # ---- actions ---------------------------------------------------------------------------------------------------
    def _judge(self, state):
        """After a thrust: has the bay just been cleared, or cleared in fewer moves than before?"""
        self.verdict = None
        b = self.bay
        if not b.cleared(state):
            return
        n = len(self.line)
        prior = self.cleared.get(b.id)
        if prior is None or n < prior:
            self.cleared[b.id] = n
            if n <= b.par and not self.rungs.get(b.id):
                self.pure.add(b.id)
            kind = "cleared" if prior is None else "improved"
        else:
            kind = "again"
        best = self.cleared[b.id]
        self.verdict = {"kind": kind, "moves": n, "par": b.par, "best": best, "previous": prior, "medal": progress.medal(b, best),
                        "medal_now": progress.medal(b, n), "next": progress.next_bay(self.cleared, b.id), "line": notes.NOTES.get(b.id, "")}

    def thrust(self, d):
        b = self.bay
        if not isinstance(d, str) or d not in rules.DELTA:
            return self.view("That is not a direction.", ok=False)
        state = self._state()
        if b.cleared(state):
            return self.view("This bay is clear. Step back or Restart to try for fewer moves, or go on to the next bay.", ok=False)
        if len(self.line) >= MAX_LINE:
            return self.view("That is a very long attempt. Step back, or Restart (your attempt is set aside, not lost).", ok=False)
        out = rules.step(b, state, d)
        if out is None:
            return self.view("Nothing happens: you cannot thrust %s from here." % rules.DIR_NAMES[d], ok=False)
        new_state, info = out
        self.lines[b.id] = self.line + d
        self.aside.pop(b.id, None)
        self.tally["moves"] += 1
        self.facts["long"] = max(self.facts["long"], min(info["longest"], 200))
        if info["hatch"]:
            self.facts["hatch"] = 1
        self.last = {"d": d, "player": [b.xy(info["from"]), b.xy(info["to"])], "push": None}
        if info["push"]:
            self.last["push"] = [b.xy(info["push"]["from"]), b.xy(info["push"]["to"])]
        self._judge(new_state)
        text = rules.move_words(info, b)
        if self.verdict and self.verdict["kind"] in ("cleared", "improved"):
            text += " Bay clear in %d moves." % len(self.line)
        elif self.verdict:
            text += " Bay clear again in %d moves." % len(self.line)
        else:
            text += " %d of %d crates docked." % (b.docked_count(new_state), len(new_state[1]))
        return self.view(text)

    def back(self):
        b = self.bay
        line = self.line
        self.last = None
        self.verdict = None
        if not line:
            if self.aside.get(b.id):
                self.lines[b.id] = self.aside.pop(b.id)
                self.tally["back"] += 1
                return self.view("Your set-aside attempt is back, %d moves." % len(self.lines[b.id]))
            return self.view("There is nothing to step back from: you are at the start.", ok=False)
        if not self.facts["back_out"] and solver.analysis(b).distance(self._state()) is None:
            self.facts["back_out"] = 1
        self.lines[b.id] = line[:-1]
        self.tally["back"] += 1
        return self.view("Stepped back one move: the %s thrust is undone. %d moves played." % (rules.DIR_NAMES[line[-1]], len(line) - 1))

    def restart(self):
        b = self.bay
        if not self.line:
            return self.view("The bay is already at its start.", ok=False)
        self.aside[b.id] = self.line
        self.lines[b.id] = ""
        self.tally["restarts"] += 1
        self.last = None
        self.verdict = None
        return self.view("Back at the start. Your attempt of %d moves is set aside: Step back brings it back." % len(self.aside[b.id]))

    def check(self):
        """Can I still win? Looks at the position and says so; the position never changes."""
        b = self.bay
        state = self._state()
        a = solver.analysis(b)
        self.tally["checks"] += 1
        self.last = None
        if b.cleared(state):
            return self.view("The bay is clear.")
        if a.distance(state) is not None:
            return self.view("Yes: from here the bay can still be cleared.")
        k = solver.first_broken_move(b, self.line)
        if not k:
            return self.view("No: this bay cannot be cleared from here. Step back or Restart.")
        back = len(self.line) - (k - 1)
        return self.view("No: move %d (%s) made the bay impossible to clear. Step back %d time%s to undo it, or Restart." % (
            k, rules.DIR_NAMES[self.line[k - 1]], back, "" if back == 1 else "s"))

    def hint(self):
        """Open the next rung of this bay's ladder. Free, never touches a record or a medal, counted once per press."""
        b = self.bay
        if b.cleared(self._state()):
            return self.view("The bay is clear: there is nothing left to hint at. Step back or Restart to try for fewer moves.", ok=False)
        rung = min(self.rungs.get(b.id, 0), hints.rung_cap(difficulty))
        new = hints.next_rung(rung, difficulty)
        if new is None:
            if difficulty == "hard":
                return self.view("Hard has no answer step: the nudge and the hint are every hint there is. Switch to Normal or Easy in the Difficulty panel if you want it.", ok=False)
            return self.view("That is every hint there is for this bay.", ok=False)
        self.rungs[b.id] = new
        self.tally["hints"] += 1
        self.last = None
        words = {1: "Nudge opened.", 2: "Hint opened: an arrow on you shows the first thrust.", 3: "The answer is drawn as a dotted path on the bay."}[new]
        if new == 2 and rung == 0:
            words = "Nudge and hint opened: an arrow on you shows the first thrust."
        return self.view(words)

    def play_answer(self):
        """Play the shortest way from here, move by move, as real thrusts (counted like any move). Only once the answer rung is open."""
        b = self.bay
        if difficulty == "hard" or self.rungs.get(b.id, 0) < 3:
            return self.view("The answer step is not open." if difficulty != "hard" else "Hard has no answer step.", ok=False)
        line = hints.play_line(b, self._state())
        if not line:
            return self.view("From here the bay cannot be cleared, so there is no answer to play. Step back or Restart.", ok=False)
        if len(self.line) + len(line) > MAX_LINE:
            return self.view("That would make the attempt too long. Restart first.", ok=False)
        for d in line:
            self.thrust(d)
        return self.view("The answer is played: %d moves. %s" % (len(line), "Bay clear in %d moves." % len(self.line) if self.verdict else ""))


game = Game()


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    g = game
    if action == "open":
        return json.dumps(g.view())
    if action == "reset":
        g.__init__()
        return json.dumps(g.view("Starting over."))
    if action == "pick":
        bid = request.get("bay")
        if not isinstance(bid, str) or bid not in bays.BY_ID:
            return json.dumps(g.view("There is no such bay.", ok=False))
        g._enter(bid)
        return json.dumps(g.view())
    if action == "next":
        nxt = progress.next_bay(g.cleared, g.current)
        if nxt is None:
            return json.dumps(g.view("Every bay is cleared.", ok=False))
        g._enter(nxt)
        return json.dumps(g.view())
    if action == "thrust":
        return json.dumps(g.thrust(request.get("d")))
    if action == "back":
        return json.dumps(g.back())
    if action == "restart":
        return json.dumps(g.restart())
    if action == "check":
        return json.dumps(g.check())
    if action == "hint":
        return json.dumps(g.hint())
    if action == "play_answer":
        return json.dumps(g.play_answer())
    if action == "difficulty":
        global difficulty
        level = request.get("level")
        if level not in DIFFICULTIES:
            return json.dumps(g.view("That is not a difficulty.", ok=False))
        difficulty = level
        return json.dumps(g.view())
    return json.dumps({"error": "unknown action " + repr(action)})


def get_state():
    return game.to_dict()


def load_state(data):
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly and knows nothing about this game's view).
    Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "zeroGShiftRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
