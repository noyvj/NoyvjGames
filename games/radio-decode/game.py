"""Radio Decode -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source: the static, the codes and the
judging are pure functions of the messages and of what the player has set.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                          the current view
  band {band}                   look at a band (1 to 5) that is open
  tune {pos, live}              set the knob (0 to 200); while dragging send live true, which does not count a turn
  turn {by}                     nudge the knob by -200 to 200 steps
  jump {id}                     turn the knob straight to a station
  next                          turn to the next station not yet decoded
  decoder {slot, name}          choose the decoder of step 1 or 2 (name "" clears it, and the step after it)
  setting {slot, shift | key}   set the shift wheel (0 to 25) or the key word
  read {i, letter, all}         write your reading of symbol i ("" rubs it out); all true fills every matching symbol
  clear                         rub out your reading of this message
  file                          check the decode and, when it matches, file it in the Logbook
  hint                          open the next rung of this message's hint ladder (nudge, hint, answer); free, counted in the tally
  difficulty {level}            easy | normal | hard, told to the engine by the page (a per-browser choice, never saved)
  reset                         start over (everything)
"""

import json

import achievements
import bench as benches
import bench_view
import ciphers
import dial
import goals
import hints
import info
import messages
import render
import toolkit

SCHEMA = 1
MAX_COUNT = 10 ** 9
START_POS = 10
TALLY_KEYS = ("turns", "attempts", "hints")
# easy | normal | hard, told to the engine by the page and never saved. Normal is the game as designed; the level only changes the hint ladder.
difficulty = "normal"
DIFFICULTIES = ("easy", "normal", "hard")


