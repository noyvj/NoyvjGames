"""Overclock -- one sector run: the fights in order, the refit before each, the restore point, the score and the medals.

A run has no death: a lost fight goes back to its own refit, with the hull you had when you got there. Turns, heat and meltdowns are
only kept for fights you won, so retrying costs nothing."""

from content import CONTENT
from engine import DIFFICULTIES, ID, Fight

SALVAGE = 6                  # hull mended between fights
MAX_COPIES = 2
COOL_LIMIT = 6
FACTORS = {"easy": (4, 5), "normal": (1, 1), "hard": (5, 4)}
MEDALS = ("clear", "quick", "cool")
MEDAL_NAMES = {"clear": "Clear", "quick": "Quick", "cool": "Cool"}
PHASES = ("refit", "fight", "cleared", "lost")


def ring_problem(ring, ship_id, owned):
    """Why a ring may not be flown ("" when it may). `owned` is the set of module ids the player has."""
    ship = CONTENT.ships[ship_id]
    if len(ring) != ship["slots"]:
        return "The %s needs %d modules." % (ship["name"], ship["slots"])
    for mid in ring:
        if mid not in CONTENT.modules or mid not in owned:
            return "You do not have that module yet."
        if ring.count(mid) > MAX_COPIES:
            return "Only two of any one module."
    return ""


