"""Glitch Hunter -- the room engine: a small deterministic rule set. No clock, no random source, no DOM.

A room is a map of characters plus a set of quirk flags (quirks.py). `step(room, state, action)` returns (new state, events) or
None when the action changes nothing. An EVENT is something the room's rule card says cannot happen: that is a glitch.

Map: # wall, . floor, @ you, E exit, k key, D door, b box, B box on a plate, p plate, G gate, > < ^ v belts, c coin, - coin slot
(takes a coin), T toll gate (wants `price` coins). Actions: U D L R (move), G (pick up or put down).

State is a tuple: (you, boxes, keys, hands, doors opened, coins left, meter, ghost box, ghost plate, hands before the last action,
slot marked empty, keys used up). Squares are numbers: row * width + column."""

from collections import namedtuple

import quirks as quirk_list

ACTIONS = ("U", "D", "L", "R", "G")
STEPS = {"U": (0, -1), "D": (0, 1), "L": (-1, 0), "R": (1, 0)}
BELTS = {">": "R", "<": "L", "^": "U", "v": "D"}
METER_MAX = 255
SLOT_LIMIT = 100

# event -> (the rule on the card, the short name for the log)
EVENTS = {
    "in_wall": ("Walls are solid.", "Inside a wall"),
    "box_in_wall": ("A box stops at a wall.", "Box in a wall"),
    "door_no_key": ("A shut door needs a key.", "Through a door with no key"),
    "box_in_door": ("A shut door stops a box.", "Box in a shut door"),
    "key_spare": ("A door uses up the key that opens it.", "The key survived the door"),
    "carry_two": ("You carry one thing.", "Two things in hand"),
    "item_copy": ("A thing you put down leaves your hands.", "One key became two"),
    "share_tile": ("Two things cannot share a square.", "Standing inside a box"),
    "box_stack": ("Two boxes cannot share a square.", "Box inside a box"),
    "box_copy": ("There is only one of each box.", "A second box"),
    "box_leap": ("A push moves a box one square.", "Box jumped two squares"),
    "belt_leap": ("A belt carries one square at a time.", "Belt jumped two squares"),
    "gate_closed": ("A gate only opens while something weighs a plate.", "Through a shut gate"),
    "box_in_gate": ("A shut gate stops a box.", "Box in a shut gate"),
    "double_coin": ("A coin counts once.", "One coin counted twice"),
    "meter_wrap": ("The coin meter never goes below zero.", "Meter below zero"),
    "short_toll": ("The toll gate wants its full price.", "Toll gate paid short"),
    "wrapped": ("The sides of the map do not meet.", "Out one side, in the other"),
    "box_wrapped": ("A box cannot leave the map.", "Box went round the edge"),
}

State = namedtuple("State", "you boxes keys hands doors coins meter ghost_box ghost_plate before slot used")


