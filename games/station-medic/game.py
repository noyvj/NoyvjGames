"""Station Medic -- the engine's single entry point (the Robot Script / Pocket Bazaar pattern).

The view (app.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back.
`get_state()` / `load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads
a clock or a random source: a shift is a pure function of its case and the list of actions taken.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                     the current view
  pick {shift}             go to a shift (its chapter must be open); an unfinished shift keeps its actions
  next                     go to the next shift to play
  scan {p, t}              run scan t on patient p
  treat {p, x}             give patient p treatment x
  band {p} | robot {p}     steady a shaking patient with a band, or with Tally
  isolate {p} | release {p}  cold room bed
  comfort {p}              settle a patient with comfort care (cost 1)
  borrow {item}            a spare supply from the ring's reserve (cost 1)
  restore                  back to the start of this shift (free; refused while Ironman holds it)
  undo                     take back the last action of this unfinished shift (free; refused while Ironman holds it)
  rewind {to}              go back to just after the shift's first `to` actions (0 = its start). The later actions stay ready
                           to re-run until a different action is taken (free; refused while Ironman holds the shift)
  rerun {to}               run the waiting later actions again, up to and including number `to` (same refusals)
  ironman {on}             tell the engine where the page's Ironman switch is (QI-53; never saved)
  hint                     climb one more rung of the hint ladder (nudge, hint, answer)
  hint_do                  do what the answer rung says (after the answer rung)
  reset                    start over (everything)

Chapters 2 to 8 are lazy packs (modules.json, LZ-5). `needs(request_json)` names the pack a request needs before it is sent
(app.js loads it first); `handle` declines, and changes nothing, when a shift's chapter is not on the page. A saved shift in a
chapter that is not loaded is kept in `Game.waiting`, shown as soon as the chapter arrives and written back unchanged by
`get_state` meanwhile.
"""

import json

import achievements
import codex
import hints
import info
import lexicon as lx
import progress
import render
import shift as sh
import solver as sv

difficulty = "normal"   # AN-17: easy | normal | hard, told to the engine by the page (a per-browser choice, never saved)
ironman = False         # QI-53: the page's opt-in Ironman switch (a per-browser choice, never saved)
IRON_REFUSAL = "Ironman is on: this cannot be undone."
TALLY_KEYS = ("scans", "treats", "restores", "borrows", "hints", "comforts")
GRADE_LABEL = {0: "", 1: "Rough", 2: "Steady", 3: "Clean"}
MAX_TOKENS = 300
LOG_KEEP = 40
COMPILED = {}


def compiled(sid):
    if sid not in COMPILED:
        COMPILED[sid] = sh.Case(progress.DATA[sid])
    return COMPILED[sid]


def _int(value, low=0, high=10 ** 6, default=0):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def _ordered(order, items):
    return [x for x in order if x in items]


