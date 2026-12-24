"""Overclock -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. Nothing here
reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                          the current view
  start {sector}                begin a sector run (a run already open is replaced)
  ship {ship}                   choose the ship for the next run (not while a run is open)
  set {slot, module}            put a module in a ring slot (on the sector chart or in a refit)
  move {a, b}                   swap any two ring slots (on the chart or in a refit)
  engage                        start the fight
  swap {slot}                   in a fight: swap slot with the next one round the ring
  reset_turn                    put this turn's swaps back
  undo_swap                     take back only the last swap of this turn
  fire {overclock}              play the turn
  retry                         back to this fight's refit, hull as it was (free)
  leave                         give up the run (nothing is lost)
  chart                         leave the result screen
  hint                          ask for a suggestion: first what to watch, then a move (only ever on request)
  buy {node}                    spend cores on a skill tree node
  preset_save {n} / preset_load {n}   ring presets (a skill tree tool)
  difficulty {level}            easy | normal | hard: used by the next run, told to the engine by the page and never saved
  reset                         start over (everything)
"""

import json

import achievements
from content import CONTENT
from engine import DIFFICULTIES
from goals import goals
import hints
import look
from progress import Progress
from run import Run, ring_problem
import view as views

SAVE_VERSION = 1
difficulty = "normal"


def _int(value, low, high):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return None
    return value


