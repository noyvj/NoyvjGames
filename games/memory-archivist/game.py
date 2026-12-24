"""Memory Archivist -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                      the current view
  memory {id}               open a memory (its bank must be open)
  step {by}                 the memory before or after (-1 or 1), among the open ones
  next                      the next open memory not yet restored
  add {scrap}               put a loose scrap in the first empty slot
  place {scrap, slot}       put a scrap in a slot (from the tray, or from another slot: then the two swap)
  move {slot, by}           swap the scrap in a slot with its neighbour (-1 up, 1 down)
  lift {slot}               take the scrap in a slot back to the tray
  scatter                   empty the strip (also to restore a restored memory again)
  clean {scrap}             read a corrupted scrap's chips (free)
  clean_all                 clean every scrap of this memory (easy only)
  check                     how many scraps are in the right place (never which)
  hint                      open the next rung of this memory's suggestions (nudge, hint, answer); free
  place_answer              lay the whole order out (after the answer rung is open)
  read {id}                 a restored memory was read to the end
  timeline                  the station's whole story was opened
  difficulty {level}        easy, normal or hard: how much help is shown; never the rules
  reset                     start over (everything)
"""

import json

import achievements
import memories
import rules
import view

SCHEMA = 1
LEVELS = ("easy", "normal", "hard")
MAX_NUMBER = 10 ** 9

_MEMORIES = {}


def memory_of(memory_id):
    if memory_id not in _MEMORIES:
        _MEMORIES[memory_id] = rules.Memory(memories.BY_ID[memory_id])
    return _MEMORIES[memory_id]


