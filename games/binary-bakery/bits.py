"""Binary Bakery -- tray rows. A row of trays is a tuple of sizes, biggest first (the way a binary number is written), and a setting is a tuple of 0 and 1
of the same length, one per tray. Everything here is a pure function."""


def powers(n):
    """The n power-of-two trays, biggest first: powers(4) is (8, 4, 2, 1)."""
    return tuple(1 << i for i in range(n - 1, -1, -1))


def value(trays, setting):
    """How many buns the row bakes: the sum of the trays that are on."""
    return sum(size for size, on in zip(trays, setting) if on)


def blank(trays):
    return (0,) * len(trays)


def setting_of(trays, number):
    """The setting of a row of powers of two that bakes `number` (None when it does not fit)."""
    if not 0 <= number <= sum(trays):
        return None
    out, left = [], number
    for size in trays:
        on = 1 if size <= left else 0
        left -= size * on
        out.append(on)
    return tuple(out) if not left else None


def string(setting):
    """The binary string of a setting, for example "1101"."""
    return "".join("1" if on else "0" for on in setting)


def distance(a, b):
    """How many switches differ between two settings."""
    return sum(1 for x, y in zip(a, b) if x != y)


def all_settings(n):
    """Every one of the 2**n settings of n switches, in counting order."""
    return [tuple((k >> (n - 1 - i)) & 1 for i in range(n)) for k in range(1 << n)]


def words(trays, setting):
    """The sum in words, for example "8 + 4 + 1 = 13"."""
    on = [str(size) for size, state in zip(trays, setting) if state]
    if not on:
        return "0"
    return on[0] if len(on) == 1 else "%s = %d" % (" + ".join(on), value(trays, setting))
