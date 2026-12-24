"""Last Line -- one wave, resolved in a single call with a fixed-step simulation (10 ticks a second) on whole numbers only, so it is exactly
repeatable. Nothing here reads a clock or a random source. The result carries an event log (a frame every two ticks) that the page only replays.

Positions are in hundredths of a cell. An enemy's progress is measured along its gate's route; a tower fires the moment it is ready at the enemy
in range that is closest to the tower at the centre (a slowing tower first picks one that is not already slowed)."""

from grid import xy

TICK_FRAMES = 2
MAX_TICKS = 6000
HIGH_BONUS = 75            # extra reach (hundredths of a cell) on a high plinth


class Enemy:
    __slots__ = ("id", "kind", "gate", "path", "p", "hp", "max_hp", "speed", "armour", "gold", "leak", "slow", "until", "x", "y", "end")

    def __init__(self, eid, info, gate, path, hp_pct):
        self.id = eid
        self.kind = info["id"]
        self.gate = gate
        self.path = path
        self.end = (len(path) - 1) * 100
        self.p = 0
        self.hp = self.max_hp = max(1, info["hp"] * hp_pct // 100)
        self.speed, self.armour, self.gold, self.leak = info["speed"], info["armour"], info["gold"], info["leak"]
        self.slow = 0
        self.until = 0
        self.x, self.y = path[0]

    def place(self):
        i, f = self.p // 100, self.p % 100
        if i >= len(self.path) - 1:
            self.x, self.y = self.path[-1]
            return
        (ax, ay), (bx, by) = self.path[i], self.path[i + 1]
        self.x = ax + (bx - ax) * f // 100
        self.y = ay + (by - ay) * f // 100


class Gun:
    __slots__ = ("pad", "x", "y", "stats", "reach2", "wait")

    def __init__(self, pad, at, stats, high):
        self.pad = pad
        self.x, self.y = at
        self.stats = stats
        reach = stats["range"] + (HIGH_BONUS if high else 0)
        self.reach2 = reach * reach
        self.wait = 0


def path_points(size, route):
    return [(xy(size, c)[0] * 100, xy(size, c)[1] * 100) for c in route]


def make_guns(size, towers, towers_data, high=()):
    """`towers` is a list of (pad cell, tower id, level from 1)."""
    out = []
    for pad, kind, level in sorted(towers):
        x, y = xy(size, pad)
        out.append(Gun(pad, (x * 100, y * 100), towers_data[kind]["levels"][level - 1], pad in high))
    return out


def _target(gun, alive):
    best, best_key = None, None
    slows = gun.stats.get("slow", 0)
    for e in alive:
        dx, dy = e.x - gun.x, e.y - gun.y
        if dx * dx + dy * dy > gun.reach2:
            continue
        key = (1 if slows and e.until > 0 else 0, e.end - e.p, e.id)
        if best_key is None or key < best_key:
            best, best_key = e, key
    return best


def resolve_wave(size, routes, guns, spawns, enemies_data, lives, hp_pct=100, record=True):
    """`routes` one cell list per gate, `spawns` a list of (tick, enemy id, gate) sorted by tick. Returns the log: frames and totals."""
    paths = [path_points(size, r) for r in routes]
    alive, frames, kinds = [], [], []
    shots, died, leaked = [], [], []
    totals = {"kills": 0, "leaked": 0, "lost": 0, "gold": 0, "slowed": 0, "hits": 0, "by_kind": {}, "depth": 0}
    start_lives = lives
    spawned, tick = 0, 0
    while tick < MAX_TICKS and lives > 0 and (alive or spawned < len(spawns)):
        while spawned < len(spawns) and spawns[spawned][0] <= tick:
            _, kind, gate = spawns[spawned]
            alive.append(Enemy(spawned, enemies_data[kind], gate, paths[gate], hp_pct))
            kinds.append(kind)
            spawned += 1
        moving = []
        for e in alive:
            step = e.speed
            if e.until > 0:
                e.until -= 1
                step = max(1, step * (100 - e.slow) // 100)
            e.p += step
            if e.p >= e.end:
                lives = max(0, lives - e.leak)
                totals["leaked"] += 1
                totals["depth"] += 100 + e.hp * 100 // e.max_hp
                leaked.append(e.id)
                continue
            e.place()
            moving.append(e)
        alive = moving
        for gun in guns:
            if gun.wait > 0:
                gun.wait -= 1
                continue
            target = _target(gun, alive)
            if target is None:
                continue
            stats = gun.stats
            gun.wait = stats["cooldown"] - 1
            hit = [target]
            splash = stats.get("splash", 0)
            if splash:
                hit = [e for e in alive if (e.x - target.x) ** 2 + (e.y - target.y) ** 2 <= splash * splash]
            shots.append([gun.pad, target.x, target.y])
            totals["hits"] += len(hit)
            for e in hit:
                e.hp -= max(1, stats["damage"] - e.armour)
                if stats.get("slow"):
                    if e.until <= 0:
                        totals["slowed"] += 1
                    e.slow = max(e.slow if e.until > 0 else 0, stats["slow"])
                    e.until = stats.get("slow_ticks", 8)
            if any(e.hp <= 0 for e in hit):
                for e in hit:
                    if e.hp <= 0:
                        totals["kills"] += 1
                        totals["gold"] += e.gold
                        totals["depth"] += e.p * 100 // e.end
                        totals["by_kind"][e.kind] = totals["by_kind"].get(e.kind, 0) + 1
                        died.append([e.id, e.x, e.y])
                alive = [e for e in alive if e.hp > 0]
        tick += 1
        if record and tick % TICK_FRAMES == 0:
            frames.append(_frame(tick, alive, shots, died, leaked, lives, totals["gold"]))
            shots, died, leaked = [], [], []
    if record and (shots or died or leaked or not frames or frames[-1]["t"] != tick):
        frames.append(_frame(tick, alive, shots, died, leaked, lives, totals["gold"]))
    totals["lost"] = start_lives - lives
    return {"ticks": tick, "frames": frames, "kinds": kinds, "lives": lives, "totals": totals}


def _frame(tick, alive, shots, died, leaked, lives, gold):
    """e: [id, x, y, health percent, slowed]; s: [pad, x, y]; d: [id, x, y]; l: ids that reached the tower."""
    return {"t": tick, "e": [[e.id, e.x, e.y, max(1, e.hp * 100 // e.max_hp), 1 if e.until > 0 else 0] for e in alive],
            "s": shots, "d": died, "l": leaked, "lv": lives, "g": gold}
