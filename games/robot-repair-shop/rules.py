"""Robot Repair Shop -- the wiring model. Pure functions, no DOM, no clock, no randomness.

A robot has one patch bay (a chain robot has two). A bay has N command sockets on the left and N numbered ports on the right. The player runs
one cable from each command to a port (a permutation). Inside the robot each port is wired to exactly one motion, which the player cannot see.
A port may also have one of three faults, each cured by one part fitted into that port:

    mirror  the motion comes out on the wrong side (left and right swapped)     cured by the inverter
    stuck   nothing happens at all                                             cured by the bypass
    twice   the motion is done twice                                           cured by the delay buffer

A probe presses a command: the signal runs down the cable into a port and the robot moves (or not). In a chain robot the motion the first bay
makes (its motor, e.g. "wave") is the socket the second bay is fed from, so one press shows two motions.

A robot is fixed when every command makes exactly its wanted motion, once, in every bay.
"""

SIDES = ("L", "R")
SIDE_WORDS = {"L": "left", "R": "right"}
MOTORS = ("wave", "turn", "tilt", "step", "wink", "flap")
MOTOR_PHRASES = {
    "wave": "waves the %s arm",
    "turn": "turns %s",
    "tilt": "tilts its head %s",
    "step": "steps with the %s foot",
    "wink": "winks the %s eye",
    "flap": "twitches the %s antenna",
}
FAULTS = ("mirror", "stuck", "twice")
PARTS = ("inverter", "bypass", "buffer")
PART_FOR = {"mirror": "inverter", "stuck": "bypass", "twice": "buffer"}
PART_NAMES = {"inverter": "inverter", "bypass": "bypass", "buffer": "delay buffer"}
FAULT_WORDS = {"mirror": "swaps left and right", "stuck": "never fires", "twice": "fires twice"}
BAY_NAMES = ("A", "B")


def motion(motor, side):
    return motor + "-" + side


def split(m):
    motor, side = m.split("-")
    return motor, side


def mirrored(m):
    motor, side = split(m)
    return motion(motor, "R" if side == "L" else "L")


def motion_words(m, twice=False):
    """"waves the left arm" (and ", twice")."""
    motor, side = split(m)
    text = MOTOR_PHRASES[motor] % SIDE_WORDS[side]
    return text + " twice" if twice else text


class Bay:
    """One patch bay: the wanted motion per command (or per socket), and the hidden inside of the ports."""

    def __init__(self, wanted, hidden, faults=None):
        self.wanted = tuple(wanted)                              # wanted[i]: the motion command i must make
        self.hidden = tuple(int(c) for c in hidden)              # hidden[j]: which command's motion port j drives
        self.faults = dict(faults or {})                         # fault -> port
        self.n = len(self.wanted)

    def fault_at(self, port):
        for name, p in self.faults.items():
            if p == port:
                return name
        return None

    def drives(self, port):
        """The motion port `port` is meant to make (before any fault)."""
        return self.wanted[self.hidden[port]]

    def signal(self, port, part):
        """What one signal into `port` (holding `part` or None) makes: (motion, twice) or None when nothing moves."""
        fault = self.fault_at(port)
        if fault == "stuck" and part != "bypass":
            return None
        m = self.drives(port)
        if (fault == "mirror") != (part == "inverter"):
            m = mirrored(m)
        return m, fault == "twice" and part != "buffer"

    def socket_of(self, m):
        """Which socket of the next bay a motion of this bay feeds: the command whose wanted motion uses the same motor."""
        motor = split(m)[0]
        for i, want in enumerate(self.wanted):
            if split(want)[0] == motor:
                return i
        return None

    def fix(self):
        """The one cabling and part placement that makes this bay right: (cables, parts)."""
        cables = [self.hidden.index(i) for i in range(self.n)]
        parts = {port: PART_FOR[fault] for fault, port in self.faults.items()}
        return cables, parts


class Robot:
    def __init__(self, robot_id, name, words, bays, story, caption, par, hue=0, shape=0):
        self.id = robot_id
        self.name = name
        self.words = tuple(words)                                # the owner's words: the command buttons
        self.bays = tuple(bays)                                  # one Bay, or two for a chain
        self.story = story
        self.caption = caption
        self.par = par                                           # fewest probes that always pin the wiring down
        self.hue = hue
        self.shape = shape
        self.n = len(self.words)

    @property
    def chain(self):
        return len(self.bays) == 2

    def bin(self):
        """part -> how many the parts bin holds for this robot: one for every fault."""
        out = {}
        for bay in self.bays:
            for fault in bay.faults:
                out[PART_FOR[fault]] = out.get(PART_FOR[fault], 0) + 1
        return out

    def arrival(self):
        """The cables and parts the robot arrives with: straight across, nothing fitted."""
        return [list(range(b.n)) for b in self.bays], [{} for _ in self.bays]

    def path(self, cables, parts, i):
        """Press command i: a list, one entry per bay reached: {"bay", "port", "part", "result": (motion, twice) or None}."""
        out = []
        socket = i
        for k, bay in enumerate(self.bays):
            port = cables[k][socket]
            part = parts[k].get(port)
            result = bay.signal(port, part)
            out.append({"bay": k, "port": port, "part": part, "result": result})
            if result is None or k + 1 == len(self.bays):
                break
            socket = bay.socket_of(result[0])
            if socket is None:
                break
        return out

    def wanted_for(self, i):
        return [bay.wanted[i] for bay in self.bays]

    def command_right(self, cables, parts, i):
        steps = self.path(cables, parts, i)
        if len(steps) != len(self.bays):
            return False
        return all(s["result"] == (self.bays[s["bay"]].wanted[i], False) for s in steps)

    def is_fixed(self, cables, parts):
        return all(self.command_right(cables, parts, i) for i in range(self.n))

    def fix(self):
        fixes = [bay.fix() for bay in self.bays]
        return [c for c, _p in fixes], [p for _c, p in fixes]


def is_permutation(seq, n):
    return isinstance(seq, list) and len(seq) == n and all(isinstance(x, int) and not isinstance(x, bool) for x in seq) and sorted(seq) == list(range(n))


def path_words(robot, steps, i=None):
    """One printed line for a press: "Pip waves the left arm." For a chain, what each half did."""
    if len(steps) == 1:
        r = steps[0]["result"]
        return "Nothing happens. The lamp only flickers." if r is None else "%s %s." % (robot.name, motion_words(*r))
    bits = []
    for s in steps:
        r = s["result"]
        who = "The front half" if s["bay"] == 0 else "the back half"
        bits.append("%s %s" % (who, "does nothing" if r is None else motion_words(*r)))
    if len(steps) == 1:
        return bits[0] + "."
    return "%s, then %s." % (bits[0], bits[1])
