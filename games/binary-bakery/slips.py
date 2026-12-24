"""Binary Bakery -- how an order slip is written down. Every slip is a list of tray rows plus a kind that says when the rows are right. The chapter modules
(orders_*.py) call these builders; orders.py collects them.

A row is {"label", "trays" (biggest first), "stuck" ({index: 0 or 1}), "fixed" (a whole setting the player cannot change, or None), "target" (the number
this row must bake, or None when the slip judges the rows together)}."""

import bits

KINDS = ("exact", "batch", "add", "broken", "letter", "hex")


def _row(label, trays, target=None, stuck=None, fixed=None):
    return {"label": label, "trays": tuple(trays), "stuck": dict(stuck or {}), "fixed": fixed, "target": target}


def _slip(kind, customer, ask, thanks, rows, **more):
    out = {"kind": kind, "customer": customer, "ask": ask, "thanks": thanks, "rows": rows}
    out.update(more)
    return out


def exact(n, target, customer, ask, thanks):
    """Make `target` on n trays."""
    return _slip("exact", customer, ask, thanks, [_row("Your trays", bits.powers(n), target)], target=target)


def batch(n, first, second, customer, ask, thanks):
    """Two bags, each on its own row of n trays. Either row may hold either bag."""
    rows = [_row("Top row", bits.powers(n)), _row("Bottom row", bits.powers(n))]
    return _slip("batch", customer, ask, thanks, rows, bags=(first, second))


def add(n, have, total, customer, ask, thanks):
    """`have` buns are already in the warm drawer (that row cannot be changed); the second row must bring the two rows to `total`."""
    trays = bits.powers(n)
    rows = [_row("Already in the drawer", trays, fixed=bits.setting_of(trays, have)), _row("Your trays", trays)]
    return _slip("add", customer, ask, thanks, rows, have=have, total=total)


def broken(n, spares, stuck, target, customer, ask, thanks):
    """n power trays plus any spare trays of odd sizes; `stuck` maps a tray SIZE to 1 (stuck on) or 0 (stuck off). Exactly one setting is right."""
    trays = bits.powers(n) + tuple(spares)
    by_index = {trays.index(size): state for size, state in stuck.items()}
    return _slip("broken", customer, ask, thanks, [_row("Your trays", trays, target, stuck=by_index)], target=target, spares=tuple(spares))


def letter(word, customer, ask, thanks):
    """A letter cake: one row of eight trays per letter, each baking that letter's ASCII code."""
    rows = [_row("Letter %d: %s" % (i + 1, c), bits.powers(8), ord(c)) for i, c in enumerate(word)]
    return _slip("letter", customer, ask, thanks, rows, word=word)


def icing(code, customer, ask, thanks):
    """Half-byte icing: a two-digit hex code, one row of four trays per digit."""
    rows = [_row("%s digit: %s" % (which, c), bits.powers(4), int(c, 16)) for which, c in zip(("First", "Second"), code)]
    return _slip("hex", customer, ask, thanks, rows, code=code)
