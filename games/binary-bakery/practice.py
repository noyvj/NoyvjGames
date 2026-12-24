"""Binary Bakery -- the Practice Counter: endless plain slips for repeating the routine. A slip is a pure function of a shared seed code, the number of
trays and the slip's place in the queue (shared/seed.py's generator), so the same code gives the same queue to anyone. No clock, no system randomness."""

import bits
import customers
import seed
import slips

GAME = "binary-bakery"
TRAY_CHOICES = (4, 6, 8)
MAX_INDEX = 10 ** 6
_PEOPLE = tuple(customers.BY_ID)


def check_seed(text):
    """{"ok", "seed", "message"} for a typed code."""
    return seed.validate(text, GAME)


def _draw(code, trays, index):
    rng = seed.Rng("%s/%d/%d" % (code, trays, index))
    return rng.randint(1, (1 << trays) - 1), _PEOPLE[rng.below(len(_PEOPLE))]


def order(code, trays, index):
    target, who = _draw(code, trays, index)
    if index and target == _draw(code, trays, index - 1)[0]:
        target = target % ((1 << trays) - 1) + 1         # never the same number twice running
    out = slips.exact(trays, target, who, "%d buns, please." % target, "Just right. Thank you.")
    out.update(id="practice", practice=True, number=index + 1, chapter=None)
    return out


def top(trays):
    return sum(bits.powers(trays))