class Run:
    def __init__(self, sector_id, ship_id, ring, difficulty="normal"):
        self.sector = sector_id
        self.ship = ship_id
        self.ring = list(ring)
        self.difficulty = difficulty if difficulty in DIFFICULTIES else "normal"
        self.index = 0
        self.phase = "refit"
        self.hull = Fight(self.ring, self.fights[0]["enemy"], self.difficulty).hull_max
        self.turns = 0
        self.peak_heat = 0
        self.meltdowns = 0
        self.overclocks = 0
        self.fight = None
        self.turn_start = None     # [ring slots] as the turn began, for Reset swaps
        self.swapped = []          # the slots swapped this turn, in order, so the last one can be taken back
        self.log = []              # what happened on the last turn

    @property
    def spec(self):
        return CONTENT.sectors[self.sector]

    @property
    def fights(self):
        return self.spec["fights"]

    @property
    def current(self):
        return self.fights[self.index]

    # ---- refit ------------------------------------------------------------------------------------------------------
    def refit_swap(self, a, b):
        n = len(self.ring)
        if self.phase != "refit" or not (0 <= a < n and 0 <= b < n):
            return False
        self.ring[a], self.ring[b] = self.ring[b], self.ring[a]
        return True

    def refit_set(self, slot, module_id, owned):
        if self.phase != "refit" or not 0 <= slot < len(self.ring):
            return "Nothing to change there."
        trial = list(self.ring)
        trial[slot] = module_id
        problem = ring_problem(trial, self.ship, owned)
        if not problem:
            self.ring = trial
        return problem

    def engage(self):
        if self.phase != "refit":
            return False
        ship = CONTENT.ships[self.ship]
        self.fight = Fight(self.ring, self.current["enemy"], self.difficulty, ship["swaps"], self.hull, self.current["hp"])
        self.phase = "fight"
        self.log = []
        self._mark_turn()
        return True

    # ---- the fight --------------------------------------------------------------------------------------------------
    def _mark_turn(self):
        self.turn_start = [slot[:] for slot in self.fight.ring]
        self.swapped = []

    def swap(self, i):
        if self.phase != "fight" or not self.fight.swap(i):
            return False
        self.swapped.append(i)
        return True

    def undo_swap(self):
        """Take back the last swap of this turn (a swap is its own opposite)."""
        if self.phase != "fight" or not self.swapped:
            return False
        i = self.swapped.pop()
        ring = self.fight.ring
        j = (i + 1) % len(ring)
        ring[i], ring[j] = ring[j], ring[i]
        self.fight.swaps_used -= 1
        return True

    def reset_turn(self):
        if self.phase != "fight" or not self.swapped:
            return False
        self.fight.ring = [slot[:] for slot in self.turn_start]
        self.fight.swaps_used = 0
        self.swapped = []
        return True

    def _restore_swaps(self, saved):
        """After a load: the swaps already made this turn and the ring as the turn began. Saves from before this was kept
        have no list, so their swaps stay made and cannot be taken back."""
        n = len(self.fight.ring)
        if not isinstance(saved, list) or len(saved) != self.fight.swaps_used:
            return
        if not all(isinstance(i, int) and not isinstance(i, bool) and 0 <= i < n for i in saved):
            return
        for i in reversed(saved):
            j = (i + 1) % n
            self.turn_start[i], self.turn_start[j] = self.turn_start[j], self.turn_start[i]
        self.swapped = list(saved)

    def fire(self, overclock=False):
        if self.phase != "fight":
            return False
        self.log = []
        self.fight.fire(overclock, self.log)
        if self.fight.outcome == "won":
            self._won()
        elif self.fight.outcome == "lost":
            self.phase = "lost"
        else:
            self._mark_turn()
        return True

    def _won(self):
        fight = self.fight
        self.turns += fight.turn
        self.peak_heat = max(self.peak_heat, fight.peak_heat)
        self.meltdowns += fight.meltdowns
        self.overclocks += fight.overclocks
        # The ring stays as the fight left it (a winning blow does not turn it).
        self.ring = [slot[ID] for slot in fight.ring]
        self.fight = None
        if self.index + 1 >= len(self.fights):
            self.hull = fight.hull
            self.phase = "cleared"
            return
        self.index += 1
        self.hull = min(fight.hull_max, fight.hull + SALVAGE)
        self.phase = "refit"

    def retry(self):
        """Back to this fight's refit, hull and all. Always free."""
        if self.phase not in ("fight", "lost"):
            return False
        self.phase = "refit"
        self.fight = None
        self.log = []
        return True

    # ---- the result -------------------------------------------------------------------------------------------------
    def medals(self):
        if self.phase != "cleared":
            return []
        out = ["clear"]
        if self.turns <= self.spec["par"]:
            out.append("quick")
        if self.peak_heat <= COOL_LIMIT and not self.meltdowns:
            out.append("cool")
        return out

    def score_lines(self):
        """[(label, points)] that add up to the score before the difficulty factor."""
        under = max(0, self.spec["par"] - self.turns)
        return [("Fights won", 100 * len(self.fights)), ("Hull left: %d" % self.hull, 5 * self.hull),
                ("Turns under par: %d" % under, 10 * under), ("No meltdown", 0 if self.meltdowns else 50)]

    def score(self):
        if self.phase != "cleared":
            return 0
        top, bottom = FACTORS[self.difficulty]
        return sum(points for _label, points in self.score_lines()) * top // bottom

    # ---- serialising ------------------------------------------------------------------------------------------------
    def to_data(self):
        return {"sector": self.sector, "ship": self.ship, "ring": list(self.ring), "difficulty": self.difficulty,
                "index": self.index, "phase": self.phase, "hull": self.hull, "turns": self.turns, "peak_heat": self.peak_heat,
                "meltdowns": self.meltdowns, "overclocks": self.overclocks, "swapped": list(self.swapped),
                "fight": self.fight.to_data() if self.fight and self.phase == "fight" else None}

    @classmethod
    def from_data(cls, data, owned):
        """A saved run, checked; None when it no longer fits the content or what the player owns."""
        try:
            sector, ship, ring = data["sector"], data["ship"], [str(m) for m in data["ring"]]
            if sector not in CONTENT.sectors or ship not in CONTENT.ships or ring_problem(ring, ship, owned):
                return None
            run = cls(sector, ship, ring, data.get("difficulty"))
            for name in ("index", "hull", "turns", "peak_heat", "meltdowns", "overclocks"):
                value = data[name]
                if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                    return None
                setattr(run, name, value)
            if run.index >= len(run.fights) or data["phase"] not in PHASES:
                return None
            run.phase = data["phase"]
            run.hull = max(0, min(run.hull, Fight(ring, run.current["enemy"], run.difficulty).hull_max))
            if run.phase == "fight":
                run.fight = Fight.from_data(data["fight"])
                if run.fight is None or run.fight.outcome:
                    run.phase, run.fight = "refit", None
                else:
                    run._mark_turn()
                    run._restore_swaps(data.get("swapped"))
            return run
        except (KeyError, TypeError, ValueError):
            return None
