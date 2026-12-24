"""Space Museum -- what is kept, and how it is saved and loaded. Nothing kept here can be taken away: a met brief stays met, and an object from
another game stays on the donations ledger once it has arrived (the other game's save is where it came from; this is only the memory of it)."""

import re

import catalogue
import layout
import progress
import rooms

SCHEMA = 1
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_SEEN = 3000


def _table(data, key):
    value = data.get(key)
    return value if isinstance(value, dict) else {}


class State:
    def __init__(self):
        self.room = rooms.ORDER[0]
        self.layout = {}            # room id -> {slot: object id}
        self.done = []              # job ids, in the order they were first met
        self.seen = {}              # site object id -> day it arrived ("" if unknown)
        self.new = []               # object ids (finds and arrivals) not yet looked at
        self.signs = {}             # room id -> [first word, second word]
        self.cards = {}             # "r05.5" -> a card word on a case
        self.looks = {}             # room id -> 1..3 (0 is the ordinary look, not stored)
        self.rungs = {}             # job id -> suggestion rungs open
        self.marks = {}             # what has ever happened: placed, site, opinion (True) and games, themes (most at once)

    # ---- what the player holds ---------------------------------------------------------------------------------------
    def held_ids(self):
        return list(catalogue.STARTER_IDS) + self.find_ids() + list(self.seen)

    def find_ids(self):
        return progress.find_ids(self.done, len(self.signs))

    def arrive(self, oid, day):
        """A site object has been found in another game's save. Returns True the first time."""
        if not catalogue.SITE_ID.match(oid) or oid in self.seen or len(self.seen) >= MAX_SEEN:
            return False
        self.seen[oid] = day if DATE.match(day or "") else ""
        self.new.append(oid)
        return True

    def note_display(self, cat):
        """Remember the most that has ever been on display at once (achievements never go backwards)."""
        shown = [cat.get(o) for slots in self.layout.values() for o in slots.values()]
        shown = [o for o in shown if o]
        if shown:
            self.marks["placed"] = True
        if any(o["game"] for o in shown):
            self.marks["site"] = True
        for key, count in (("games", len({o["game"] for o in shown if o["game"]})), ("themes", len({o["theme"] for o in shown}))):
            if count > self.marks.get(key, 0):
                self.marks[key] = count

    # ---- save --------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh museum is written. A fresh game saves as {}."""
        data = {}
        if self.room != rooms.ORDER[0]:
            data["room"] = self.room
        if self.layout:
            data["layout"] = layout.copy(self.layout)
        if self.done:
            data["done"] = list(self.done)
        if self.seen:
            data["seen"] = dict(self.seen)
        if self.new:
            data["new"] = list(self.new)
        for key in ("signs", "cards", "looks", "rungs", "marks"):
            value = getattr(self, key)
            if value:
                data[key] = {k: list(v) if isinstance(v, list) else v for k, v in value.items()}
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own."""
        data = data if isinstance(data, dict) else {}
        self.__init__()
        if data.get("room") in rooms.ORDER:
            self.room = data["room"]
        self.layout = layout.clean(data.get("layout"))
        done = data.get("done")
        for job in done if isinstance(done, list) else []:
            if isinstance(job, str) and job in rooms.JOBS and job not in self.done:
                self.done.append(job)
        for oid, day in _table(data, "seen").items():
            if isinstance(oid, str) and isinstance(day, str):
                self.arrive(oid, day)
        for room_id, words in _table(data, "signs").items():
            if (room_id in rooms.BY_ID and isinstance(words, list) and len(words) == 2 and words[0] in rooms.SIGN_FIRST
                    and words[1] in rooms.SIGN_SECOND):
                self.signs[room_id] = list(words)
        cases = {"%s.%s" % c for c in rooms.CASE_SLOTS}
        for key, word in _table(data, "cards").items():
            if key in cases and word in rooms.CARD_WORDS:
                self.cards[key] = word
        for room_id, look in _table(data, "looks").items():
            if room_id in rooms.BY_ID and "%s.b" % room_id in self.done and type(look) is int and 0 < look < len(rooms.LOOKS):
                self.looks[room_id] = look
        for job, rung in _table(data, "rungs").items():
            if job in rooms.JOBS and type(rung) is int and 1 <= rung <= 3:
                self.rungs[job] = rung
        marks = _table(data, "marks")
        for key in ("placed", "site", "opinion"):
            if marks.get(key) is True:
                self.marks[key] = True
        for key, top in (("games", 100), ("themes", 8)):
            if type(marks.get(key)) is int and 0 < marks[key] <= top:
                self.marks[key] = marks[key]
        held = set(self.held_ids())
        new = data.get("new")
        self.new = []
        for oid in new if isinstance(new, list) else []:
            if isinstance(oid, str) and oid in held and oid not in self.new:
                self.new.append(oid)
