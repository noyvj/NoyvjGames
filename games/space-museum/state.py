"""Space Museum -- what is kept, and how it is saved and loaded. Nothing kept here can be taken away: a met brief stays met, and an object from
another game stays on the donations ledger once it has arrived (the other game's save is where it came from; this is only the memory of it)."""

import re

import catalogue
import layout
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
        self.new = []               # site object ids not yet looked at

    # ---- what the player holds ---------------------------------------------------------------------------------------
    def held_ids(self):
        return list(catalogue.STARTER_IDS) + self.find_ids() + list(self.seen)

    def find_ids(self):
        return []

    def arrive(self, oid, day):
        """A site object has been found in another game's save. Returns True the first time."""
        if not catalogue.SITE_ID.match(oid) or oid in self.seen or len(self.seen) >= MAX_SEEN:
            return False
        self.seen[oid] = day if DATE.match(day or "") else ""
        self.new.append(oid)
        return True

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
        new = data.get("new")
        self.new = [i for i in (new if isinstance(new, list) else []) if isinstance(i, str) and i in self.seen]
