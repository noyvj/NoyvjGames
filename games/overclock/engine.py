"""Overclock -- the Reactor Ring rules. Pure Python, no DOM, no clock, no random source.

A ring is a list of slots; slot 0 is the top and is the one that fires. A slot is a list [module id, charge, offline, has fired]. One
turn: swap neighbours (up to the ship's limit), then `fire(overclock)`: the top module acts, the enemy does the next thing in its
loop, shields halve, heat falls, the ring turns one step. Everything the next turn will do is knowable from the state.

The engine reports what happened as a list of (kind, number, detail) tuples when a list is passed in as `log`; the solver passes None."""

from content import CONTENT

MELT_LIMIT = 10
MELT_DAMAGE = 6
MELT_HEAT = 5
MAX_HEAT_SHOWN = 10
DIFFICULTIES = ("easy", "normal", "hard")
# Difficulty changes only your hull and the enemy's hit strength, never enemy health, heat or the order of anything, so a plan that
# works on Hard works, turn for turn, on Normal and Easy.
HULL = {"easy": 40, "normal": 32, "hard": 30}
HIT_SHIFT = {"easy": -2, "normal": 0, "hard": 1}

ID, CHARGE, OFF, FIRED = 0, 1, 2, 3


def new_slot(module_id):
    return [module_id, 0, False, False]


