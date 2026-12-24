"""Overclock -- everything that lasts between runs. Nothing here can be lost or go backwards (except by "Start over").

Medals and best scores per sector, the loadout ring of each ship, and the running totals. `to_data` / `from_data` are what the save
holds; every field is checked on the way in."""

import skill_tree
from content import CONTENT
from engine import DIFFICULTIES
from run import MEDALS, ring_problem

MAX_COUNT = 10 ** 9
STATS = ("runs", "clears", "fights", "turns", "overclocks", "meltdowns", "retries", "hints", "best_hit")
FEATS = ("survived_meltdown", "full_rotation", "no_overclock")
PRESET_COUNT = 3


def _count(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= MAX_COUNT else 0


class Progress:
    def __init__(self):
        self.medals = {}           # sector id -> [medal ids], in MEDALS order
        self.best = {}             # sector id -> {difficulty: score}
        self.ship = "wren"
        self.rings = {}            # ship id -> the last arrangement flown
        self.stats = {name: 0 for name in STATS}
        self.nodes = []            # skill tree nodes bought, in order
        self.presets = {}          # ship id -> [ring or None] * PRESET_COUNT
        self.fired = []            # module ids that have fired at least once
        self.beaten = []           # enemy ids beaten at least once
        self.feats = []            # one-off deeds (FEATS)
        self.ships_cleared = []    # ships a sector has been cleared with

    # ---- the skill tree: one core for every medal ------------------------------------------------------------------
    def cores_earned(self):
        return self.medal_count()

    def cores_left(self):
        return skill_tree.points_left(CONTENT.tree, self.nodes, self.cores_earned())

    def buy(self, node_id):
        got = skill_tree.buy(CONTENT.tree, self.nodes, node_id, self.cores_earned())
        self.nodes = got["owned"]
        return got

    def unlocked(self, kind):
        return {e.partition(":")[2] for e in skill_tree.effects(CONTENT.tree, self.nodes) if e.startswith(kind + ":")}

    def owned_modules(self):
        return {m["id"] for m in CONTENT.module_rows if m["starter"]} | self.unlocked("module")

    def owned_ships(self):
        return {s["id"] for s in CONTENT.ship_rows if s["starter"]} | self.unlocked("ship")

    # ---- ring presets and the collection ---------------------------------------------------------------------------
    def has_presets(self):
        return "presets" in self.unlocked("tool")

    def presets_for(self, ship_id):
        return list(self.presets.get(ship_id) or [None] * PRESET_COUNT)

    def save_preset(self, ship_id, number, ring):
        if not self.has_presets() or not 0 <= number < PRESET_COUNT or ring_problem(ring, ship_id, self.owned_modules()):
            return False
        rows = self.presets_for(ship_id)
        rows[number] = list(ring)
        self.presets[ship_id] = rows
        return True

    def preset(self, ship_id, number):
        if not self.has_presets() or not 0 <= number < PRESET_COUNT:
            return None
        ring = self.presets_for(ship_id)[number]
        return list(ring) if ring and not ring_problem(ring, ship_id, self.owned_modules()) else None

    def note(self, listing, item):
        if item not in listing:
            listing.append(item)

    def ring_for(self, ship_id):
        ring = self.rings.get(ship_id)
        if ring and not ring_problem(ring, ship_id, self.owned_modules()):
            return list(ring)
        return list(CONTENT.ships[ship_id]["default"])

    def remember_ring(self, ship_id, ring):
        if not ring_problem(ring, ship_id, self.owned_modules()):
            self.rings[ship_id] = list(ring)

    def medal_count(self):
        return sum(len(v) for v in self.medals.values())

    def total_score(self):
        """The sum of the best score of each sector, on any difficulty: the number a leaderboard would hold."""
        return sum(max(scores.values()) for scores in self.best.values() if scores)

    def best_of(self, sector_id):
        scores = self.best.get(sector_id)
        if not scores:
            return None
        level = max(scores, key=lambda k: (scores[k], k))
        return {"score": scores[level], "difficulty": level}

    def record_clear(self, run):
        """Bank a cleared run. Returns (the medals that are new, whether the score is a new best)."""
        have = self.medals.get(run.sector, [])
        earned = run.medals()
        new = [m for m in earned if m not in have]
        self.medals[run.sector] = [m for m in MEDALS if m in have or m in earned]
        score = run.score()
        scores = self.best.setdefault(run.sector, {})
        better = score > scores.get(run.difficulty, 0)
        if better:
            scores[run.difficulty] = score
        self.stats["clears"] += 1
        self.note(self.ships_cleared, run.ship)
        if not run.overclocks:
            self.note(self.feats, "no_overclock")
        return new, better

    def to_data(self):
        return {"medals": {k: list(v) for k, v in self.medals.items()}, "best": {k: dict(v) for k, v in self.best.items()},
                "ship": self.ship, "rings": {k: list(v) for k, v in self.rings.items()}, "stats": dict(self.stats),
                "nodes": list(self.nodes), "presets": {k: [list(r) if r else None for r in v] for k, v in self.presets.items()},
                "fired": list(self.fired), "beaten": list(self.beaten), "feats": list(self.feats),
                "ships_cleared": list(self.ships_cleared)}

    @classmethod
    def from_data(cls, data):
        self = cls()
        data = data if isinstance(data, dict) else {}
        medals = data.get("medals") if isinstance(data.get("medals"), dict) else {}
        for sector, ids in medals.items():
            if sector in CONTENT.sectors and isinstance(ids, list):
                kept = [m for m in MEDALS if m in ids]
                if kept:
                    self.medals[sector] = kept
        best = data.get("best") if isinstance(data.get("best"), dict) else {}
        for sector, scores in best.items():
            if sector in CONTENT.sectors and isinstance(scores, dict):
                kept = {d: _count(scores[d]) for d in DIFFICULTIES if _count(scores.get(d))}
                if kept:
                    self.best[sector] = kept
        stats = data.get("stats") if isinstance(data.get("stats"), dict) else {}
        for name in STATS:
            self.stats[name] = _count(stats.get(name))
        # Medals are read first: they are the cores, and the nodes decide which modules a ring may hold.
        self.nodes = skill_tree.sanitize_owned(CONTENT.tree, data.get("nodes"), self.cores_earned(), overspend="trim")
        for name, known in (("fired", CONTENT.modules), ("beaten", CONTENT.enemies), ("feats", FEATS), ("ships_cleared", CONTENT.ships)):
            listed = data.get(name) if isinstance(data.get(name), list) else []
            for item in listed:
                if isinstance(item, str) and item in known:
                    self.note(getattr(self, name), item)
        presets = data.get("presets") if isinstance(data.get("presets"), dict) else {}
        for ship, rows in presets.items():
            if ship in CONTENT.ships and isinstance(rows, list):
                for number, ring in enumerate(rows[:PRESET_COUNT]):
                    if isinstance(ring, list) and all(isinstance(m, str) for m in ring):
                        self.save_preset(ship, number, ring)
        rings = data.get("rings") if isinstance(data.get("rings"), dict) else {}
        for ship, ring in rings.items():
            if ship in CONTENT.ships and isinstance(ring, list) and all(isinstance(m, str) for m in ring):
                self.remember_ring(ship, ring)
        if data.get("ship") in self.owned_ships():
            self.ship = data["ship"]
        return self