def _int(value, low=0, high=MAX_NUMBER, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


class Game:
    def __init__(self):
        self.current = memories.ORDER[0]
        self.slots = {}                  # memory id -> scrap number or None for every place on the strip
        self.restored = set()
        self.clean = set()               # restored with no Check and without opening the answer
        self.nohint = set()              # restored without any suggestion
        self.cleaned = set()             # "id:scrap" for every corrupted scrap ever cleaned
        self.read = set()                # restored memories read to the end
        self.rungs = {}                  # memory id -> suggestion rungs open in this attempt
        self.checked = set()             # memory ids where Check was pressed in this attempt
        self.story = False               # the timeline was opened with everything restored
        self.tally = {"placed": 0, "checks": 0, "cleans": 0}
        self.difficulty = "normal"       # the page tells the engine; never saved

    # ---- what is where -------------------------------------------------------------------------------------------------
    @property
    def memory(self):
        return memory_of(self.current)

    def slots_of(self, memory_id):
        """What the strip holds. A restored memory shows its order until it is scattered again."""
        memory = memory_of(memory_id)
        if memory_id in self.slots:
            return self.slots[memory_id]
        return list(memory.solution) if memory_id in self.restored else [None] * memory.n

    def laid_out(self, memory_id):
        """Restored, and the strip shows it: nothing to move until it is scattered."""
        return memory_id in self.restored and self.slots_of(memory_id) == memory_of(memory_id).solution

    def is_clean_scrap(self, memory_id, k):
        return "%s:%d" % (memory_id, k) in self.cleaned

    def done_in(self, bank):
        return sum(1 for m in memories.BANKS[bank]["memories"] if m["id"] in self.restored)

    def open_bank(self, bank):
        return bank == 0 or self.done_in(bank - 1) >= memories.OPEN_AT

    def open_ids(self):
        return [i for i in memories.ORDER if self.open_bank(memories.BANK_OF[i]) or i in self.restored]

    def facts(self):
        return achievements.facts(self.restored, self.clean, self.nohint, self.cleaned, self.story, self.read)

    def view(self, message="", ok=True):
        return view.build(self, message, ok)

    def enter(self, memory_id):
        self.current = memory_id
        title = memories.BY_ID[memory_id]["title"]
        return self.view("%s. %s" % (title, "Restored." if memory_id in self.restored else "Scraps scattered."))

    # ---- moving scraps -------------------------------------------------------------------------------------------------
    def _editable(self):
        if self.laid_out(self.current):
            return "This memory is restored. Scatter it again if you would like to redo it."
        return ""

    def _store(self, slots):
        if any(k is not None for k in slots) or self.current in self.restored:
            self.slots[self.current] = slots
        else:
            self.slots.pop(self.current, None)

    def place(self, scrap, slot):
        memory = self.memory
        why = self._editable()
        if why:
            return self.view(why, ok=False)
        if _int(scrap, 0, memory.n - 1) is None or _int(slot, 0, memory.n - 1) is None:
            return self.view("There is no such scrap or slot.", ok=False)
        slots = list(self.slots_of(self.current))
        if slots[slot] == scrap:
            return self.view("That scrap is already there.", ok=False)
        if scrap in slots:
            slots[slots.index(scrap)] = slots[slot]
        slots[slot] = scrap
        self._store(slots)
        self.tally["placed"] += 1
        return self._after_move("Placed in slot %d." % (slot + 1))

    def add(self, scrap):
        slots = self.slots_of(self.current)
        if None not in slots:
            return self.view("The strip is full. Take a scrap out first, or move one.", ok=False)
        if scrap in slots:
            return self.view("That scrap is on the strip already.", ok=False)
        return self.place(scrap, slots.index(None))

    def move(self, slot, by):
        memory = self.memory
        why = self._editable()
        if why:
            return self.view(why, ok=False)
        if _int(slot, 0, memory.n - 1) is None or by not in (-1, 1) or not 0 <= slot + by < memory.n:
            return self.view("It cannot move that way.", ok=False)
        slots = list(self.slots_of(self.current))
        if slots[slot] is None:
            return self.view("That slot is empty.", ok=False)
        slots[slot], slots[slot + by] = slots[slot + by], slots[slot]
        self._store(slots)
        return self._after_move("Moved to slot %d." % (slot + by + 1))

    def lift(self, slot):
        why = self._editable()
        if why:
            return self.view(why, ok=False)
        slots = list(self.slots_of(self.current))
        if _int(slot, 0, self.memory.n - 1) is None or slots[slot] is None:
            return self.view("That slot is empty.", ok=False)
        slots[slot] = None
        self._store(slots)
        return self.view("Taken out of slot %d." % (slot + 1))

    def scatter(self):
        if all(k is None for k in self.slots_of(self.current)):
            return self.view("The scraps are all loose already.", ok=False)
        again = self.current in self.restored
        self.slots.pop(self.current, None)
        if again:
            self.rungs.pop(self.current, None)
            self.checked.discard(self.current)
            self.slots[self.current] = [None] * self.memory.n
        return self.view("Scattered. It stays restored in the Archive." if again else "The strip is empty.")

    def _after_move(self, message):
        memory = self.memory
        slots = self.slots_of(self.current)
        if None in slots:
            return self.view(message)
        if slots != memory.solution:
            return self.view(message + " The strip is full, but the memory does not play yet. Check says how many are in place.")
        return self.view(self._restore())

    def _restore(self):
        """Keep what a finished memory earns. Returns the sentence to show."""
        memory_id = self.current
        fresh = memory_id not in self.restored
        was_open = [self.open_bank(i) for i in range(len(memories.BANKS))]
        rung = self.rungs.get(memory_id, 0)
        self.restored.add(memory_id)
        clean = memory_id not in self.checked and rung < 3
        if clean:
            self.clean.add(memory_id)
        if rung == 0:
            self.nohint.add(memory_id)
        out = "The memory plays. %s is %s." % (memories.BY_ID[memory_id]["title"], "restored" if fresh else "whole again")
        if clean:
            out += " A clean run."
        for i, bank in enumerate(memories.BANKS):
            if self.open_bank(i) and not was_open[i]:
                out += " A new bank is open: %s." % bank["name"]
        return out

    # ---- clean, check, suggestions -------------------------------------------------------------------------------------
    def clean_scrap(self, scrap):
        memory = self.memory
        if _int(scrap, 0, memory.n - 1) is None or scrap not in memory.corrupted or self.current in self.restored \
                or self.is_clean_scrap(self.current, scrap):
            return self.view("There is nothing to clean there.", ok=False)
        self.cleaned.add("%s:%d" % (self.current, scrap))
        self.tally["cleans"] += 1
        return self.view("Cleaned. Its chips can be read now.")

    def clean_all(self):
        if self.difficulty != "easy":
            return self.view("Cleaning everything at once is for Easy.", ok=False)
        dirty = [k for k in sorted(self.memory.corrupted) if not self.is_clean_scrap(self.current, k)]
        if not dirty or self.current in self.restored:
            return self.view("There is nothing to clean here.", ok=False)
        for k in dirty:
            self.cleaned.add("%s:%d" % (self.current, k))
        self.tally["cleans"] += len(dirty)
        return self.view("Cleaned %d scraps." % len(dirty))

    def check(self):
        memory = self.memory
        if self._editable():
            return self.view("This memory is restored already.")
        slots = self.slots_of(self.current)
        if all(k is None for k in slots):
            return self.view("Put a scrap on the strip first.", ok=False)
        right = sum(1 for a, b in zip(slots, memory.solution) if a == b)
        self.tally["checks"] += 1
        self.checked.add(self.current)
        return self.view("%d of %d scraps %s in the right place." % (right, memory.n, "is" if right == 1 else "are"))

    def hint(self):
        if self._editable():
            return self.view("This memory is restored. There is nothing to suggest.", ok=False)
        rung = self.rungs.get(self.current, 0)
        if rung >= 3:
            return self.view("That is every suggestion there is for this memory.", ok=False)
        self.rungs[self.current] = rung + 1
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[rung + 1])

    def place_answer(self):
        if self._editable():
            return self.view("This memory is restored already.", ok=False)
        if self.rungs.get(self.current, 0) < 3:
            return self.view("Open the answer first.", ok=False)
        before = self.slots_of(self.current)
        self.tally["placed"] += sum(1 for a, b in zip(before, self.memory.solution) if a != b)
        self.slots[self.current] = list(self.memory.solution)
        return self.view(self._restore())

    def mark_read(self, memory_id):
        if memory_id not in self.restored:
            return self.view("Restore that memory first.", ok=False)
        if memory_id in self.read:
            return self.view("Read before.")
        self.read.add(memory_id)
        return self.view("Read to the end.")

    def timeline(self):
        if len(self.restored) == memories.TOTAL:
            self.story = True
        return self.view()

    # ---- save ----------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != memories.ORDER[0]:
            data["current"] = self.current
        slots = {}
        for memory_id, row in self.slots.items():
            # a finished strip of a restored memory needs no saving: it is the answer
            if not (memory_id in self.restored and row == memory_of(memory_id).solution):
                slots[memory_id] = list(row)
        if slots:
            data["slots"] = slots
        for key in ("restored", "clean", "nohint", "cleaned", "read", "checked"):
            values = getattr(self, key)
            if values:
                data[key] = sorted(values)
        if self.rungs:
            data["rungs"] = dict(self.rungs)
        if self.story:
            data["story"] = True
        if any(self.tally.values()):
            data["tally"] = dict(self.tally)
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back (load() has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own."""
        data = data if isinstance(data, dict) else {}
        level = self.difficulty
        self.__init__()
        self.difficulty = level

        def names(key):
            value = data.get(key)
            return {v for v in value if isinstance(v, str)} if isinstance(value, list) else set()

        def table(key):
            value = data.get(key)
            return value if isinstance(value, dict) else {}

        self.restored = names("restored") & set(memories.BY_ID)
        for key in ("clean", "nohint", "read"):
            setattr(self, key, names(key) & self.restored)
        self.checked = names("checked") & set(memories.BY_ID)
        for entry in names("cleaned"):
            memory_id, _, number = entry.partition(":")
            if memory_id in memories.BY_ID and number.isdigit() and entry == "%s:%d" % (memory_id, int(number)) \
                    and int(number) in memory_of(memory_id).corrupted:
                self.cleaned.add(entry)
        for memory_id, row in table("slots").items():
            if memory_id not in memories.BY_ID or not isinstance(row, (list, tuple)):
                continue
            n = memory_of(memory_id).n
            used = [k for k in row if k is not None]
            if len(row) != n or any(_int(k, 0, n - 1) is None for k in used) or len(set(used)) != len(used):
                continue
            # a full, correct strip belongs to a restored memory only
            if list(row) == memory_of(memory_id).solution and memory_id not in self.restored:
                continue
            if used or memory_id in self.restored:
                self.slots[memory_id] = list(row)
        for memory_id, n in table("rungs").items():
            if memory_id in memories.BY_ID and _int(n, 1, 3):
                self.rungs[memory_id] = n
        for key in self.tally:
            self.tally[key] = _int(table("tally").get(key), 0, default=0)
        self.story = data.get("story") is True and len(self.restored) == memories.TOTAL
        current = data.get("current")
        if isinstance(current, str) and current in self.open_ids():
            self.current = current


game = Game()


def _dispatch(g, action, request):
    if action == "open":
        return g.view()
    if action == "reset":
        level = g.difficulty
        g.__init__()
        g.difficulty = level
        return g.view("Starting over.")
    if action == "memory":
        memory_id = request.get("id")
        if not isinstance(memory_id, str) or memory_id not in memories.BY_ID:
            return g.view("There is no such memory.", ok=False)
        if memory_id not in g.open_ids():
            return g.view(view.banks_view(g)[memories.BANK_OF[memory_id]]["need"], ok=False)
        return g.enter(memory_id)
    if action == "step":
        by = _int(request.get("by"), -1, 1)
        ids = g.open_ids()
        if not by or g.current not in ids:
            return g.view("There is no such memory.", ok=False)
        return g.enter(ids[(ids.index(g.current) + by) % len(ids)])
    if action == "next":
        at = memories.ORDER.index(g.current) + 1
        ids = set(g.open_ids())
        waiting = [i for i in memories.ORDER[at:] + memories.ORDER[:at] if i in ids and i not in g.restored]
        if not waiting:
            return g.view("Every memory is restored. The station is quiet and whole.", ok=False)
        return g.enter(waiting[0])
    if action == "add":
        return g.add(_int(request.get("scrap"), default=-1))
    if action == "place":
        return g.place(_int(request.get("scrap"), default=-1), _int(request.get("slot"), default=-1))
    if action == "move":
        return g.move(_int(request.get("slot"), default=-1), _int(request.get("by"), -1, 1))
    if action == "lift":
        return g.lift(_int(request.get("slot"), default=-1))
    if action == "scatter":
        return g.scatter()
    if action == "clean":
        return g.clean_scrap(_int(request.get("scrap"), default=-1))
    if action == "clean_all":
        return g.clean_all()
    if action == "check":
        return g.check()
    if action == "hint":
        return g.hint()
    if action == "place_answer":
        return g.place_answer()
    if action == "read":
        memory_id = request.get("id")
        return g.mark_read(memory_id if isinstance(memory_id, str) else "")
    if action == "timeline":
        return g.timeline()
    if action == "difficulty":
        if request.get("level") not in LEVELS:
            return g.view("Difficulty is easy, normal or hard.", ok=False)
        g.difficulty = request["level"]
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
        refresh = getattr(js.window, "memoryArchivistRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
