"""Assembly Line -- what the player has made, what is on each floor, and how both are saved.

Only facts are kept (medals, orders shipped unaided, the designs in the Design Book, the shapes made and the pieces left on each floor);
everything else is worked out from them. A fresh game saves as {}, and load() checks every field on its own."""

import achievements
import floors
import line
import parts

SCHEMA = 1
BOOK_LIMIT = 30          # designs kept for one order (the best of each figure is never dropped)
UNDO_LIMIT = 40


class State:
    def __init__(self):
        self.medals = {}                 # order id -> set of metrics. Being here at all means the toy has been delivered
        self.own = set()                 # orders delivered with no suggestion since the floor was last empty
        self.book = {}                   # floor id -> [design code], oldest first
        self.cabinet = set()             # shapes made on a working line
        self.floors = {}                 # floor id -> {anchor: (tool, dir)}
        self.current = None              # the floor on screen
        self.hinted = set()              # floors a suggestion was taken on since they were last empty
        # not saved
        self.history = []                # earlier layouts of the current floor
        self.last = None                 # the piece placed last (for "follow my taps")
        self.rung = 0
        self.report = None               # the last run, shown until the floor changes

    # ---- the floor on screen -----------------------------------------------------------------------------------------
    def enter(self, fid):
        self.current = fid
        self.history, self.last, self.rung, self.report = [], None, 0, None

    def leave(self):
        self.enter(None)

    @property
    def layout(self):
        return self.floors.get(self.current, {})

    def change(self, layout, last=None):
        """Every change to the pieces goes through here (for Step back)."""
        if layout == self.layout:
            return
        self.history = (self.history + [dict(self.layout)])[-UNDO_LIMIT:]
        self._set(layout)
        self.last, self.rung, self.report = last, 0, None

    def _set(self, layout):
        if layout:
            self.floors[self.current] = dict(layout)
        else:
            self.floors.pop(self.current, None)
            self.hinted.discard(self.current)

    def undo(self):
        if not self.history:
            return False
        was = self.current in self.hinted
        self._set(self.history.pop())
        if was and self.layout:
            self.hinted.add(self.current)
        self.last, self.rung, self.report = None, 0, None
        return True

    # ---- shipping ----------------------------------------------------------------------------------------------------
    def ship(self, result):
        """Record a working run of the current floor. Returns what is new."""
        fid, layout = self.current, self.layout
        new = {"first": False, "medals": [], "design": False, "shapes": []}
        seen = [parts.shape_of(i) for i in result["made"] + result["delivered"]]
        seen += [parts.shape_of(item) for path in result["paths"] for _c, item in path]
        for shape in seen:
            if shape not in self.cabinet:
                self.cabinet.add(shape)
                new["shapes"].append(shape)
        new["design"] = self._keep(fid, line.encode(layout))
        if fid == floors.FREE_ID:
            return new
        got = set(floors.medals_of(fid, layout))
        new["first"] = fid not in self.medals
        new["medals"] = [m for m in floors.METRICS if m in got and m not in self.medals.get(fid, ())]
        self.medals[fid] = self.medals.get(fid, set()) | got
        if fid not in self.hinted:
            self.own.add(fid)
        return new

    def _keep(self, fid, code):
        designs = self.book.setdefault(fid, [])
        if code in designs:
            return False
        designs.append(code)
        while len(designs) > BOOK_LIMIT:
            designs.pop(_spare(fid, designs))
        return True

    # ---- what follows from the facts ---------------------------------------------------------------------------------
    def facts(self):
        return achievements.facts(self.medals, self.own, self.book, self.cabinet)

    def next_order(self):
        """The order to offer next: the first not delivered, then the first missing a medal, then the first of all."""
        for fid in floors.IDS:
            if fid not in self.medals:
                return fid
        for fid in floors.IDS:
            if len(self.medals[fid]) < 3:
                return fid
        return floors.IDS[0]

    # ---- save --------------------------------------------------------------------------------------------------------
    def to_dict(self):
        data = {}
        if self.medals:
            data["medals"] = {fid: [m for m in floors.METRICS if m in got] for fid, got in sorted(self.medals.items())}
        if self.own:
            data["own"] = sorted(self.own)
        if self.book:
            data["book"] = {fid: list(codes) for fid, codes in sorted(self.book.items()) if codes}
        if self.cabinet:
            data["cabinet"] = sorted(self.cabinet)
        if self.floors:
            data["floors"] = {fid: line.encode(layout) for fid, layout in sorted(self.floors.items())}
        if self.hinted:
            data["hinted"] = sorted(self.hinted)
        if self.current:
            data["current"] = self.current
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned          # written for the hub's dashboard, never read back
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        data = data if isinstance(data, dict) else {}
        self.__init__()

        def table(key):
            return data.get(key) if isinstance(data.get(key), dict) else {}

        def texts(value):
            return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []

        for fid, got in table("medals").items():
            if fid in floors.ORDERS and isinstance(got, list):
                self.medals[fid] = {m for m in texts(got) if m in floors.METRICS}
        self.own = {fid for fid in texts(data.get("own")) if fid in self.medals}
        for fid, codes in table("book").items():
            if not floors.known(fid):
                continue
            kept = []
            for code in texts(codes):
                layout = floors.decode(fid, code)
                if layout and code not in kept and floors.run(fid, layout)["ok"]:
                    kept.append(code)
            if kept:
                self.book[fid] = kept[-BOOK_LIMIT:]
        self.cabinet = {s for s in texts(data.get("cabinet")) if s in parts.SHAPES}
        for fid, code in table("floors").items():
            if floors.known(fid):
                layout = floors.decode(fid, code)
                if layout:
                    self.floors[fid] = layout
        self.hinted = {fid for fid in texts(data.get("hinted")) if floors.known(fid)}
        current = data.get("current")
        self.current = current if floors.known(current) else None


def _spare(fid, designs):
    """The index of the oldest design that is not the best at any figure."""
    figures = [line.figures(floors.decode(fid, c)) for c in designs]
    best = {min(range(len(designs)), key=lambda i: (figures[i][k], i)) for k in range(3)}
    return next(i for i in range(len(designs)) if i not in best)