class Game:
    def __init__(self):
        self.best = {}                       # shift id -> best grade (1 rough, 2 steady, 3 clean)
        self.runs = {}                       # shift id -> action tokens of an unfinished shift
        self.cur = progress.ORDER[0]
        self.tally = {key: 0 for key in TALLY_KEYS}
        self.rec_cured = []                  # condition ids cured at least once
        self.rec_cures = []                  # treatment ids that cured something
        self.rec_tests = []                  # scan ids run at least once
        self.tiers = {"easy": {}, "hard": {}}  # shift id -> best seal earned on that difficulty (Normal seals are `best`)
        self.iron = []                       # shift ids that earned the Ironman badge (a Clean finish of an Ironman attempt)
        self.attempts = set()                # shift ids whose unfinished run was started with Ironman on
        self.rung = 0
        self.helped = False                  # the answer rung did something on this shift (not saved): no Hard seal for it
        self.waiting = None                  # the saved shift whose chapter has not loaded yet (see load)
        self._enter(self.cur)

    # ---- the current shift --------------------------------------------------------------------------------------------
    @property
    def case(self):
        return compiled(self.cur)

    def _enter(self, sid):
        self.cur = sid
        self.tokens = list(self.runs.get(sid, []))
        self.ahead = []                      # R4-SMPC-6: actions stepped back over, ready to re-run (this visit only, not saved)
        st, infos = sh.replay(self.case, self.tokens)
        if st is None:
            self.tokens, st, infos = [], self.case.new_state(), []
            self.runs.pop(sid, None)
            self.attempts.discard(sid)
        self.st = st
        self.log = [{"msg": i["msg"], "kind": i["kind"], "ok": True} for i in infos][-LOG_KEEP:]
        self.result = None
        self.rung = 0
        self.helped = False
        self.solver = None
        if self.case.done(self.st):          # a saved run that is already finished is not kept
            self.tokens, self.st, self.log = [], self.case.new_state(), []
            self.runs.pop(sid, None)
            self.attempts.discard(sid)

    # ---- history (R4-SMPC-6) ------------------------------------------------------------------------------------
    def _step_text(self, act):
        case = self.case
        if act[0] == "borrow":
            return "Borrow one spare %s" % lx.ITEM_NAME[case.items[act[1]]].lower()
        who = case.patients[act[1]].first
        if act[0] == "scan":
            return "%s on %s" % (lx.TEST_BY_ID[case.tests[act[2]]]["name"], who)
        if act[0] == "treat":
            return "%s for %s" % (lx.TX_BY_ID[case.tx[act[2]]]["name"], who)
        return {"band": "Steadying band on %s", "robot": "Tally steadies %s", "isolate": "%s to the cold room",
                "release": "%s back to the ward", "comfort": "Comfort care for %s"}[act[0]] % who

    def history(self):
        """Every action on this visit to the shift: the ones taken, then the ones waiting to be re-run."""
        tokens = self.tokens + self.ahead
        _st, infos = sh.replay(self.case, tokens)
        steps = [{"n": k + 1, "text": self._step_text(sh.from_token(t)), "note": i["msg"], "ahead": k >= len(self.tokens)}
                 for k, (t, i) in enumerate(zip(tokens, infos or []))]
        return {"steps": steps, "at": len(self.tokens), "why": IRON_REFUSAL if self.locked() else ""}

    def _go_to(self, count):
        """Stand after the first `count` of the taken and waiting actions."""
        tokens = self.tokens + self.ahead
        st, infos = sh.replay(self.case, tokens[:count])
        if st is None:
            return False
        self.tokens, self.ahead, self.st = tokens[:count], tokens[count:], st
        self.log = [{"msg": i["msg"], "kind": i["kind"], "ok": True} for i in infos][-LOG_KEEP:]
        self.result = None
        self.rung = 0
        return True

    def rewind(self, to):
        """Go back to just after action `to`; the later actions wait. Free, and like undo it keeps the Record and the tally."""
        if self.locked():
            return False, IRON_REFUSAL
        if isinstance(to, bool) or not isinstance(to, int) or not 0 <= to < len(self.tokens) or not self._go_to(to):
            return False, "There is no earlier step like that."
        return True, "Back to the start of the shift." if to == 0 else "Back to just after step %d." % to

    def rerun(self, to):
        """Take the waiting actions again, up to number `to`. The tally does not count them a second time."""
        if self.locked():
            return False, IRON_REFUSAL
        if isinstance(to, bool) or not isinstance(to, int) or not len(self.tokens) < to <= len(self.tokens) + len(self.ahead):
            return False, "There is no later step like that."
        if not self._go_to(to):
            return False, "Those steps cannot be run again."
        if self.case.done(self.st):
            self._finish()
        return True, "Ran again up to step %d." % to

    def _solver(self):
        if self.solver is None:
            self.solver = sv.Solver(self.case)
        return self.solver

    # ---- save ------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible."""
        data = {}
        cur = self.waiting or self.cur
        if cur != progress.ORDER[0]:
            data["cur"] = cur
        if self.best:
            data["best"] = dict(self.best)
        runs = {sid: list(t) for sid, t in self.runs.items() if t}
        if self.tokens and not self.case.done(self.st):
            runs[self.cur] = list(self.tokens)
        if runs:
            data["run"] = runs
        if self.iron:
            data["iron"] = list(self.iron)
        attempts = [sid for sid in progress.ORDER if sid in self.attempts and sid in runs]
        if attempts:
            data["iron_run"] = attempts
        tally = {k: v for k, v in self.tally.items() if v}
        if tally:
            data["tally"] = tally
        if self.rec_cured:
            data["cured"] = list(self.rec_cured)
        if self.rec_cures:
            data["cures"] = list(self.rec_cures)
        if self.rec_tests:
            data["tests"] = list(self.rec_tests)
        tiers = {k: dict(v) for k, v in self.tiers.items() if v}
        if tiers:
            data["tiers"] = tiers
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own; a bad field falls back to its default."""
        data = data if isinstance(data, dict) else {}
        raw = data.get("best") if isinstance(data.get("best"), dict) else {}
        self.best = {sid: raw[sid] for sid in progress.ORDER if raw.get(sid) in (1, 2, 3) and not isinstance(raw.get(sid), bool)}
        tally = data.get("tally") if isinstance(data.get("tally"), dict) else {}
        self.tally = {key: _int(tally.get(key)) for key in TALLY_KEYS}
        for attr, key, universe in (("rec_cured", "cured", lx.COND_IDS), ("rec_cures", "cures", lx.TX_IDS), ("rec_tests", "tests", lx.TEST_IDS)):
            value = data.get(key)
            setattr(self, attr, [x for x in universe if isinstance(value, list) and x in value])
        self.tiers = {"easy": {}, "hard": {}}
        raw_tiers = data.get("tiers") if isinstance(data.get("tiers"), dict) else {}
        for tier in ("easy", "hard"):
            blob = raw_tiers.get(tier) if isinstance(raw_tiers.get(tier), dict) else {}
            for sid in progress.ORDER:
                g = blob.get(sid)
                # a tier seal needs a Normal seal under it (every finish also counts on Normal); Hard can never beat it
                if sid in self.best and g in (1, 2, 3) and not isinstance(g, bool) and (tier == "easy" or g <= self.best[sid]):
                    self.tiers[tier][sid] = g
        raw_runs = data.get("run") if isinstance(data.get("run"), dict) else {}
        self.runs = {}
        for sid in progress.ORDER:
            tokens = raw_runs.get(sid)
            if isinstance(tokens, list) and 0 < len(tokens) <= MAX_TOKENS and progress.shift_open(self.best, sid):
                if not progress.loaded(sid):      # kept as it is; _enter replays and checks it when the shift is opened
                    self.runs[sid] = list(tokens)
                    continue
                st, _infos = sh.replay(compiled(sid), tokens)
                if st is not None and not compiled(sid).done(st):
                    self.runs[sid] = list(tokens)
        iron = data.get("iron") if isinstance(data.get("iron"), list) else []
        self.iron = [sid for sid in progress.ORDER if sid in iron and sid in self.best and self.best[sid] == 3]
        attempts = data.get("iron_run") if isinstance(data.get("iron_run"), list) else []
        self.attempts = {sid for sid in self.runs if sid in attempts}
        cur = data.get("cur")
        if not (cur in progress.DATA and progress.shift_open(self.best, cur)):
            cur = progress.ORDER[0]
        self.waiting = None if progress.loaded(cur) else cur
        self._enter(progress.ORDER[0] if self.waiting else cur)

    def adopt_waiting(self):
        """Go to the saved shift once its chapter is on the page."""
        if self.waiting and progress.loaded(self.waiting):
            sid, self.waiting = self.waiting, None
            self._stash()
            self._enter(sid)

    def facts(self):
        """What the goals and achievements are computed from."""
        t = progress.totals(self.best)
        found, _total = codex.counts(self.rec_cured, self.rec_cures, self.rec_tests, self.best)
        clean = [sid for sid in progress.ORDER if self.best.get(sid) == 3]
        return {"done": t["done"], "clean": t["clean"], "chapters_done": t["chapters_done"], "scans": self.tally["scans"],
                "cold_clean": sum(1 for sid in clean if progress.META[sid]["beds"]),
                "tally_clean": sum(1 for sid in clean if progress.META[sid]["robots"]),
                "records": found, "crew_told": codex.crew_told(self.best)}

    def open_chapters(self):
        return sum(1 for c in progress.CHAPTERS if progress.chapter_open(self.best, c["index"]))

    # ---- the view --------------------------------------------------------------------------------------------------
    def _why(self, act):
        st2, info_ = self.case.apply(self.st, act)
        return (st2 is not None), ("" if st2 is not None else info_["msg"])

    def _combo_name(self, combo):
        return " + ".join(lx.COND[self.case.pool[i]]["name"] for i in combo)

    def _patient_view(self, p):
        case, st = self.case, self.st
        pd, pat = case.patients[p], st[1][p]
        cands = case.candidates(p, pat[sh.READ])
        full = (1 << len(pd.truth)) - 1
        closed = bool(pat[sh.CLOSED])
        if closed:
            outcome = ("Cured. No cost." if not pat[sh.COST] else "Cured, with a cost of %d." % pat[sh.COST]) if pat[sh.CURED] == full \
                else "Settled later by Tally's night round. Cost %d." % pat[sh.COST]
        else:
            outcome = ""
        acts = {"scan": [], "treat": []}
        if not closed:
            for t in range(len(case.tests)):
                ok, why = (False, "Already run on %s." % pd.first) if pat[sh.READ][t] != -1 else self._why(("scan", p, t))
                acts["scan"].append({"t": t, "ok": ok, "why": why})
            for x in range(len(case.tx)):
                ok, why = self._why(("treat", p, x))
                acts["treat"].append({"x": x, "ok": ok, "why": why})
        care = {}
        if not closed:
            if pd.shaking and not pat[sh.STEADY]:
                care["band"] = dict(zip(("ok", "why"), self._why(("band", p)))) if case.band else None
                care["robot"] = dict(zip(("ok", "why"), self._why(("robot", p)))) if case.robots else None
            if case.beds:
                care["isolate" if not pat[sh.ISO] else "release"] = dict(zip(("ok", "why"), self._why(("isolate" if not pat[sh.ISO] else "release", p))))
            care["comfort"] = {"ok": True, "why": ""}
        return {
            "i": p, "name": pd.name, "first": pd.first, "role": pd.role, "crew": pd.crew, "say": pd.say,
            "signs": [{"id": s, "name": lx.SIGN_NAME[s]} for s in lx.SIGN_IDS if s in pd.signs],
            "notes": [lx.TRAITS[t][1] for t in pd.traits],
            "closed": closed, "outcome": outcome, "cost": pat[sh.COST], "iso": bool(pat[sh.ISO]),
            "steady": pat[sh.STEADY], "shaking": pd.shaking,
            "readings": [{"test": lx.TEST_BY_ID[tid]["name"], "positive": lx.TEST_BY_ID[tid]["positive"], "state": ("unknown", "clear", "positive")[pat[sh.READ][t] + 1]}
                         for t, tid in enumerate(case.tests)],
            "matches": [self._combo_name(c) for c in cands], "fits": sorted({case.pool[i] for c in cands for i in c}),
            "certain": len(cands) == 1, "risky": case.maybe_spreads(p, pat[sh.READ]),
            "portrait": render.bust(pd.crew, closed), "actions": acts, "care": care,
        }

    def _sheet(self):
        case = self.case
        out = []
        for cid in case.pool:
            c = lx.COND[cid]
            out.append({"id": cid, "name": c["name"], "signs": [lx.SIGN_NAME[s] for s in lx.SIGN_IDS if s in c["signs"]],
                        "scans": [lx.TEST_BY_ID[t]["name"] + " " + lx.TEST_BY_ID[t]["positive"] for t in case.tests if t in c["findings"]],
                        "cures": [lx.TX_BY_ID[t]["name"] for t in c["cures"]], "ease": lx.TX_BY_ID[c["ease"]]["name"],
                        "spreads": c["spreads"], "shaky": lx.SHAKING in c["signs"]})
        return out

    def _cabinet(self):
        case, st = self.case, self.st
        uses = {i: [] for i in case.items}
        for t in case.tests:
            uses[lx.TEST_BY_ID[t]["item"]].append(lx.TEST_BY_ID[t]["name"] + " (scan)")
        for x in case.tx:
            uses[lx.TX_BY_ID[x]["item"]].append(lx.TX_BY_ID[x]["name"] + " (treatment)")
        if case.band:
            uses[lx.BAND_ITEM].append("Steadying (shaking patients)")
        items = [{"i": k, "id": i, "name": lx.ITEM_NAME[i], "glyph": lx.ITEM_GLYPH[i], "count": st[0][k], "start": case.stock0[k], "uses": uses[i]}
                 for k, i in enumerate(case.items)]
        return {"items": items,
                "tests": [{"t": t, "name": lx.TEST_BY_ID[tid]["name"], "item": lx.ITEM_NAME[lx.TEST_BY_ID[tid]["item"]], "glyph": lx.ITEM_GLYPH[lx.TEST_BY_ID[tid]["item"]]}
                          for t, tid in enumerate(case.tests)],
                "tx": [{"x": x, "name": lx.TX_BY_ID[tid]["name"], "item": lx.ITEM_NAME[lx.TX_BY_ID[tid]["item"]], "glyph": lx.ITEM_GLYPH[lx.TX_BY_ID[tid]["item"]],
                        "tags": sorted(lx.TX_BY_ID[tid]["tags"])} for x, tid in enumerate(case.tx)],
                "beds": case.beds, "beds_used": case.beds_used(st), "robots": case.robots, "robots_used": case.robots_used(st)}

    def _hint(self):
        if not self.rung:
            return {"rung": 0, "max": _rung_cap()}
        act = hints.next_action(self.case, self.st, self._solver())
        d = hints.describe(self.case, self.st, act)
        if d["kind"] == "restore" and self.locked():     # no restoring: say so instead of pointing at the Restore button
            line = "A clean finish is gone on this shift, and Ironman does not restore. Settle everyone as best you can."
            d = {"kind": "locked", "nudge": "Not every seal is a clean one.", "hint": line, "answer": line, "label": ""}
        rung = min(self.rung, _rung_cap())
        out = {"rung": rung, "nudge": d["nudge"], "kind": d["kind"], "max": _rung_cap()}
        if rung >= 2:
            out["hint"] = d["hint"]
        if rung >= 3:
            out["answer"] = d["answer"]
            out["label"] = d["label"]
        return out

    def _rooms_view(self):
        out = []
        for c in progress.CHAPTERS:
            is_open = progress.chapter_open(self.best, c["index"])
            entries = []
            for number, sid in enumerate(c["shifts"], start=1):
                d = progress.META[sid]
                g = progress.effective(self.best, self.tiers, sid, difficulty)
                entries.append({"id": sid, "name": d["title"], "number": number, "open": is_open, "grade": g, "iron": sid in self.iron,
                                "grade_name": GRADE_LABEL[g], "current": sid == self.cur,
                                "patients": len(d["crew"]), "started": sid in self.runs and sid != self.cur})
            out.append({"id": c["id"], "name": c["name"], "blurb": c["blurb"], "open": is_open,
                        "done": sum(1 for e in entries if e["grade"]),
                        "total": len(c["shifts"]), "shifts": entries})
        return out

    def view(self, message="", ok=True):
        case = self.case
        ch = progress.CHAPTERS[progress.CHAPTER_OF[self.cur]]
        done = case.done(self.st)
        cost = case.total_cost(self.st)
        seal = progress.effective(self.best, self.tiers, self.cur, difficulty)
        view = {
            "ok": ok, "message": message, "difficulty": difficulty,
            "shift": {"id": self.cur, "title": case.title, "intro": case.intro, "chapter": ch["name"], "number": ch["shifts"].index(self.cur) + 1,
                      "of": len(ch["shifts"]), "best": seal, "best_name": GRADE_LABEL[seal],
                      "cost": cost, "grade_now": sh.grade_for(cost, difficulty), "grade_now_name": GRADE_LABEL[sh.grade_for(cost, difficulty)], "done": done,
                      "borrowed": self.st[2], "scene": render.scene(case.beds), "patients_n": len(case.patients)},
            "patients": [self._patient_view(p) for p in range(len(case.patients))],
            "sheet": self._sheet(), "cabinet": self._cabinet(),
            "log": self.log[-LOG_KEEP:], "result": self.result,
            "rooms": self._rooms_view(), "totals": progress.tier_totals(self.best, self.tiers, difficulty), "tally": dict(self.tally),
            "hint": self._hint(), "about": info.view(), "history": self.history(),
            "goals": achievements.goals(self.facts(), self.open_chapters()), "achievements": achievements.view(self.facts()),
            "record": codex.view(self.rec_cured, self.rec_cures, self.rec_tests, self.best),
            "ironman": {"on": ironman, "locked": self.locked(), "attempt": self.cur in self.attempts, "can_change": done or not self.tokens,
                        "badge": self.cur in self.iron, "count": len(self.iron), "of": len(progress.ORDER)},
        }
        return view

    # ---- actions ---------------------------------------------------------------------------------------------------
    def _note(self, info_, ok=True):
        self.log.append({"msg": info_["msg"], "kind": info_["kind"], "ok": ok})
        self.log = self.log[-LOG_KEEP:]

    def do(self, act):
        """Apply a shift action. Returns (ok, message)."""
        if self.case.done(self.st):
            return False, "This shift is finished. Restore it to play it again, or go on to the next."
        if len(self.tokens) >= MAX_TOKENS:
            return False, "That is a long shift. Restore it to start again."
        st2, info_ = self.case.apply(self.st, act)
        if st2 is not None and not self.tokens:          # the first action decides whether this run is an Ironman attempt
            if ironman:
                self.attempts.add(self.cur)
            else:
                self.attempts.discard(self.cur)
        if st2 is None:
            self.log.append({"msg": info_["msg"], "kind": "refused", "ok": False})
            self.log = self.log[-LOG_KEEP:]
            return False, info_["msg"]
        self.st = st2
        self.tokens.append(sh.to_token(act))
        # the same action as the one waiting keeps the rest ready; anything else is a new line and drops them
        self.ahead = self.ahead[1:] if self.ahead[:1] == self.tokens[-1:] else []
        self.rung = 0
        self._note(info_)
        kind = act[0]
        if kind == "scan":
            self.tally["scans"] += 1
            tid = self.case.tests[act[2]]
            if tid not in self.rec_tests:
                self.rec_tests = _ordered(lx.TEST_IDS, set(self.rec_tests) | {tid})
        elif kind == "treat":
            self.tally["treats"] += 1
            if info_["kind"] in ("cure", "partial"):
                tid = self.case.tx[act[2]]
                pd = self.case.patients[act[1]]
                cured = {c for c in pd.truth if tid in lx.COND[c]["cures"]}
                self.rec_cured = _ordered(lx.COND_IDS, set(self.rec_cured) | cured)
                self.rec_cures = _ordered(lx.TX_IDS, set(self.rec_cures) | {tid})
        elif kind == "borrow":
            self.tally["borrows"] += 1
        elif kind == "comfort":
            self.tally["comforts"] += 1
        if self.case.done(self.st):
            self._finish()
        return True, info_["msg"]

    def _finish(self):
        case = self.case
        cost = case.total_cost(self.st)
        normal_grade = sh.grade_of(cost)
        before = self.best.get(self.cur, 0)
        if normal_grade > before:                  # the Normal seal is always judged from the cost, whatever the difficulty
            self.best[self.cur] = normal_grade
        grade, note = normal_grade, ""
        new_best = normal_grade > before
        if difficulty != "normal":
            grade = sh.grade_for(cost, difficulty)
            if difficulty == "hard" and self.helped:
                note = "The answer step was used on this shift, so it does not count for Hard."
                new_best = False
            else:
                old = progress.effective(self.best, self.tiers, self.cur, difficulty) if difficulty == "hard" else \
                    max(before, self.tiers["easy"].get(self.cur, 0))
                new_best = grade > old
                if grade > self.tiers[difficulty].get(self.cur, 0):
                    self.tiers[difficulty][self.cur] = grade
        shown = progress.effective(self.best, self.tiers, self.cur, difficulty)
        self.runs.pop(self.cur, None)
        iron = ""
        if self.cur in self.attempts:
            self.attempts.discard(self.cur)
            iron = "earned" if normal_grade == 3 else "missed"
            if iron == "earned" and self.cur not in self.iron:
                self.iron = _ordered(progress.ORDER, set(self.iron) | {self.cur})
        nxt = progress.next_shift(self.best, self.cur)
        if grade == 3:
            line = "A clean shift: nobody needed a second round."
        elif grade == 2:
            line = "Steady. Everyone was settled, with a small cost on the shift."
        else:
            line = "Rough, but everyone is settled." + ("" if ironman else " Restore the shift to try for a cleaner one.")
        self.result = {"cost": cost, "grade": grade, "grade_name": GRADE_LABEL[grade], "new_best": new_best, "best": shown,
                       "best_name": GRADE_LABEL[shown], "line": line, "difficulty": difficulty, "note": note,
                       "normal_grade_name": GRADE_LABEL[normal_grade] if difficulty != "normal" else "", "iron": iron, "beats": codex.beats_for(self.cur), "next": nxt, "next_name": progress.META[nxt]["title"] if nxt else ""}

    def _stash(self):
        """Keep the unfinished actions of the shift being left."""
        if self.tokens and not self.case.done(self.st):
            self.runs[self.cur] = list(self.tokens)
        else:
            self.runs.pop(self.cur, None)
            self.attempts.discard(self.cur)

    def locked(self):
        """True while Ironman forbids restoring or stepping back: the switch is on, or this unfinished shift was started with it
        on. A run at the length limit is never held, so the shift can always be finished."""
        if len(self.tokens) >= MAX_TOKENS:
            return False
        return ironman or (self.cur in self.attempts and not self.case.done(self.st))

    def undo(self):
        """R4-SMPC-5: take back the last action of an unfinished shift by replaying the others. Free, and the Record and the
        tally keep what they have already learned (they only ever count up). Returns (ok, message)."""
        if self.locked():
            return False, IRON_REFUSAL
        if self.case.done(self.st):
            return False, "This shift is finished. Restore it to play it again, or go on to the next."
        if not self.tokens:
            return False, "Nothing to step back from yet."
        tokens = self.tokens[:-1]
        st, infos = sh.replay(self.case, tokens)
        if st is None:
            return False, "That step cannot be taken back."
        self.ahead = self.tokens[-1:] + self.ahead
        self.tokens = tokens
        self.st = st
        self.log = [{"msg": i["msg"], "kind": i["kind"], "ok": True} for i in infos][-LOG_KEEP:]
        self.result = None
        self.rung = 0
        return True, "Stepped back one action."

    def restore(self):
        if self.locked():
            return False, IRON_REFUSAL
        self.attempts.discard(self.cur)
        self.tally["restores"] += 1
        self.tokens, self.ahead = [], []
        self.st = self.case.new_state()
        self.log = [{"msg": "The shift is restored to its start.", "kind": "restore", "ok": True}]
        self.result = None
        self.rung = 0
        self.helped = False
        self.runs.pop(self.cur, None)
        return True, "Restored."


game = Game()


def _rung_cap():
    """The last hint rung on offer: Hard has no answer step."""
    return 2 if difficulty == "hard" else 3


NOT_LOADED = "That chapter has not loaded yet. Connect to the internet once to download it."


def needs(request_json):
    """The lazy packs (as a JSON list of ids) a request needs before it is sent. {"action": "load", "save": state} asks for
    the packs a saved game needs before load_state."""
    try:
        request = json.loads(request_json)
        action = request.get("action")
        save = request.get("save")
    except (ValueError, AttributeError):
        return "[]"
    sid = None
    if action == "open":
        sid = game.waiting
    elif action == "pick":
        sid = request.get("shift")
    elif action == "next":
        sid = progress.next_shift(game.best, game.cur)
    elif action == "load" and isinstance(save, dict):
        sid = save.get("cur")
    if not isinstance(sid, str) or sid not in progress.CHAPTER_OF or progress.loaded(sid):
        return "[]"
    return json.dumps([progress.pack_of(sid)])


def handle(request_json):
    global difficulty, ironman
    try:
        request = json.loads(request_json)
    except ValueError:
        return json.dumps({"error": "bad request"})
    if not isinstance(request, dict):
        return json.dumps({"error": "bad request"})
    g = game
    action = request.get("action")
    ok, message = True, ""
    if action not in ("open", "difficulty", "ironman", "hint"):
        g.waiting = None                     # playing on: the player keeps what they are doing now
    if action == "open":
        g.adopt_waiting()
    elif action == "reset":
        g.__init__()
        message = "Starting over."
    elif action == "pick":
        sid = request.get("shift")
        if not isinstance(sid, str) or sid not in progress.DATA:
            ok, message = False, "There is no such shift."
        elif not progress.shift_open(g.best, sid):
            ok, message = False, "There is no such shift."
        elif not progress.loaded(sid):
            ok, message = False, NOT_LOADED
        else:
            g._stash()
            g._enter(sid)
    elif action == "next":
        nxt = progress.next_shift(g.best, g.cur)
        if nxt is None:
            ok, message = False, "That was the last shift open for now."
        elif not progress.loaded(nxt):
            ok, message = False, NOT_LOADED
        else:
            g._stash()
            g._enter(nxt)
    elif action == "restore":
        ok, message = g.restore()
    elif action == "ironman":
        ironman = request.get("on") is True
    elif action == "undo":
        ok, message = g.undo()
    elif action in ("rewind", "rerun"):
        ok, message = (g.rewind if action == "rewind" else g.rerun)(request.get("to"))
    elif action == "difficulty":
        if request.get("level") not in sh.DIFFICULTIES:
            ok, message = False, "That is not a difficulty."
        else:
            difficulty = request.get("level")
    elif action == "hint":
        if g.case.done(g.st):
            ok, message = False, "The shift is finished."
        elif g.rung >= _rung_cap():
            ok, message = False, ("That is every rung: the answer is showing." if _rung_cap() == 3 else "That is every rung on Hard: there is no answer step.")
        else:
            g.rung += 1
            if difficulty == "easy" and g.rung == 1:
                g.rung = hints.EASY_OPEN          # Easy: the first press opens the nudge and the hint together
            g.tally["hints"] += 1
    elif action == "hint_do":
        if difficulty == "hard":
            ok, message = False, "Hard has no answer step. Switch to Normal or Easy in the Difficulty panel if you want it."
        elif g.rung < 3:
            ok, message = False, "Climb to the answer first."
        elif g.locked():
            ok, message = False, "Ironman is on: you make the moves. The answer above is still there to read."
        else:
            g.helped = True
            act = hints.next_action(g.case, g.st, g._solver())
            if act is None:
                ok, message = g.restore()
            else:
                ok, message = g.do(act)
    elif action in ("scan", "treat", "band", "robot", "isolate", "release", "comfort", "borrow"):
        key = "item" if action == "borrow" else "p"
        v = request.get(key)
        if action in ("scan", "treat"):
            act = (action, v, request.get("t" if action == "scan" else "x"))
        else:
            act = (action, v)
        if any(isinstance(x, bool) or not isinstance(x, int) for x in act[1:]):
            ok, message = False, "That is not something the infirmary does."
        else:
            ok, message = g.do(act)
    else:
        return json.dumps({"error": "unknown action " + repr(action)})
    return json.dumps(g.view(message, ok))


def run_record():
    """FY-D4: the shift on screen as the makings of a replay record (JSON), for replay-panel.js. Changes nothing."""
    g = game
    done = g.case.done(g.st)
    cost = g.case.total_cost(g.st)
    return json.dumps({"shift": g.cur, "mode": difficulty, "tokens": list(g.tokens), "done": done, "cost": cost,
                       "grade": sh.grade_for(cost, difficulty)})


def replay_run(text):
    """FY-D4: play a replay record back on a fresh copy of its shift (sm_replay.py, a lazy pack); JSON in, JSON out. The
    player's game is not touched."""
    try:
        import sm_replay
    except ImportError:
        return json.dumps({"ok": False, "error": "pack", "message": "The replay part of the game has not loaded yet. Try again."})
    return sm_replay.run(lambda sid: compiled(sid) if progress.loaded(sid) else None, text)


def get_state():
    return game.to_dict()


def load_state(data):
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly and knows nothing about this
    game's view). Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "stationMedicRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
