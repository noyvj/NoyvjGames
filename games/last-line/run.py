"""Last Line -- one run: its map, its purse, the towers on the pads and the wave that comes next. The rules of building, selling and sending.

Towers never block the way (they stand on pads); the way changes only because the hedge changes. Everything is deterministic: the same seed, the
same towers and the same wave number give the same wave, so a run needs no luck."""

import seed as noyvj_seed

import campaign
import content
import hedge
import pads
import sim
import waves
from progress import whole

SELL_PERCENT = 70
DEFAULT_SEED = "LASTLINE-START"
# Difficulty changes the starting lives and nothing else: the same gold, enemies and hedge, so a plan that holds on one level holds on all.
DIFFICULTIES = ("easy", "normal", "hard")


def clean_difficulty(value):
    return value if isinstance(value, str) and value in DIFFICULTIES else "normal"


def lives_for(base, difficulty):
    """Easy: half as many lives again. Hard: a quarter fewer."""
    if difficulty == "easy":
        return base + base // 2
    if difficulty == "hard":
        return base - base // 4
    return base

_MAZES = {}


def get_maze(seed_text, params):
    """Maps are cached: making one takes a few dozen milliseconds, and the same seed is asked for on every action."""
    key = (seed_text, tuple(sorted((params or {}).items())))
    if key not in _MAZES:
        if len(_MAZES) > 8:
            _MAZES.clear()
        _MAZES[key] = pads.base_maze(seed_text, params)
    return _MAZES[key]