class Game:
    def __init__(self):
        self.progress = Progress()
        self.run = None
        self.result = None           # the last cleared run, until the player leaves the result screen (not saved)
        self.message = ""
        self.hint = []               # the suggestion lines open for this turn (not saved)

    # ---- the chart and the refit --------------------------------------------------------------------------------------
    def start(self, sector):
        if sector not in CONTENT.sectors:
            return "No such sector."
        self._bank_ring()
        ship = self.progress.ship
        self.run = Run(sector, ship, self.progress.ring_for(ship), difficulty)
        self.result = None
        self.progress.stats["runs"] += 1
        spec = CONTENT.sectors[sector]
        return "%s. Fit your ring, then engage." % spec["name"]

    def choose_ship(self, ship):
        if self.run:
            return "Leave the run to change ship."
        if ship not in self.progress.owned_ships():
            return "You do not have that ship yet."
        self.progress.ship = ship
        return "%s ready." % CONTENT.ships[ship]["name"]

    def _bank_ring(self):
        if self.run:
            self.progress.remember_ring(self.run.ship, self.run.ring)

    def set_module(self, slot, module):
        if module not in CONTENT.modules or slot is None:
            return "Nothing to change there."
        if self.run:
            return self.run.refit_set(slot, module, self.progress.owned_modules()) or self._placed(slot, module)
        ring = self.progress.ring_for(self.progress.ship)
        if slot >= len(ring):
            return "Nothing to change there."
        ring[slot] = module
        problem = ring_problem(ring, self.progress.ship, self.progress.owned_modules())
        if problem:
            return problem
        self.progress.remember_ring(self.progress.ship, ring)
        return self._placed(slot, module)

    def _placed(self, slot, module):
        return "%s in slot %d." % (CONTENT.modules[module]["name"], slot + 1)

    def move(self, a, b):
        if a is None or b is None:
            return "Nothing to move."
        if self.run:
            return "Moved." if self.run.refit_swap(a, b) else "Nothing to move."
        ring = self.progress.ring_for(self.progress.ship)
        if a >= len(ring) or b >= len(ring):
            return "Nothing to move."
        ring[a], ring[b] = ring[b], ring[a]
        self.progress.remember_ring(self.progress.ship, ring)
        return "Moved."

    # ---- the fight --------------------------------------------------------------------------------------------------
    def engage(self):
        if not self.run or not self.run.engage():
            return "Nothing to engage."
        return "Engaged: %s." % CONTENT.enemies[self.run.current["enemy"]]["name"]

    def swap(self, slot):
        if not self.run or slot is None or not self.run.swap(slot):
            return "No swaps left this turn."
        return "Swapped. %d left." % (self.run.fight.swaps_max - self.run.fight.swaps_used)

    def reset_turn(self):
        return "Swaps put back." if self.run and self.run.reset_turn() else "Nothing to put back."

    def undo_swap(self):
        return "Last swap taken back." if self.run and self.run.undo_swap() else "No swap to take back."

    def fire(self, overclock):
        run = self.run
        if not run or run.phase != "fight":
            return "Nothing to fire."
        fight = run.fight
        if overclock and fight.ring[0][2]:
            return "An offline module cannot overclock."
        before = (fight.meltdowns, fight.overclocks)
        run.fire(bool(overclock))
        stats = self.progress.stats
        stats["turns"] += 1
        stats["meltdowns"] += fight.meltdowns - before[0]
        stats["overclocks"] += fight.overclocks - before[1]
        stats["best_hit"] = max(stats["best_hit"], fight.best_hit)
        self._note_fight(fight)
        lines = " ".join(views.turn_lines(run.log))
        if fight.outcome == "won":
            stats["fights"] += 1
            if run.phase == "cleared":
                new, better = self.progress.record_clear(run)
                self.result = views.result_view(run, new, better)
                self._bank_ring()
                return lines + " Sector clear. Score %d." % self.result["score"]
            return lines + " Next: %s. Refit if you like." % CONTENT.enemies[run.current["enemy"]]["name"]
        if fight.outcome == "lost":
            return lines + " Retry the fight: it costs nothing."
        return lines

    def _note_fight(self, fight):
        """The collection and the one-off deeds, after each turn."""
        progress = self.progress
        for slot in fight.ring:
            if slot[3]:
                progress.note(progress.fired, slot[0])
        if fight.outcome == "won":
            progress.note(progress.beaten, fight.enemy)
            if fight.meltdowns:
                progress.note(progress.feats, "survived_meltdown")
            if all(slot[3] for slot in fight.ring):
                progress.note(progress.feats, "full_rotation")

    # ---- the skill tree and presets ------------------------------------------------------------------------------------
    def buy(self, node):
        got = self.progress.buy(node) if isinstance(node, str) else {"ok": False, "reason": "unknown"}
        if got["ok"]:
            label = [n for n in CONTENT.tree["nodes"] if n["id"] == node][0]["label"]
            return "Unlocked %s." % label
        return {"points": "Not enough cores yet. Each new medal gives one.", "locked": "Unlock what it needs first.",
                "owned": "Already unlocked."}.get(got["reason"], "No such unlock.")

    def _open_ring(self):
        if self.run:
            return self.run.ship, self.run.ring
        return self.progress.ship, self.progress.ring_for(self.progress.ship)

    def preset_save(self, number):
        ship, ring = self._open_ring()
        if number is None or not self.progress.save_preset(ship, number, ring):
            return "Unlock Ring presets first."
        return "Saved preset %d." % (number + 1)

    def preset_load(self, number):
        ship, _ring = self._open_ring()
        ring = self.progress.preset(ship, number) if number is not None else None
        if ring is None:
            return "That preset is empty."
        if self.run:
            if self.run.phase != "refit":
                return "Presets load between fights."
            self.run.ring = ring
        else:
            self.progress.remember_ring(ship, ring)
        return "Loaded preset %d." % (number + 1)

    def ask_hint(self):
        run = self.run
        if not run or run.phase not in ("refit", "fight"):
            return "Start a sector to ask about it."
        if run.phase == "refit":
            self.hint = [hints.refit_tip()]
            return self.hint[0]
        if not self.hint:
            self.hint = [hints.nudge(run.fight)]
        elif len(self.hint) == 1:
            self.hint.append(hints.move(run.fight))
        else:
            return self.hint[-1]
        self.progress.stats["hints"] += 1
        return self.hint[-1]

    # ---- saving ----------------------------------------------------------------------------------------------------------
    def to_data(self):
        return {"version": SAVE_VERSION, "progress": self.progress.to_data(), "run": self.run.to_data() if self.run else None}

    def load(self, data):
        data = data if isinstance(data, dict) else {}
        self.__init__()
        self.progress = Progress.from_data(data.get("progress"))
        saved = data.get("run")
        if isinstance(saved, dict):
            run = Run.from_data(saved, self.progress.owned_modules())
            if run and run.ship in self.progress.owned_ships() and run.phase != "cleared":
                self.run = run

    def retry(self):
        if not self.run or not self.run.retry():
            return "Nothing to retry."
        self.progress.stats["retries"] += 1
        return "Back to the refit."

    def leave(self):
        if not self.run:
            return "No run to leave."
        self._bank_ring()
        self.run = None
        self.result = None
        return "Back to the chart. Nothing lost."

    # ---- the view ----------------------------------------------------------------------------------------------------
    def phase(self):
        return self.run.phase if self.run else "map"

    def view(self, message=""):
        out = {"phase": self.phase(), "message": message, "difficulty": difficulty,
               "map": views.map_view(self.progress), "hangar": views.hangar_view(self.progress, self.run),
               "tree": views.tree_view(self.progress), "goals": goals(self.progress), "run": None, "result": None,
               "stats": dict(self.progress.stats), "hint": list(self.hint), "achievements": achievements.view(self.progress),
               "collection": achievements.collection(self.progress)}
        if self.run:
            out["run"] = views.run_view(self.run, self.intents_shown())
            out["result"] = self.result
        return out

    def intents_shown(self):
        return 5 if self.run and self.run.difficulty == "easy" else 3