class Fight:
    __slots__ = ("ring", "swaps_max", "enemy", "enemy_hp_max", "enemy_hp", "enemy_shield", "script_i", "hull", "hull_max", "shield",
                 "heat", "peak_heat", "mark", "decoy", "turn", "swaps_used", "meltdowns", "overclocks", "last", "best_hit",
                 "difficulty", "outcome")

    def __init__(self, ring_ids, enemy_id, difficulty="normal", swaps=2, hull=None, enemy_hp=None):
        spec = CONTENT.enemies[enemy_id]
        self.ring = [new_slot(i) for i in ring_ids]
        self.swaps_max = swaps
        self.enemy = enemy_id
        self.enemy_hp_max = enemy_hp or spec["hp"]
        self.enemy_hp = self.enemy_hp_max
        self.enemy_shield = 0
        self.script_i = 0
        self.hull_max = HULL[difficulty]
        self.hull = self.hull_max if hull is None else max(1, min(self.hull_max, hull))
        self.shield = 0
        self.heat = 0
        self.peak_heat = 0
        self.mark = 0
        self.decoy = 0
        self.turn = 0
        self.swaps_used = 0
        self.meltdowns = 0
        self.overclocks = 0
        self.last = []               # what the module that fired last turn did: [(effect, amount)]
        self.best_hit = 0            # the most damage done by one firing
        self.difficulty = difficulty
        self.outcome = ""            # "", "won" or "lost"

    def clone(self):
        other = Fight.__new__(Fight)
        for name in Fight.__slots__:
            setattr(other, name, getattr(self, name))
        other.ring = [slot[:] for slot in self.ring]
        other.last = list(self.last)
        return other

    # ---- serialising ------------------------------------------------------------------------------------------------
    def to_data(self):
        data = {name: getattr(self, name) for name in Fight.__slots__}
        data["ring"] = [slot[:] for slot in self.ring]
        data["last"] = [list(pair) for pair in self.last]
        return data

    @classmethod
    def from_data(cls, data):
        """A saved fight, checked field by field. Returns None when it cannot be trusted."""
        try:
            enemy = data["enemy"]
            ring = data["ring"]
            if enemy not in CONTENT.enemies or not 3 <= len(ring) <= 12:
                return None
            fight = cls([slot[ID] for slot in ring], enemy)
            for slot, saved in zip(fight.ring, ring):
                if slot[ID] not in CONTENT.modules:
                    return None
                slot[CHARGE] = _whole(saved[CHARGE], 0, 99)
                slot[OFF] = bool(saved[OFF])
                slot[FIRED] = bool(saved[FIRED])
            for name in ("swaps_max", "enemy_hp_max", "enemy_hp", "enemy_shield", "script_i", "hull", "hull_max", "shield", "heat",
                         "peak_heat", "mark", "decoy", "turn", "swaps_used", "meltdowns", "overclocks", "best_hit"):
                setattr(fight, name, _whole(data[name], 0, 10 ** 6))
            fight.difficulty = data["difficulty"] if data["difficulty"] in HIT_SHIFT else "normal"
            fight.last = [(str(a), _whole(b, 0, 999)) for a, b in data["last"]]
            fight.outcome = data["outcome"] if data["outcome"] in ("", "won", "lost") else ""
            return fight
        except (KeyError, TypeError, ValueError, IndexError):
            return None

    # ---- what can be read -------------------------------------------------------------------------------------------
    @property
    def script(self):
        return CONTENT.enemies[self.enemy]["script"]

    @property
    def armour(self):
        return CONTENT.enemies[self.enemy]["armour"]

    def intents(self, count=3):
        """The enemy's next `count` actions as (kind, number): attack numbers already include the difficulty."""
        out = []
        for k in range(count):
            step = self.script[(self.script_i + k) % len(self.script)]
            value = step[1] if len(step) > 1 else 0
            if step[0] == "attack":
                value = max(1, value + HIT_SHIFT[self.difficulty])
            out.append((step[0], value))
        return out

    def amplified(self, index):
        """True when the module in this slot gets the Amp boost: the slot before it holds a working Amp."""
        before = self.ring[index - 1]
        return before[ID] == "amplifier" and not before[OFF] and len(self.ring) > 1

    def cool_neighbour(self, index):
        ring = self.ring
        for other in (ring[index - 1], ring[(index + 1) % len(ring)]):
            if other[ID] == "coolant" and not other[OFF]:
                return True
        return False

    def overclock_heat(self, index=0):
        spec = CONTENT.modules[self.ring[index][ID]]
        return max(0, spec["oc_heat"] - (1 if self.cool_neighbour(index) else 0))

    # ---- the player's moves -----------------------------------------------------------------------------------------
    def swap(self, i):
        """Swap slot i with the next one round the ring. False when no swap is left or the number is bad."""
        n = len(self.ring)
        if self.outcome or self.swaps_used >= self.swaps_max or not 0 <= i < n:
            return False
        j = (i + 1) % n
        self.ring[i], self.ring[j] = self.ring[j], self.ring[i]
        self.swaps_used += 1
        return True

    def fire(self, overclock=False, log=None):
        """Play the turn out. Returns the log list (or None)."""
        if self.outcome:
            return log
        self._fire_top(overclock, log)
        for slot in self.ring[1:]:
            if slot[ID] == "capacitor" and not slot[OFF]:
                slot[CHARGE] = min(CONTENT.modules["capacitor"]["max_charge"], slot[CHARGE] + 1)
        if self.enemy_hp <= 0:
            self.enemy_hp = 0
            self.outcome = "won"
            self.turn += 1
            _note(log, "won", self.turn)
            return log
        self._check_melt(log)
        self._enemy_turn(log)
        self._check_melt(log)
        self.shield //= 2
        fall = 1 + (1 if any(s[ID] == "radiator" and not s[OFF] for s in self.ring) else 0)
        self.heat = max(0, self.heat - fall)
        self.ring.append(self.ring.pop(0))
        self.turn += 1
        self.swaps_used = 0
        if self.hull <= 0:
            self.hull = 0
            self.outcome = "lost"
            _note(log, "lost", self.turn)
        return log

    def preview_fire(self, index, overclock, log):
        """What firing the module in slot `index` would do if it were on top now, on a copy (its neighbours stay the same)."""
        trial = self.clone()
        trial.ring = trial.ring[index:] + trial.ring[:index]
        trial._fire_top(overclock and not trial.ring[0][OFF], log)
        return trial

    def _fire_top(self, overclock, log):
        slot = self.ring[0]
        if slot[OFF]:
            slot[OFF] = False
            self.last = []
            _note(log, "offline", 0, slot[ID])
            return
        spec = CONTENT.modules[slot[ID]]
        boost = self.amplified(0)
        times = 2 if overclock else 1
        cost = self.overclock_heat(0) if overclock else 0
        repeat = list(self.last) if slot[ID] == "mirror" else None
        charge = slot[CHARGE]
        done = []
        before = self.enemy_hp + self.enemy_shield
        _note(log, "fire", times, slot[ID])
        for _ in range(times):
            if repeat is None:
                self._effect(slot[ID], spec, boost, charge, done, log)
            else:
                for effect, amount in repeat:
                    self._apply(effect, _boost(amount) if boost else amount, log)
                    done.append((effect, _boost(amount) if boost else amount))
        self.best_hit = max(self.best_hit, before - (self.enemy_hp + self.enemy_shield))
        slot[FIRED] = True
        if slot[ID] == "capacitor":
            slot[CHARGE] = 0
        if overclock:
            self.overclocks += 1
        extra = cost + spec.get("self_heat", 0) * times
        if extra:
            self._heat(extra)
            _note(log, "heat", extra)
        # Mirror repeats one firing's worth, so an overclock on the module before it is not copied twice over.
        self.last = done[:len(done) // times] if done else []

    def _effect(self, mid, spec, boost, charge, done, log):
        def add(effect, amount):
            amount = _boost(amount) if boost else amount
            self._apply(effect, amount, log)
            done.append((effect, amount))

        if mid in ("laser", "amplifier"):
            add("hit", spec["damage"])
        elif mid == "missile":
            add("pierce", spec["damage"])
        elif mid == "capacitor":
            add("hit", spec["per_charge"] * charge)
        elif mid == "lance":
            add("hit", spec["damage"] + self.heat)
        elif mid == "shield":
            add("shield", spec["shield"])
        elif mid == "coolant":
            add("cool", spec["cool"])
        elif mid == "repair":
            add("heal", spec["heal"])
        elif mid == "scanner":
            add("mark", spec["mark"])
        elif mid == "decoy":
            self._apply("decoy", 1, log)
            done.append(("decoy", 1))
        elif mid == "radiator":
            vented = min(spec["vent"], self.heat)
            if vented:
                self.heat -= vented
                _note(log, "cool", vented)
                add("hit", spec["per_heat"] * vented)

    def _apply(self, effect, amount, log):
        if effect in ("hit", "pierce"):
            damage = amount + self.mark if amount > 0 else 0
            if effect == "hit":
                damage = max(0, damage - self.armour)
            soaked = min(self.enemy_shield, damage)
            self.enemy_shield -= soaked
            self.enemy_hp -= damage - soaked
            _note(log, "hit", damage - soaked, soaked)
        elif effect == "shield":
            self.shield = min(99, self.shield + amount)
            _note(log, "shield", amount)
        elif effect == "cool":
            lost = min(self.heat, amount)
            self.heat -= lost
            _note(log, "cool", lost)
        elif effect == "heal":
            gained = min(self.hull_max - self.hull, amount)
            self.hull += gained
            _note(log, "heal", gained)
        elif effect == "mark":
            self.mark = min(CONTENT.modules["scanner"]["max_mark"], self.mark + amount)
            _note(log, "mark", self.mark)
        elif effect == "decoy":
            self.decoy = min(3, self.decoy + amount)
            _note(log, "decoy", self.decoy)

    def _heat(self, amount):
        self.heat += amount
        self.peak_heat = max(self.peak_heat, self.heat)

    def _check_melt(self, log):
        if self.heat <= MELT_LIMIT:
            return
        self.meltdowns += 1
        self.heat = MELT_HEAT
        hurt = min(MELT_DAMAGE, self.hull - 1)          # a meltdown never ends a fight on its own
        self.hull -= max(0, hurt)
        n = len(self.ring)
        for k in (1, 2):
            self.ring[k % n][OFF] = True
        _note(log, "meltdown", hurt)

    def _enemy_turn(self, log):
        kind, value = self.intents(1)[0]
        self.script_i = (self.script_i + 1) % len(self.script)
        if self.decoy:
            self.decoy -= 1
            _note(log, "decoyed", 0, kind)
            return
        if kind == "attack":
            soaked = min(self.shield, value)
            self.shield -= soaked
            self.hull -= value - soaked
            _note(log, "struck", value - soaked, soaked)
        elif kind == "flare":
            self._heat(value)
            _note(log, "flare", value)
        elif kind == "jam":
            slot = self.ring[value % len(self.ring)]
            slot[OFF] = True
            _note(log, "jam", value, slot[ID])
        elif kind == "heal":
            gained = min(self.enemy_hp_max - self.enemy_hp, value)
            self.enemy_hp += gained
            _note(log, "mend", gained)
        elif kind == "guard":
            self.enemy_shield += value
            _note(log, "guard", value)
        else:
            _note(log, kind, 0)


def _boost(amount):
    return (amount * 3 + 1) // 2


def _note(log, kind, number=0, detail=""):
    if log is not None:
        log.append((kind, number, detail))


def _whole(value, low, high):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("not a whole number")
    return max(low, min(high, value))