class Run:
    def __init__(self, seed_text=DEFAULT_SEED, params=None, mode="endless", level=None, gold=waves.START_GOLD, lives=waves.START_LIVES, plan=None,
                 difficulty="normal"):
        self.seed = seed_text
        self.params = params or {}
        self.mode = mode
        self.level = level
        self.plan = plan                  # authored wave list for a campaign level, None for endless
        self.wave = 1                     # the wave that will be sent next
        self.gold = self.start_gold = gold
        self.base_lives = lives
        self.set_difficulty(difficulty)
        self.towers = {}                  # pad cell -> [tower id, level]
        self.fresh = {}                   # pad cell -> gold spent on it since the last wave (refunded in full if sold now)
        self.over = None                  # None, "lost" or "won"
        self.types_used = set()

    def set_difficulty(self, difficulty):
        """Only for a run that has not started (and the constructor): sets the lives it begins with."""
        self.difficulty = clean_difficulty(difficulty)
        self.lives = self.max_lives = lives_for(self.base_lives, self.difficulty)

    def untouched(self):
        return self.wave == 1 and not self.towers and not self.over and self.gold == self.start_gold and self.lives == self.max_lives

    def survived(self):
        """The last wave this run got through (0 before the first): what an endless run posts to the leaderboard."""
        return max(0, self.wave - 1 - (1 if self.over == "lost" else 0))

    @property
    def maze(self):
        return get_maze(self.seed, self.params)

    # ---- the next wave --------------------------------------------------------------------------------------------
    def wave_spec(self, wave=None):
        wave = self.wave if wave is None else wave
        if self.plan is None:
            return waves.endless_wave(self.seed, wave)
        return self.plan[min(wave, len(self.plan)) - 1]

    def forecast(self):
        return hedge.forecast(self.maze, self.wave)

    # ---- towers ---------------------------------------------------------------------------------------------------
    def invested(self, pad):
        kind, level = self.towers[pad]
        return sum(row["cost"] for row in content.TOWERS[kind]["levels"][:level])

    def refund(self, pad):
        fresh = min(self.fresh.get(pad, 0), self.invested(pad))
        return fresh + (self.invested(pad) - fresh) * SELL_PERCENT // 100

    def upgrade_cost(self, pad):
        kind, level = self.towers[pad]
        levels = content.TOWERS[kind]["levels"]
        return levels[level]["cost"] if level < len(levels) else None

    def build(self, pad, kind):
        if self.over:
            return False, "This run is over. Start a new one."
        if pad not in self.maze.pads or kind not in content.TOWERS:
            return False, "That is not a plinth with room for a tower."
        if pad in self.towers:
            return False, "There is already a tower on that plinth."
        cost = content.TOWERS[kind]["levels"][0]["cost"]
        if cost > self.gold:
            return False, "Not enough gold: %s costs %d." % (content.TOWERS[kind]["name"], cost)
        self.gold -= cost
        self.towers[pad] = [kind, 1]
        self.fresh[pad] = self.fresh.get(pad, 0) + cost
        self.types_used.add(kind)
        return True, "%s built." % content.TOWERS[kind]["name"]

    def upgrade(self, pad):
        if self.over:
            return False, "This run is over. Start a new one."
        if pad not in self.towers:
            return False, "There is no tower there to improve."
        cost = self.upgrade_cost(pad)
        if cost is None:
            return False, "That tower is as strong as it gets."
        if cost > self.gold:
            return False, "Not enough gold: the upgrade costs %d." % cost
        self.gold -= cost
        self.towers[pad][1] += 1
        self.fresh[pad] = self.fresh.get(pad, 0) + cost
        return True, "%s is now level %d." % (content.TOWERS[self.towers[pad][0]]["name"], self.towers[pad][1])

    def sell(self, pad):
        if self.over:
            return False, "This run is over. Start a new one."
        if pad not in self.towers:
            return False, "There is no tower there to sell."
        back = self.refund(pad)
        name = content.TOWERS[self.towers[pad][0]]["name"]
        del self.towers[pad]
        self.fresh.pop(pad, None)
        self.gold += back
        return True, "%s sold for %d gold." % (name, back)

    # ---- the wave -------------------------------------------------------------------------------------------------
    def resolve(self, wave=None, towers=None, record=True, lives=None):
        """Work a wave out without changing the run (the send action uses it, and so do the tools)."""
        wave = self.wave if wave is None else wave
        maze = self.maze
        spec = self.wave_spec(wave)
        routes = hedge.routes(maze, hedge.state(maze, wave))
        towers = self.towers if towers is None else towers
        guns = sim.make_guns(maze.size, [(p, t[0], t[1]) for p, t in towers.items()], content.TOWERS, maze.high)
        log = sim.resolve_wave(maze.size, routes, guns, waves.spawns(spec, len(maze.gates)), content.ENEMIES,
                               self.lives if lives is None else lives, spec["hp"], record)
        log["routes"] = routes
        log["bonus"] = spec["bonus"]
        return log

    def send(self):
        if self.over:
            return None
        log = self.resolve()
        totals = log["totals"]
        self.lives = log["lives"]
        self.gold += totals["gold"]
        bonus = log["bonus"] if self.lives > 0 else 0
        self.gold += bonus
        self.fresh = {}
        log["summary"] = {"wave": self.wave, "kills": totals["kills"], "leaked": totals["leaked"], "lost": totals["lost"], "gold": totals["gold"],
                          "bonus": bonus, "hits": totals["hits"], "slowed": totals["slowed"], "by_kind": totals["by_kind"], "lives": self.lives}
        self.wave += 1
        if self.lives <= 0:
            self.over = "lost"
        elif self.plan is not None and self.wave > len(self.plan):
            self.over = "won"
        return log

    # ---- save -----------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh practice run is written, so a fresh game saves as {}."""
        data = {}
        if self.difficulty != "normal":
            data["difficulty"] = self.difficulty
        if self.mode != "endless":
            data["mode"], data["level"] = self.mode, self.level
        if self.seed != DEFAULT_SEED and self.mode == "endless":
            data["seed"] = self.seed
        if self.wave != 1:
            data["wave"] = self.wave
        if self.towers:
            data["towers"] = {str(p): list(t) for p, t in sorted(self.towers.items())}
        if self.fresh:
            data["fresh"] = {str(p): g for p, g in sorted(self.fresh.items())}
        if data or self.gold != self.start_gold or self.lives != self.max_lives:
            data["gold"], data["lives"] = self.gold, self.lives
        if self.over:
            data["over"] = self.over
        if self.types_used:
            data["types"] = sorted(self.types_used)
        return data

    def restore(self, data):
        """Take a saved run, checking every field on its own; a bad field falls back to the fresh value."""
        self.wave = whole(data.get("wave"), 1, 100000, 1)
        self.gold = whole(data.get("gold"), 0, default=self.start_gold)
        self.lives = whole(data.get("lives"), 0, self.max_lives, self.max_lives)
        maze = self.maze
        towers = data.get("towers") if isinstance(data.get("towers"), dict) else {}
        fresh = data.get("fresh") if isinstance(data.get("fresh"), dict) else {}
        for key, row in towers.items():
            pad = int(key) if isinstance(key, str) and key.isdigit() else -1
            if pad in maze.pads and isinstance(row, list) and len(row) == 2 and row[0] in content.TOWERS:
                level = whole(row[1], 1, len(content.TOWERS[row[0]]["levels"]))
                if level:
                    self.towers[pad] = [row[0], level]
                    spent = whole(fresh.get(key), 1)
                    if spent:
                        self.fresh[pad] = spent
        types = data.get("types") if isinstance(data.get("types"), list) else []
        self.types_used = {t for t in types if isinstance(t, str) and t in content.TOWERS}
        over = data.get("over") if data.get("over") in ("lost", "won") else None
        self.over = "lost" if self.lives <= 0 else (over if over == "won" else None)


def code_from_save(value):
    checked = noyvj_seed.validate(value, "last-line") if isinstance(value, str) else {"ok": False}
    return checked["seed"] if checked["ok"] else DEFAULT_SEED


def level_run(level_id, difficulty="normal"):
    row = campaign.BY_ID[level_id]
    return Run(row["seed"], dict(row["params"]), "level", level_id, row["gold"], row["lives"], campaign.wave_list(row), difficulty)
