"""Repair the Ship's Code: the limits of the sandbox and the checks that keep values small.

The player's code is never handed to Python's exec or eval: sandbox.py walks its syntax tree itself. These limits make sure that walking cannot use much time
or memory either. Nothing here is a clock: the budget counts operations, so the same code always stops at the same place."""

MAX_SOURCE = 4000          # characters of code
MAX_NODES = 1200           # syntax tree nodes
MAX_DEPTH = 32             # syntax tree nesting
STEP_BUDGET = 40000        # operations for one test
MAX_CALL_DEPTH = 24        # functions calling functions
MAX_ITEMS = 5000           # elements in one list, tuple, table or range
MAX_TEXT = 5000            # characters in one string
MAX_BITS = 512             # size of one whole number
MAX_WEIGHT = 20000         # everything inside one value, counted deeply
MAX_VALUE_DEPTH = 20       # lists inside lists
MAX_OUTPUT = 800           # characters printed


class SandboxError(Exception):
    """Something the player's code did. `plain` is said first; `raw` is the Python-style message, shown on request."""

    kind = "error"

    def __init__(self, plain, raw="", line=0):
        Exception.__init__(self, plain)
        self.plain = plain
        self.raw = raw or plain
        self.line = line


class Refused(SandboxError):
    kind = "refused"


class OutOfSteps(SandboxError):
    kind = "steps"


class TooBig(SandboxError):
    kind = "big"


def too_big(what="That value"):
    return TooBig("%s grew too big for the ship's computer." % what, "MemoryError: value too large for the sandbox")


def weigh(value):
    """How much is inside `value`, counted deeply and without recursion. Raises when it passes the limits, so that comparing, printing or sorting it
    can never run for long inside Python itself (a list can hold the same big list many times over, or itself)."""
    total = 0
    stack = [(value, 0)]
    while stack:
        item, depth = stack.pop()
        kind = type(item)
        if kind is str:
            total += 1 + len(item) // 10
        elif kind is int:
            total += 1 + item.bit_length() // 64
        elif kind in (list, tuple, dict):
            if depth >= MAX_VALUE_DEPTH:
                raise TooBig("Those lists are nested too deeply.", "RecursionError: nesting too deep for the sandbox")
            total += 1 + len(item)
            if total > MAX_WEIGHT:
                raise too_big()
            if kind is dict:
                stack.extend((k, depth + 1) for k in item)
                stack.extend((v, depth + 1) for v in item.values())
            else:
                stack.extend((v, depth + 1) for v in item)
        else:
            total += 1
        if total > MAX_WEIGHT:
            raise too_big()
    return total


def checked(value):
    """A value fresh from an operation: refuse the sizes and kinds the ship's computer does not keep."""
    kind = type(value)
    if kind is int:
        if value.bit_length() > MAX_BITS:
            raise too_big("That number")
    elif kind is str:
        if len(value) > MAX_TEXT:
            raise too_big("That text")
    elif kind in (list, tuple, dict):
        if len(value) > MAX_ITEMS:
            raise too_big("That list")
    elif kind is complex:
        raise Refused("That makes a complex number, which the ship does not use.", "complex numbers are switched off")
    return value