GAME = Game()


def _act(game, request):
    global difficulty
    action = request.get("action")
    if action == "open":
        return ""
    if action == "hint":
        return game.ask_hint()
    game.hint = []                  # any move closes the suggestion
    if action == "start":
        return game.start(request.get("sector"))
    if action == "ship":
        return game.choose_ship(request.get("ship"))
    if action == "set":
        return game.set_module(_int(request.get("slot"), 0, 11), request.get("module"))
    if action == "move":
        return game.move(_int(request.get("a"), 0, 11), _int(request.get("b"), 0, 11))
    if action == "engage":
        return game.engage()
    if action == "swap":
        return game.swap(_int(request.get("slot"), 0, 11))
    if action == "reset_turn":
        return game.reset_turn()
    if action == "undo_swap":
        return game.undo_swap()
    if action == "fire":
        return game.fire(request.get("overclock") is True)
    if action == "retry":
        return game.retry()
    if action in ("leave", "chart"):
        return game.leave()
    if action == "difficulty":
        level = request.get("level")
        if level in DIFFICULTIES:
            difficulty = level
            return "Difficulty: %s. It applies from the next sector you start." % level
        return "Unknown difficulty."
    if action == "buy":
        return game.buy(request.get("node"))
    if action == "preset_save":
        return game.preset_save(_int(request.get("n"), 0, 2))
    if action == "preset_load":
        return game.preset_load(_int(request.get("n"), 0, 2))
    if action == "reset":
        game.__init__()
        return "Started over."
    return "Unknown action."


def handle(request_json):
    try:
        request = json.loads(request_json)
        if not isinstance(request, dict):
            raise ValueError("not an object")
    except (TypeError, ValueError):
        return json.dumps({"error": "bad request"})
    message = _act(GAME, request)
    return json.dumps(GAME.view(message))


def peek(request_json):
    """A read-only question about the fight (look.py): the answer as JSON. Changes nothing."""
    return look.answer(GAME, request_json)


def get_state():
    state = GAME.to_data()
    state["achievements_earned"] = achievements.earned(GAME.progress)      # written for the hub; never read back
    return state


def load_state(data):
    GAME.load(data)
    _refresh_page()


def share_result():
    """One line for the save widget's "earlier state" list."""
    return {"score": GAME.progress.total_score(), "unit": "points"}


def _refresh_page():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). A no-op under plain CPython."""
    try:
        import js
        refresh = getattr(js.window, "overclockRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
