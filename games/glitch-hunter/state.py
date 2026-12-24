"""Glitch Hunter -- what is kept and saved. Every stored move list is replayed on load; anything that no longer does what it claims is dropped."""

import rooms
import rules

SCHEMA = 1
MAX_MOVES = 400


def clean_moves(value):
    if not isinstance(value, str) or len(value) > MAX_MOVES or any(c not in rules.ACTIONS for c in value):
        return None
    return value


def upto(room, moves, event):
    """The moves cut right after the first time they make `event` happen, or None when they never do."""
    result = rules.replay(room, moves)
    if result is None:
        return None
    for name, n in result[1]:
        if name == event:
            return moves[:n]
    return None


def leaves_cleanly(room, moves):
    result = rules.replay(room, moves)
    if result is None or result[1] or not moves or result[0].you != room.exit:
        return False
    return True


class State:
    def __init__(self):
        self.current = rooms.ALL[0].id
        self.moves = ""                 # this attempt, from the room's start
        self.poke = False               # Free Poke: the exit does not end an attempt
        self.found = {}                 # room id -> {event: shortest moves you have used}
        self.left = {}                  # room id -> moves of a way out that broke nothing
        self.checked = set()            # honest rooms signed off
        self.rungs = {}                 # "room:event" -> hint rungs opened
        self.resets = 0                 # resets after a find
        self.poke_found = False

    def found_events(self):
        return [(rid, event) for rid in self.found for event in self.found[rid]]

    def to_dict(self):
        out = {}
        if self.current != rooms.ALL[0].id:
            out["current"] = self.current
        for name in ("moves", "poke", "resets", "poke_found"):
            if getattr(self, name):
                out[name] = getattr(self, name)
        if self.found:
            out["found"] = {r: dict(v) for r, v in sorted(self.found.items())}
        if self.left:
            out["left"] = dict(sorted(self.left.items()))
        if self.checked:
            out["checked"] = sorted(self.checked)
        if self.rungs:
            out["rungs"] = dict(sorted(self.rungs.items()))
        return out

    def load(self, data):
        self.__init__()
        if not isinstance(data, dict):
            return
        current = data.get("current")
        if isinstance(current, str) and current in rooms.BY_ID:
            self.current = current
        found = data.get("found")
        for rid, pages in (found.items() if isinstance(found, dict) else ()):
            if rid not in rooms.BY_ID or not isinstance(pages, dict):
                continue
            for event, moves in pages.items():
                if rooms.glitch(rid, event) is None or clean_moves(moves) is None:
                    continue
                cut = upto(rooms.BY_ID[rid], moves, event)
                if cut:
                    self.found.setdefault(rid, {})[event] = cut
        left = data.get("left")
        for rid, moves in (left.items() if isinstance(left, dict) else ()):
            if rid in rooms.BY_ID and clean_moves(moves) and leaves_cleanly(rooms.BY_ID[rid], moves):
                self.left[rid] = moves
        checked = data.get("checked")
        for rid in (checked if isinstance(checked, list) else ()):
            if isinstance(rid, str) and rid in rooms.DECOYS and rid in self.left:
                self.checked.add(rid)
        rungs = data.get("rungs")
        for name, n in (rungs.items() if isinstance(rungs, dict) else ()):
            if not isinstance(name, str) or ":" not in name or type(n) is not int or not 1 <= n <= 3:
                continue
            rid, event = name.split(":", 1)
            if rid in rooms.BY_ID and (event == "none" or rooms.glitch(rid, event)):
                self.rungs[name] = n
        resets = data.get("resets")
        if type(resets) is int and 0 < resets <= 100000 and self.found:
            self.resets = resets
        self.poke = data.get("poke") is True
        self.poke_found = data.get("poke_found") is True and bool(self.found)
        moves = clean_moves(data.get("moves"))
        if moves and rules.replay(rooms.BY_ID[self.current], moves) is not None:
            self.moves = moves