class Room:
    def __init__(self, data):
        self.id = data["id"]
        self.data = data
        rows = data["map"]
        self.height, self.width = len(rows), len(rows[0])
        self.flags = frozenset(data.get("quirks", ()))
        assert all(len(r) == self.width for r in rows), self.id
        assert self.flags <= set(quirk_list.FLAGS), self.id
        self.price = data.get("price", 0)
        self.tiles = "".join(rows)
        find = self._find
        self.walls, self.doors, self.gates = find("#"), find("D"), find("G")
        self.plates, self.tolls, self.drains = find("pB"), find("T"), find("-")
        self.belts = {i: BELTS[c] for i, c in enumerate(self.tiles) if c in BELTS}
        self.exit = self.tiles.index("E")
        boxes = tuple(sorted(find("bB")))
        self.start = State(you=self.tiles.index("@"), boxes=boxes, keys=frozenset(find("k")), hands=0, doors=frozenset(),
                           coins=frozenset(find("c")), meter=data.get("meter", 0), ghost_box=None, ghost_plate=None, before=0,
                           slot=False, used=0)
        self.box_count, self.key_count = len(boxes), len(self.start.keys)

    def _find(self, chars):
        return frozenset(i for i, c in enumerate(self.tiles) if c in chars)

    def neighbour(self, square, direction):
        """The next square that way, and whether it went round the edge. None when it is off the map."""
        x, y = square % self.width, square // self.width
        dx, dy = STEPS[direction]
        nx, ny = x + dx, y + dy
        if 0 <= nx < self.width and 0 <= ny < self.height:
            return ny * self.width + nx, False
        if "wrap_edge" in self.flags:
            return (ny % self.height) * self.width + (nx % self.width), True
        return None, False

    def solid_wall(self, square):
        """A wall that the room's bounds check also treats as one."""
        if square not in self.walls:
            return False
        if "offby_east" in self.flags and square % self.width == self.width - 1:
            return False
        if "offby_south" in self.flags and square // self.width == self.height - 1:
            return False
        return True

    def weighed(self, you, boxes):
        return any(p == you or p in boxes for p in self.plates)

    def gate_open(self, state, you, boxes):
        """Is a gate open, counting the weight of `you` (None: none) and `boxes`?"""
        if self.weighed(you, boxes):
            return True
        return "stale_plate" in self.flags and state.ghost_plate is not None

    def toll_open(self, meter):
        price = self.price - 1 if "offby_toll" in self.flags else self.price
        return meter >= price

    def box_blocked(self, state, square, boxes, you):
        """May a box not go to `square`, with the other boxes at `boxes` and you about to stand on `you`?"""
        if square is None or self.solid_wall(square) or square in boxes or square in self.tolls:
            return True
        if square in self.doors and square not in state.doors:
            return True
        if square not in self.gates:
            return False
        if "samestep_gate" in self.flags:      # the gate is read before anything moves
            return not self.gate_open(state, state.you, state.boxes)
        return not self.gate_open(state, you, boxes)


def _carry_box(room, state, boxes, square, you, events):
    """A box that arrived on a belt is carried on. Returns where it ends up and the new box list."""
    direction = room.belts.get(square)
    if direction is None:
        return square, boxes
    dest, round_edge = room.neighbour(square, direction)
    others = list(boxes)
    others.remove(square)
    if room.box_blocked(state, dest, others, you) or dest == you:
        return square, boxes
    if "double_belt" in room.flags:
        again, second = room.neighbour(dest, direction)
        if again is not None:
            dest, round_edge = again, round_edge or second
            events.add("belt_leap")
    if round_edge:
        events.add("box_wrapped")
    return dest, tuple(sorted(others + [dest]))


def _arrive(room, square, coins, meter, events):
    """What the square does to the meter as you land on it."""
    if square in coins:
        add = 2 if "double_coin" in room.flags else 1
        if add == 2:
            events.add("double_coin")
        return coins - {square}, min(METER_MAX, meter + add)
    if square in room.drains:
        if 0 < meter < SLOT_LIMIT:          # a slot cannot read a meter past this, so it takes nothing
            return coins, meter - 1
        if meter == 0 and "wrap_meter" in room.flags:
            events.add("meter_wrap")
            return coins, METER_MAX
    return coins, meter


def _grab(room, state):
    events = set()
    here = state.you
    keys, hands, slot = state.keys, state.hands, state.slot
    if here in keys and (hands == 0 or (slot and hands < 2)):
        keys, hands, slot = keys - {here}, hands + 1, False
    elif hands and here not in keys and room.tiles[here] in ".@k":
        first = len(keys) + hands + state.used == room.key_count      # the slot only fails to empty once
        keys = keys | {here}
        if "sticky_drop" in room.flags and first:
            events.add("item_copy")
        else:
            hands -= 1
        slot = False
    elif hands == 1 and here in keys and "sticky_swap" in room.flags and not slot:
        slot = True
    else:
        return None
    new = state._replace(keys=keys, hands=hands, slot=slot, before=state.hands, ghost_box=None, ghost_plate=None)
    if hands >= 2 > state.hands:
        events.add("carry_two")
    return new, frozenset(events)


