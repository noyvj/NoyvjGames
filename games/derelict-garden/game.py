"""Derelict Garden -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view, see view.py):
  open                      the current view
  difficulty {level}        easy | normal | hard, told to the engine by the page (a per-browser choice, never saved)
  section {id}              go to a section (all 12 are open from the start)
  place {item, cell}        set a fixture or pot from the tray on a square
  move {from, to}           move a placed fixture or pot to another square
  take {cell}               put a placed fixture or pot back in the tray
  clear                     empty the section's squares and start a fresh try (growth stays)
  hint                      open the next rung of the hint ladder (nudge, hint, answer); free
  apply                     put the answer's layout on the board (after the answer rung is open)
  decor {cell, item}        in a restored section, set an ornament on a free square ("" removes it); looks only
  book                      the view plus the Greenhouse Book's cards
  reset                     start over (everything)
"""

import json

import hints
import plants
import rules
import sections
import state as state_module
import view as view_module

LEVELS = ("easy", "normal", "hard")
NAMED_AT_ONCE = 3              # more news than this in one move is counted instead of listed
difficulty = "normal"


def _cell(value):
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value < 100:
        return None
    return value


class Game:
    def __init__(self):
        self.state = state_module.State()
        self.lean = 0.0               # Moss's lamp leans toward the last square that changed

    def view(self, message="", ok=True, said=""):
        return view_module.build(self.state, difficulty, message, ok, self.lean, said)

    def refuse(self, message):
        return self.view(message, ok=False)

    @property
    def board(self):
        return sections.BY_ID[self.state.current]

    def goto(self, sid):
        if sid not in sections.BY_ID:
            return self.refuse("There is no such section.")
        self.state.current = sid
        self.lean = 0.0
        return self.view("Section %d, %s." % (self.board["number"], self.board["name"]))

    # ---- placing -------------------------------------------------------------------------------------------------------
    def _lean_to(self, cell):
        size = self.board["size"]
        self.lean = ((cell % size) - (size - 1) / 2) / ((size - 1) / 2)

    def _after(self, message, before_cards, was_full, cell):
        """Grow what grew, keep the marks and put the news in words."""
        s = self.state
        sid = s.current
        grown = s.grow(sid)
        full = rules.is_full_bloom(s.judged())
        parts = [message]
        said = ""
        if grown:
            if len(grown) > NAMED_AT_ONCE:
                blooms = sum(1 for _i, stage in grown if stage >= rules.BLOOM)
                parts.append("%d plants grew, %d of them to full bloom." % (len(grown), blooms))
            else:
                for index, stage in grown:
                    name = view_module.plant_name(self.board["plants"][index])
                    parts.append("%s: %s." % (name, ["seed", "sprouted", "in leaf", "in full bloom"][stage]))
            index = grown[-1][0]
            where = rules.plant_cells(self.board, s.layout())[index]
            cell = cell if where is None else where
            said = "Moss tilts its lamp toward the %s." % view_module.plant_name(self.board["plants"][index]).lower()
        fresh = [p for p in s.found() if p not in before_cards]
        if len(fresh) > NAMED_AT_ONCE:
            parts.append("%d new cards in the Greenhouse Book." % len(fresh))
        elif fresh:
            parts.append("New in the Greenhouse Book: %s." % ", ".join(plants.BY_ID[p]["name"] for p in fresh))
        if full and not was_full:
            first = sid not in s.restored
            s.restored.add(sid)
            parts.append("Section restored! Every bed is in bloom at once." if first else "Every bed is in bloom together again.")
            if first:
                parts.append("The free Decorate mode is open here now.")
            if s.tries.get(sid, 0) <= sections.par(self.board, difficulty) and sid not in s.helped and sid not in s.tidy:
                s.tidy.add(sid)
                parts.append("A tidy restoration.")
            said = "Moss lifts its lamp high."
        if cell is not None:
            self._lean_to(cell)
        return self.view(" ".join(parts), said=said)

    def _something_grown(self):
        return any(self.state.best_of(self.state.current))

    def _count_placement(self):
        s = self.state
        s.placements += 1
        s.tries[s.current] = s.tries.get(s.current, 0) + 1

    def place(self, item, cell):
        s = self.state
        layout = s.layout()
        if not isinstance(item, str) or cell is None or item not in rules.stock(self.board):
            return self.refuse("That is not in this section's tray.")
        if rules.left_in_tray(self.board, layout)[item] <= 0:
            return self.refuse("None of those are left in the tray. Pick one up from the deck to move it.")
        if not rules.accepts(self.board, cell, item):
            return self.refuse("A pot goes in an empty pot bed." if item.startswith("pot:") else "Fixtures stand on open floor.")
        if cell in layout:
            return self.refuse("That square is taken.")
        before, was_full = set(s.found()), rules.is_full_bloom(s.judged())
        s.layouts.setdefault(s.current, {})[cell] = item
        self._count_placement()
        return self._after("%s placed." % hints.item_name(item)[4:].capitalize(), before, was_full, cell)

    def move(self, start, end):
        s = self.state
        layout = s.layout()
        if start not in layout:
            return self.refuse("There is nothing to move on that square.")
        item = layout[start]
        if start == end:
            return self.view("Set down where it was.")
        if end is None or end in layout or not rules.accepts(self.board, end, item):
            return self.refuse("It cannot go on that square.")
        before, was_full = set(s.found()), rules.is_full_bloom(s.judged())
        if self._something_grown():
            s.moved[s.current] = s.moved.get(s.current, 0) + 1
        del s.layouts[s.current][start]
        s.layouts[s.current][end] = item
        self._count_placement()
        return self._after("%s moved." % hints.item_name(item)[4:].capitalize(), before, was_full, end)

    def take(self, cell):
        s = self.state
        layout = s.layout()
        if cell not in layout:
            return self.refuse("There is nothing to pick up on that square.")
        item = layout[cell]
        before, was_full = set(s.found()), rules.is_full_bloom(s.judged())
        if self._something_grown():
            s.moved[s.current] = s.moved.get(s.current, 0) + 1
        del s.layouts[s.current][cell]
        return self._after("%s back in the tray." % hints.item_name(item)[4:].capitalize(), before, was_full, cell)

    def clear(self):
        s = self.state
        s.layouts.pop(s.current, None)
        s.tries.pop(s.current, None)
        s.rungs.pop(s.current, None)
        s.helped.discard(s.current)
        self.lean = 0.0
        return self.view("The squares are empty and this is a fresh try. Every plant keeps its growth.")

    # ---- hints ---------------------------------------------------------------------------------------------------------
    def hint(self):
        s = self.state
        rung = min(s.rungs.get(s.current, 0), hints.cap(difficulty))
        if rung >= hints.cap(difficulty):
            if difficulty == "hard":
                return self.refuse("Hard has no answer step. The Difficulty choice can switch to Normal or Easy if you want it.")
            return self.refuse("That is every hint there is for this section.")
        s.rungs[s.current] = rung + 1
        return self.view({0: "Nudge opened.", 1: "Hint opened.", 2: "Answer opened."}[rung])

    def apply(self):
        s = self.state
        if s.rungs.get(s.current, 0) < 3 or difficulty == "hard":
            return self.refuse("Open the answer first.")
        before, was_full = set(s.found()), rules.is_full_bloom(s.judged())
        answer = self.board["answer"]
        layout = s.layout()
        added = sum(1 for cell, item in answer.items() if layout.get(cell) != item)
        s.layouts[s.current] = dict(answer)
        s.placements += added
        s.tries[s.current] = s.tries.get(s.current, 0) + added
        s.helped.add(s.current)
        return self._after("The answer is on the board.", before, was_full, None)

    # ---- decorate ------------------------------------------------------------------------------------------------------
    def decor(self, cell, item):
        s = self.state
        if s.current not in s.restored:
            return self.refuse("Decorating opens once this section is restored.")
        here = s.decor.setdefault(s.current, {})
        if item == "":
            if here.pop(cell, None) is None:
                return self.refuse("There is no ornament on that square.")
            return self.view("Ornament removed.")
        names = dict(view_module.render.ORNAMENTS)
        if not isinstance(item, str) or item not in names or cell is None or not state_module.decorable(self.board, cell) or cell in s.layout():
            return self.refuse("Ornaments stand on a free floor or hull square.")
        here[cell] = item
        return self.view("%s set down." % names[item])


game = Game()


def _dispatch(g, action, request):
    global difficulty
    if action == "open":
        return g.view()
    if action == "difficulty":
        level = request.get("level")
        if level not in LEVELS:
            return g.refuse("That is not a difficulty.")
        difficulty = level
        return g.view()
    if action == "section":
        return g.goto(request.get("id"))
    if action == "place":
        return g.place(request.get("item"), _cell(request.get("cell")))
    if action == "move":
        return g.move(_cell(request.get("from")), _cell(request.get("to")))
    if action == "take":
        return g.take(_cell(request.get("cell")))
    if action == "clear":
        return g.clear()
    if action == "hint":
        return g.hint()
    if action == "apply":
        return g.apply()
    if action == "decor":
        return g.decor(_cell(request.get("cell")), request.get("item"))
    if action == "book":
        out = g.view()
        out["book"] = view_module.book(g.state)
        return out
    if action == "reset":
        g.__init__()
        return g.view("Starting over.")
    return {"error": "unknown action " + repr(action)}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    return json.dumps(_dispatch(game, action, request))


def get_state():
    return game.state.to_dict()


def load_state(data):
    game.state.load(data)
    game.lean = 0.0
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly and knows nothing about this game's view).
    Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "derelictGardenRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