def _int(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def _key(value):
    if not isinstance(value, str):
        return ""
    return "".join(c for c in value.upper() if c in ciphers.ALPHABET)[:ciphers.MAX_KEY]


def _setting(name, raw):
    """Only the fields a decoder has, each checked."""
    raw = raw if isinstance(raw, dict) else {}
    if name == "shift":
        return {"shift": _int(raw.get("shift"), 0, 25, 0)}
    if name == "keyword":
        return {"key": _key(raw.get("key"))}
    return {}


def clean_bench(msg, data):
    """A saved bench, field by field; anything that does not fit this message falls back to blank."""
    out = benches.blank(msg)
    data = data if isinstance(data, dict) else {}
    steps = data.get("steps") if isinstance(data.get("steps"), list) else []
    for item in steps[:2]:
        if not (isinstance(item, (list, tuple)) and len(item) == 2 and isinstance(item[0], str) and item[0] in ciphers.DECODERS):
            break
        out["steps"].append([item[0], _setting(item[0], item[1])])
    read = data.get("read")
    if isinstance(read, str) and len(read) == len(out["read"]):
        mine = set(benches.readable_index(msg))
        out["read"] = "".join(c if i in mine and c in ciphers.ALPHABET else benches.UNREAD for i, c in enumerate(read))
    return out


class Game:
    def __init__(self):
        self.band = 0
        self.pos = START_POS
        self.captured = None             # the message on the bench
        self.filed = []                  # message ids, in the order they were decoded
        self.wrong = {}                  # message id -> times File was pressed and it did not match
        self.benches = {}                # message id -> the player's decoders and reading
        self.rungs = {}                  # message id -> hint rungs opened (1 to 3)
        self.tally = {key: 0 for key in TALLY_KEYS}
        self.verdict = None              # the last File result (not saved)
        self._drag_from = None           # where a drag of the knob started (not saved)

    # ---- the dial --------------------------------------------------------------------------------------------------
    def _stations(self):
        return messages.in_band(self.band)

    def _nearest(self):
        stations = self._stations()
        index, offset = dial.nearest([m["position"] for m in stations], self.pos)
        return stations[index], offset

    def _lock(self):
        station, offset = self._nearest()
        if offset <= dial.LOCK and station["id"] != self.captured:
            self.captured = station["id"]
            self.verdict = None
            return True
        return False

    def _move(self, pos, live=False):
        pos = max(0, min(dial.POS_MAX, pos))
        if self._drag_from is None:
            self._drag_from = self.pos
        self.pos = pos
        if not live:
            if pos != self._drag_from:
                self.tally["turns"] += 1
            self._drag_from = None
        return self._lock()

    def _turn_message(self, locked):
        station, offset = self._nearest()
        if locked:
            return "Locked on to %s: %s." % (self._khz_text(), station["title"])
        return dial.strength_words(offset)

    def _khz_text(self):
        return "%d kHz" % dial.khz(self.band, self.pos)

    def tune_to(self, msg):
        self.band = msg["band"]
        self._drag_from = None
        self._move(msg["position"])
        return self.view("Locked on to %s: %s." % (self._khz_text(), msg["title"]))

    # ---- the bench -------------------------------------------------------------------------------------------------
    @property
    def message(self):
        return messages.BY_ID[self.captured] if self.captured else None

    def bench_of(self, msg):
        if msg["id"] in self.filed:
            return benches.solved(msg)
        return self.benches.get(msg["id"]) or benches.blank(msg)

    def _editable(self):
        msg = self.message
        if msg is None:
            return None, self.view("Tune to a station first: there is nothing on the bench.", ok=False)
        if msg["id"] in self.filed:
            return None, self.view("This one is already in the Logbook.", ok=False)
        if msg["id"] not in self.benches:
            self.benches[msg["id"]] = benches.blank(msg)
        self.verdict = None
        return msg, None

    def decoder(self, slot, name):
        msg, reply = self._editable()
        if reply:
            return reply
        steps = self.benches[msg["id"]]["steps"]
        if _int(slot, 1, 2) is None or not isinstance(name, str) or (name and name not in ciphers.DECODERS):
            return self.view("There is no such decoder.", ok=False)
        if slot == 2 and not steps:
            return self.view("Choose the first step before the second.", ok=False)
        if not name:
            del steps[slot - 1:]
            return self.view("Step %d cleared." % slot)
        entry = [name, _setting(name, {})]
        if slot - 1 < len(steps):
            if steps[slot - 1][0] != name:
                steps[slot - 1] = entry
        else:
            steps.append(entry)
        kind = messages.encode(msg)[0]
        if not benches.fits(kind, slot - 1, name):
            return self.view("%s cannot read this signal. Try another." % toolkit.name_of(name), ok=False)
        return self.view("%s is on the bench." % toolkit.name_of(name))

    def setting(self, request):
        msg, reply = self._editable()
        if reply:
            return reply
        steps = self.benches[msg["id"]]["steps"]
        slot = _int(request.get("slot"), 1, len(steps))
        if slot is None:
            return self.view("Choose a decoder first.", ok=False)
        name = steps[slot - 1][0]
        if name not in ("shift", "keyword"):
            return self.view("%s has nothing to set." % toolkit.name_of(name), ok=False)
        steps[slot - 1][1] = _setting(name, request)
        if name == "shift":
            return self.view("Shift wheel at %d." % steps[slot - 1][1]["shift"])
        return self.view("Key word: %s." % (steps[slot - 1][1]["key"] or "none"))

    def read(self, i, letter, fill_all):
        msg, reply = self._editable()
        if reply:
            return reply
        mine = benches.readable_index(msg)
        if _int(i) not in mine or not isinstance(letter, str) or (letter and (len(letter) != 1 or letter.upper() not in ciphers.ALPHABET)):
            return self.view("There is nothing to write there.", ok=False)
        bench = self.benches[msg["id"]]
        raw = messages.encode(msg)[1]
        spots = [j for j in mine if raw[j] == raw[i]] if fill_all else [i]
        chars = list(bench["read"])
        for j in spots:
            chars[j] = letter.upper() or benches.UNREAD
        bench["read"] = "".join(chars)
        if not letter:
            return self.view("Rubbed out.")
        return self.view("%s written%s." % (letter.upper(), "" if len(spots) == 1 else " in %d places" % len(spots)))

    def clear(self):
        msg, reply = self._editable()
        if reply:
            return reply
        self.benches[msg["id"]]["read"] = benches.blank(msg)["read"]
        return self.view("Your reading is rubbed out.")

    def file(self):
        msg = self.message
        if msg is None:
            return self.view("Tune to a station first: there is nothing to file.", ok=False)
        if msg["id"] in self.filed:
            return self.view("This one is already in the Logbook.", ok=False)
        bench = self.bench_of(msg)
        text, note = benches.output(msg, bench)
        if not text:
            return self.view(note, ok=False)
        if benches.GAP in text:
            return self.view("Some symbols are not read yet. There is no hurry.", ok=False)
        self.tally["attempts"] += 1
        if not benches.matches(msg, text):
            self.wrong[msg["id"]] = self.wrong.get(msg["id"], 0) + 1
            self.verdict = {"kind": "wrong", "title": "Not quite a message yet", "text": "Nothing is lost. Change what you like and try again."}
            return self.view("That does not read as a message yet. Nothing is lost.")
        self.filed.append(msg["id"])
        self.benches.pop(msg["id"], None)
        self.verdict = {"kind": "filed", "title": "Filed in the Logbook", "text": msg["plain"], "after": msg["after"]}
        return self.view("Decoded and filed: %s" % msg["plain"])

    def hint(self):
        """Open the next rung of this message's ladder. Free, never touches a record, counted once per press."""
        msg = self.message
        if msg is None:
            return self.view("Tune to a station first: hints are about the message on the bench.", ok=False)
        if msg["id"] in self.filed:
            return self.view("This one is already in the Logbook.", ok=False)
        rung = min(self.rungs.get(msg["id"], 0), hints.rung_cap(difficulty))
        new = hints.next_rung(rung, difficulty)
        if new is None:
            if difficulty == "hard":
                return self.view("Hard has no answer step. The Difficulty panel can switch to Normal or Easy if you want it.", ok=False)
            return self.view("That is every hint there is for this message.", ok=False)
        self.rungs[msg["id"]] = new
        self.tally["hints"] += 1
        self.benches[msg["id"]] = hints.apply_rung(msg, self.benches.get(msg["id"]) or benches.blank(msg), new)
        words = {1: "Nudge opened.", 2: "Hint opened: the decoders are on the bench.", 3: "Answer opened: the settings are filled in and the first word is shown."}[new]
        if new == 2 and rung == 0:
            words = "Nudge and hint opened: the decoders are on the bench."
        return self.view(words)

    # ---- save ------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.band:
            data["band"] = self.band
        if self.pos != START_POS:
            data["pos"] = self.pos
        if self.captured:
            data["captured"] = self.captured
        if self.filed:
            data["filed"] = list(self.filed)
        if self.wrong:
            data["wrong"] = dict(sorted(self.wrong.items()))
        kept = {mid: {"steps": [[n, dict(s)] for n, s in b["steps"]], "read": b["read"]} for mid, b in sorted(self.benches.items())
                if b != benches.blank(messages.BY_ID[mid])}
        if kept:
            data["benches"] = kept
        rungs = {mid: n for mid, n in sorted(self.rungs.items()) if n}
        if rungs:
            data["rungs"] = rungs
        tally = {k: v for k, v in self.tally.items() if v}
        if tally:
            data["tally"] = tally
        earned = achievements.earned(self._achievement_facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back (load() has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own; a bad field falls back to its default."""
        data = data if isinstance(data, dict) else {}
        self.__init__()
        filed = data.get("filed") if isinstance(data.get("filed"), list) else []
        for mid in filed:
            if isinstance(mid, str) and mid in messages.BY_ID and mid not in self.filed:
                self.filed.append(mid)
        band = _int(data.get("band"), 0, len(messages.BANDS) - 1, 0)
        self.band = band if messages.band_open(self.filed, band) else 0
        self.pos = _int(data.get("pos"), 0, dial.POS_MAX, START_POS)
        captured = data.get("captured")
        if isinstance(captured, str) and captured in messages.BY_ID and messages.band_open(self.filed, messages.BY_ID[captured]["band"]):
            self.captured = captured
        raw = data.get("wrong") if isinstance(data.get("wrong"), dict) else {}
        self.wrong = {mid: _int(n, 1) for mid, n in raw.items() if mid in messages.BY_ID and _int(n, 1)}
        raw = data.get("benches") if isinstance(data.get("benches"), dict) else {}
        cleaned = {mid: clean_bench(messages.BY_ID[mid], b) for mid, b in raw.items() if mid in messages.BY_ID and mid not in self.filed}
        self.benches = {mid: b for mid, b in cleaned.items() if b != benches.blank(messages.BY_ID[mid])}
        raw = data.get("rungs") if isinstance(data.get("rungs"), dict) else {}
        self.rungs = {mid: _int(n, 1, 3) for mid, n in raw.items() if mid in messages.BY_ID and _int(n, 1, 3)}
        tally = data.get("tally") if isinstance(data.get("tally"), dict) else {}
        self.tally = {key: _int(tally.get(key), default=0) for key in TALLY_KEYS}

    # ---- the view --------------------------------------------------------------------------------------------------
    def decoders_used(self):
        return toolkit.decoders_used([[n for n, _s in messages.solution_steps(messages.BY_ID[mid])] for mid in self.filed])

    def _facts(self):
        """The numbers the goals are read from."""
        return {"filed": self.filed, "decoders": len(self.decoders_used()), "sharp": sum(1 for mid in self.filed if mid not in self.wrong)}

    def _achievement_facts(self):
        return achievements.facts(self.filed, self.wrong, self.tally["turns"])

    def _receiver(self):
        station, offset = self._nearest()
        stations = []
        for m in self._stations():
            done = m["id"] in self.filed
            stations.append({"id": m["id"], "number": m["number"], "pos": m["position"], "title": m["title"] if done else "", "filed": done,
                             "current": m["id"] == self.captured})
        bands = [{"number": b + 1, "name": band["name"], "open": messages.band_open(self.filed, b), "current": b == self.band,
                  "decoded": messages.band_count(self.filed, b), "total": len(band["messages"])} for b, band in enumerate(messages.BANDS)]
        locked = offset <= dial.LOCK
        preview = ""
        if not locked and dial.noise_level(offset) < 1.0:
            kind, raw = messages.encode(station)
            preview = dial.garble(raw[:44] if kind == "letters" else " ".join(raw[:8]), dial.noise_level(offset))
        label = "Scope: " + dial.strength_words(offset)
        return {"band": self.band + 1, "band_name": messages.BANDS[self.band]["name"], "blurb": messages.BANDS[self.band]["blurb"],
                "bands": bands, "stations": stations, "pos": self.pos, "pos_max": dial.POS_MAX, "khz": self._khz_text(), "locked": locked,
                "strength": dial.strength_words(offset), "preview": preview, "scope": render.scope_svg(self.pos, offset, label),
                "knob": render.dial_svg(self.pos), "open_at": messages.OPEN_AT}

    def _totals(self):
        return {"decoded": len(self.filed), "total": messages.TOTAL, "decoders": len(self.decoders_used()), "decoders_total": len(toolkit.IDS),
                "bands": messages.bands_done(self.filed), "bands_total": len(messages.BANDS), "hints": self.tally["hints"]}

    def _logbook(self):
        out = []
        for b, band in enumerate(messages.BANDS):
            entries = []
            for m in messages.in_band(b):
                if m["id"] not in self.filed:
                    continue
                kind, raw = messages.encode(m)
                entries.append({"id": m["id"], "number": m["number"], "title": m["title"], "plain": m["plain"], "after": m["after"],
                                "signal": raw if kind == "letters" else " ".join(raw),
                                "how": ", then ".join(toolkit.name_of(n) for n, _s in messages.solution_steps(m))})
            out.append({"number": b + 1, "name": band["name"], "open": messages.band_open(self.filed, b), "total": len(band["messages"]),
                        "ids": [{"id": m["id"], "number": m["number"], "filed": m["id"] in self.filed} for m in messages.in_band(b)],
                        "entries": entries})
        return out

    def view(self, message="", ok=True):
        msg = self.message
        return {"ok": ok, "message": message, "receiver": self._receiver(),
                "bench": bench_view.view(msg, self.bench_of(msg), msg["id"] in self.filed) if msg else None,
                "verdict": self.verdict, "totals": self._totals(), "tally": dict(self.tally), "logbook": self._logbook(),
                "toolkit": toolkit.shelf(self.decoders_used()), "goals": goals.next_goals(self._facts()), "difficulty": difficulty, "info": info.view(),
                "achievements": achievements.view(self._achievement_facts()), "achievements_summary": achievements.summary(self._achievement_facts()),
                "hint": hints.view(msg, self.filed, self.rungs.get(msg["id"], 0) if msg else 0, difficulty)}


game = Game()


def _dispatch(g, action, request):
    if action == "open":
        return g.view()
    if action == "reset":
        g.__init__()
        return g.view("Starting over.")
    if action == "band":
        band = _int(request.get("band"), 1, len(messages.BANDS))
        if band is None:
            return g.view("There is no such band.", ok=False)
        if not messages.band_open(g.filed, band - 1):
            return g.view("%s opens when %d messages of the band before it are decoded." % (messages.BANDS[band - 1]["name"], messages.OPEN_AT), ok=False)
        g.band = band - 1
        g._drag_from = None
        g._lock()
        return g.view("%s band." % messages.BANDS[g.band]["name"])
    if action == "tune":
        pos = _int(request.get("pos"), 0, dial.POS_MAX)
        if pos is None:
            return g.view("The knob does not go there.", ok=False)
        locked = g._move(pos, live=request.get("live") is True)
        return g.view(g._turn_message(locked))
    if action == "turn":
        by = _int(request.get("by"), -dial.POS_MAX, dial.POS_MAX)
        if by is None:
            return g.view("The knob does not go there.", ok=False)
        g._drag_from = None
        locked = g._move(g.pos + by)
        return g.view(g._turn_message(locked))
    if action == "jump":
        mid = request.get("id")
        if not isinstance(mid, str) or mid not in messages.BY_ID:
            return g.view("There is no such station.", ok=False)
        msg = messages.BY_ID[mid]
        if not messages.band_open(g.filed, msg["band"]):
            return g.view("That band is not open yet.", ok=False)
        return g.tune_to(msg)
    if action == "next":
        waiting = [m for m in messages.ALL if m["id"] not in g.filed and messages.band_open(g.filed, m["band"])]
        if not waiting:
            return g.view("Every message has been decoded.", ok=False)
        after = [m for m in waiting if (m["band"], m["number"]) > ((g.message["band"], g.message["number"]) if g.message else (g.band, 0))]
        return g.tune_to((after or waiting)[0])
    if action == "decoder":
        return g.decoder(request.get("slot"), request.get("name"))
    if action == "setting":
        return g.setting(request)
    if action == "read":
        return g.read(request.get("i"), request.get("letter"), request.get("all") is True)
    if action == "clear":
        return g.clear()
    if action == "file":
        return g.file()
    if action == "hint":
        return g.hint()
    if action == "difficulty":
        global difficulty
        level = request.get("level")
        if level not in DIFFICULTIES:
            return g.view("That is not a difficulty.", ok=False)
        difficulty = level
        return g.view()
    return {"error": "unknown action " + repr(action)}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    return json.dumps(_dispatch(game, action, request))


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
        refresh = getattr(js.window, "radioDecodeRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
