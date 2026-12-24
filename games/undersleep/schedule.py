"""A day's plan: blocks on a 24-hour circle. A block is [kind, start, length] in minutes; it may run past midnight."""

from blocks import BLOCKS, STEP
from curve import DAY, wrap

MAX_BLOCKS = 24


def snap(minutes):
    return wrap(int(round(minutes / float(STEP))) * STEP)


def cells(block):
    """The quarter hours a block covers."""
    start, length = block[1] // STEP, block[2] // STEP
    return {(start + i) % (DAY // STEP) for i in range(length)}


def used(plan, skip=None):
    taken = set()
    for i, block in enumerate(plan):
        if i != skip:
            taken |= cells(block)
    return taken


def clash(plan, block, skip=None):
    """The first block in the plan that `block` would sit on top of, or None."""
    mine = cells(block)
    for i, other in enumerate(plan):
        if i != skip and mine & cells(other):
            return other
    return None


def free_start(plan, length, after=0):
    """The first quarter hour from `after` where a block of this length fits, or None."""
    taken = used(plan)
    total = DAY // STEP
    for offset in range(total):
        start = (after // STEP + offset) % total
        if all((start + i) % total not in taken for i in range(length // STEP)):
            return start * STEP
    return None


def valid_block(item):
    if not (isinstance(item, (list, tuple)) and len(item) == 3):
        return None
    kind, start, length = item
    info = BLOCKS.get(kind) if isinstance(kind, str) else None
    if info is None:
        return None
    for value in (start, length):
        if isinstance(value, bool) or not isinstance(value, int) or value % STEP:
            return None
    if not 0 <= start < DAY or not info["shortest"] <= length <= info["longest"]:
        return None
    return [kind, start, length]


def clean_plan(items):
    """A saved plan with anything broken or overlapping left out."""
    plan = []
    if isinstance(items, list):
        for item in items[:MAX_BLOCKS * 2]:
            block = valid_block(item)
            if block and len(plan) < MAX_BLOCKS and clash(plan, block) is None:
                plan.append(block)
    return plan


def main_sleep(plan):
    """The longest sleep block, or None."""
    sleeps = [b for b in plan if b[0] == "sleep"]
    return max(sleeps, key=lambda b: (b[2], b[1])) if sleeps else None


def covered(plan):
    return len(used(plan)) * STEP


def compose(plan, fixed):
    """The day as it will be lived: fixed blocks (work shifts, invitations) win, and planned blocks that would overlap them sit out."""
    day = [dict(kind=f[0], start=f[1], length=f[2], i=-1, note=f[3]) for f in fixed]
    taken = used([f[:3] for f in fixed])
    hidden = []
    for i, block in enumerate(plan):
        if cells(block) & taken:
            hidden.append(block)
        else:
            day.append(dict(kind=block[0], start=block[1], length=block[2], i=i, note=""))
    day.sort(key=lambda b: (b["start"], b["kind"]))
    return day, hidden
