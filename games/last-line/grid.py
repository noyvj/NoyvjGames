"""Last Line -- the grid every other module shares: cell numbering, neighbours and the hash behind the living hedge.

A cell is one number, y * size + x. Rooms sit at odd (x, y); a "connector" has exactly one odd coordinate and joins two rooms; a "pillar" has
none and is always hedge (except inside the centre chamber). The border is solid hedge apart from the gates."""

MASK = (1 << 64) - 1
DIRS = ((0, -1), (1, 0), (0, 1), (-1, 0))          # north, east, south, west: the fixed tie-break order for routes
INF = 10 ** 9


def xy(size, i):
    return i % size, i // size


def idx(size, x, y):
    return y * size + x


def neighbours(size, i):
    x, y = i % size, i // size
    out = []
    for dx, dy in DIRS:
        nx, ny = x + dx, y + dy
        if 0 <= nx < size and 0 <= ny < size:
            out.append(ny * size + nx)
    return out


def is_room(size, i):
    x, y = xy(size, i)
    return x % 2 == 1 and y % 2 == 1 and 0 < x < size - 1 and 0 < y < size - 1


def is_connector(size, i):
    x, y = xy(size, i)
    return (x % 2) != (y % 2) and 0 < x < size - 1 and 0 < y < size - 1


def mix64(z):
    """splitmix64's finaliser: a well spread 64-bit number from any 64-bit number."""
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    return z ^ (z >> 31)


def dist2(a, b):
    """Squared distance between two (x, y) pairs."""
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
