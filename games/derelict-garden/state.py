"""Derelict Garden -- what a player has done, and how it is saved.

Everything that counts only goes up: the best growth of every plant, restored sections, tidy marks, rearrangements and placements. Only the layout of
fixtures can be undone. Sections are named "s1".."s12"; a plant instance is an index into its board's "plants"."""

import achievements
import plants
import render
import rules
import sections

SCHEMA = 1
MAX_COUNT = 10 ** 7
NEEDS_OF = {p["id"]: p["needs"] for p in plants.ALL}


def _int(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def _cell(text):
    """A stored square: JSON keys are text."""
    if isinstance(text, str) and text.isdigit() and len(text) <= 2:
        return int(text)
    return None


class State:
    def __init__(self):
        self.current = sections.ORDER[0]
        self.layouts = {}          # section id -> {cell: item}
        self.best = {}             # section id -> [stage per plant instance]
        self.restored = set()
        self.tidy = set()
        self.tries = {}            # section id -> placements since it was last emptied
        self.helped = set()        # sections whose Answer layout was placed in this try (no tidy mark for that try)
        self.moved = {}            # section id -> rearrangements made after something had grown
        self.placements = 0
        self.decor = {}            # section id -> {cell: ornament}
        self.rungs = {}            # section id -> hint rungs open now

    # ---- reading -------------------------------------------------------------------------------------------------------
    def layout(self, sid=None):
        return self.layouts.get(sid or self.current, {})

    def judged(self, sid=None):
        sid = sid or self.current
        return rules.judge(sections.BY_ID[sid], self.layout(sid), NEEDS_OF)

    def best_of(self, sid):
        return self.best.get(sid) or [0] * len(sections.BY_ID[sid]["plants"])

    def found(self):
        """Plant ids that have reached full bloom anywhere, in card order."""
        hit = set()
        for sid, row in self.best.items():
            hit.update(pid for pid, stage in zip(sections.BY_ID[sid]["plants"], row) if stage >= rules.BLOOM)
        return [p["id"] for p in plants.ALL if p["id"] in hit]

    def facts(self):
        return achievements.facts(self.best, self.restored, self.found(), self.tidy, self.moved, self.placements)

    def grow(self, sid):
        """Keep the best stage of every plant. Returns [(index, new stage)] for those that went up."""
        old = self.best_of(sid)
        new = [max(a, row["stage"]) for a, row in zip(old, self.judged(sid))]
        if new == old:
            return []
        self.best[sid] = new
        return [(i, b) for i, (a, b) in enumerate(zip(old, new)) if b > a]

    # ---- save ----------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh garden is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != sections.ORDER[0]:
            data["current"] = self.current
        layouts = {s: {str(c): i for c, i in sorted(v.items())} for s, v in self.layouts.items() if v}
        if layouts:
            data["layouts"] = layouts
        if self.best:
            data["best"] = {s: list(v) for s, v in self.best.items()}
        for key, value in (("restored", self.restored), ("tidy", self.tidy), ("helped", self.helped)):
            if value:
                data[key] = sorted(value)
        for key, value in (("tries", self.tries), ("moved", self.moved), ("rungs", self.rungs)):
            kept = {s: n for s, n in value.items() if n}
            if kept:
                data[key] = kept
        if self.placements:
            data["placements"] = self.placements
        decor = {s: {str(c): i for c, i in sorted(v.items())} for s, v in self.decor.items() if v}
        if decor:
            data["decor"] = decor
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned        # written for the hub's dashboard, never read back (load has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own, so a damaged or hand-edited save can never crash the garden."""
        self.__init__()
        data = data if isinstance(data, dict) else {}

        def table(key):
            value = data.get(key)
            if not isinstance(value, dict):
                return {}
            return {s: v for s, v in value.items() if s in sections.BY_ID}

        def listed(key):
            value = data.get(key)
            return {s for s in value if isinstance(s, str) and s in sections.BY_ID} if isinstance(value, list) else set()

        if data.get("current") in sections.ORDER:
            self.current = data["current"]
        for sid, cells in table("layouts").items():
            board = sections.BY_ID[sid]
            left = rules.stock(board)
            layout = {}
            for key, item in list(cells.items() if isinstance(cells, dict) else [])[:100]:
                cell = _cell(key)
                if cell is not None and isinstance(item, str) and left.get(item, 0) > 0 and rules.accepts(board, cell, item):
                    layout[cell] = item
                    left[item] -= 1
            if layout:
                self.layouts[sid] = layout
        for sid, row in table("best").items():
            size = len(sections.BY_ID[sid]["plants"])
            if isinstance(row, list):
                row = [_int(v, 0, rules.BLOOM, 0) for v in row[:size]]
                row += [0] * (size - len(row))
                if any(row):
                    self.best[sid] = row
        for sid in list(self.layouts):
            self.grow(sid)
        # a restored mark needs every plant to have bloomed at least once; a tidy mark needs the section restored
        self.restored = {s for s in listed("restored") if min(self.best_of(s)) >= rules.BLOOM}
        self.restored |= {s for s in self.layouts if rules.is_full_bloom(self.judged(s))}
        self.tidy = listed("tidy") & self.restored
        self.helped = listed("helped")
        for key, target, high in (("tries", self.tries, MAX_COUNT), ("moved", self.moved, MAX_COUNT), ("rungs", self.rungs, 3)):
            for sid, n in table(key).items():
                if _int(n, 1, high):
                    target[sid] = n
        self.placements = _int(data.get("placements"), 0, MAX_COUNT, 0)
        for sid, cells in table("decor").items():
            board = sections.BY_ID[sid]
            if sid not in self.restored or not isinstance(cells, dict):
                continue
            kept = {}
            for key, item in list(cells.items())[:100]:
                cell = _cell(key)
                if cell is not None and isinstance(item, str) and item in render.ORNAMENT_IDS and decorable(board, cell):
                    kept[cell] = item
            if kept:
                self.decor[sid] = kept


def decorable(board, cell):
    """Ornaments stand on open floor or on the hull, never on a planted or a potting bed."""
    return 0 <= cell < board["size"] ** 2 and cell not in board["beds"] and cell not in board["plots"]