def _walk(room, state, direction):
    events = set()
    flags = room.flags
    target, round_edge = room.neighbour(state.you, direction)
    if target is None or room.solid_wall(target):
        return None
    boxes, keys, hands, doors, used = state.boxes, state.keys, state.hands, state.doors, state.used
    ghost_box = ghost_plate = None
    # ---- a box in the way ----
    if target in boxes:
        # you still have to be able to go where the box is standing
        if target in room.doors and target not in doors:
            return None
        if target in room.gates and not room.gate_open(state, state.you if "samestep_gate" in flags else None, boxes):
            return None
        dest, box_round = room.neighbour(target, direction)
        others = list(boxes)
        others.remove(target)
        if room.box_blocked(state, dest, others, target):
            if "samestep_push" not in flags:
                return None
        else:
            leapt = False
            if "double_push" in flags:
                again, second = room.neighbour(dest, direction)
                if again is not None:
                    dest, box_round, leapt = again, box_round or second, True
            boxes = tuple(sorted(others + [dest]))
            if leapt:
                events.add("box_leap")
            if box_round:
                events.add("box_wrapped")
            dest, boxes = _carry_box(room, state, boxes, dest, target, events)
            # a second push of the same box straight after the first leaves the remembered copy behind
            if ("stale_box" in flags and state.ghost_box == (target, state.you, direction) and len(boxes) == room.box_count
                    and state.you not in boxes):
                boxes = tuple(sorted(boxes + (state.you,)))
            elif "stale_box" in flags:
                ghost_box = (dest, target, direction)
            if target in room.plates:
                ghost_plate = target
    # ---- doors, gates and tolls ----
    elif target in room.doors and target not in doors:
        if hands:
            doors = doors | {target}
            if "sticky_door" in flags:
                events.add("key_spare")
            else:
                hands, used = hands - 1, used + 1
        elif "samestep_hand" in flags and state.before:
            doors = doors | {target}
        else:
            return None
    elif target in room.gates:
        if not room.gate_open(state, state.you if "samestep_gate" in flags else None, boxes):
            return None
    elif target in room.tolls and not room.toll_open(state.meter):
        return None
    you = target
    if round_edge:
        events.add("wrapped")
    coins, meter = _arrive(room, you, state.coins, state.meter, events)
    # ---- a belt under your feet ----
    belt = room.belts.get(you)
    if belt is not None:
        dest, round_edge = room.neighbour(you, belt)
        blocked = (dest is None or room.solid_wall(dest) or dest in boxes or (dest in room.doors and dest not in doors)
                   or (dest in room.gates and not room.gate_open(state, None, boxes)) or (dest in room.tolls and not room.toll_open(meter)))
        if not blocked:
            you = dest
            if "double_belt" in flags:
                again, second = room.neighbour(you, belt)
                if again is not None:
                    you, round_edge = again, round_edge or second
                    events.add("belt_leap")
            if round_edge:
                events.add("wrapped")
            coins, meter = _arrive(room, you, coins, meter, events)
    new = State(you=you, boxes=boxes, keys=keys, hands=hands, doors=doors, coins=coins, meter=meter, ghost_box=ghost_box,
                ghost_plate=ghost_plate if "stale_plate" in flags else None, before=state.hands, slot=state.slot and hands > 0, used=used)
    if new == state:
        return None
    _judge(room, state, new, events)
    return new, frozenset(events)


def _judge(room, old, new, events):
    """Hold the new position against the rule card."""
    you, shut = new.you, room.doors - new.doors
    if you != old.you:
        if you in room.walls:
            events.add("in_wall")
        if you in shut or (new.doors != old.doors and not old.hands):
            events.add("door_no_key")
        if you in room.gates and not room.weighed(you, new.boxes):
            events.add("gate_closed")
        if you in room.tolls and new.meter < room.price:
            events.add("short_toll")
        if you in new.boxes:
            events.add("share_tile")
    if new.boxes != old.boxes:
        arrived = list(new.boxes)
        for b in old.boxes:
            if b in arrived:
                arrived.remove(b)
        for b in arrived:
            if b in room.walls:
                events.add("box_in_wall")
            if b in shut:
                events.add("box_in_door")
            if b in room.gates and not room.weighed(new.you, new.boxes):
                events.add("box_in_gate")
            if new.boxes.count(b) > 1:
                events.add("box_stack")
        if len(new.boxes) > len(old.boxes):
            events.add("box_copy")


def step(room, state, action):
    if action == "G":
        return _grab(room, state)
    if action in STEPS:
        return _walk(room, state, action)
    return None


def replay(room, moves):
    """Play a move string from the start. Returns (state, events in order with the move that caused them) or None if a move does nothing."""
    state, found = room.start, []
    for n, action in enumerate(moves):
        result = step(room, state, action)
        if result is None:
            return None
        state, events = result
        found += [(event, n + 1) for event in sorted(events)]
    return state, found
