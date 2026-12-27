"""Log Stack's balance rule and solver. Pure Python, exact fractions, no DOM, no clock, no luck.

A log is a list of square weights (a heavy butt end is a bigger number). A pile is a list of [log, left column, flipped] in the order the logs
were laid; each log falls until it meets the ground or a log. A log rests its weight, and whatever presses on it, on the outermost squares that
hold it (more on the nearer one). Its balance point must lie between the outer edges of those squares, not on them, or it tips."""

from fractions import Fraction


def shape(log, flip):
    return list(reversed(log)) if flip else list(log)


def cells_of(logs, pile):
    """[(row, col, flip, weights)] per pile entry, and the {(row, col): pile position} map. Row 0 is the ground."""
    tops, grid, out = {}, {}, []
    for at, (i, col, flip) in enumerate(pile):
        weights = shape(logs[i], flip)
        row = max(tops.get(c, 0) for c in range(col, col + len(weights)))
        for c in range(col, col + len(weights)):
            grid[(row, c)] = at
            tops[c] = row + 1
        out.append((row, col, flip, weights))
    return out, grid


def balance(logs, pile):
    """(balance point of every pile entry in columns, positions of the entries that tip)."""
    laid, grid = cells_of(logs, pile)
    carried = [[] for _ in pile]
    centres, tipping = [None] * len(pile), []
    half = Fraction(1, 2)
    for at in sorted(range(len(pile)), key=lambda k: -laid[k][0]):
        row, col, _, weights = laid[at]
        points = [(col + k + half, Fraction(w)) for k, w in enumerate(weights)] + carried[at]
        total = sum(w for _, w in points)
        centre = sum(x * w for x, w in points) / total
        centres[at] = centre
        if row == 0:
            continue
        under = [c for c in range(col, col + len(weights)) if (row - 1, c) in grid]
        low, high = under[0], under[-1]
        if not low < centre < high + 1:
            tipping.append(at)
        a, b = low + half, high + half
        if a == b:
            carried[grid[(row - 1, low)]].append((a, total))
        else:
            x = min(max(centre, a), b)
            right = total * (x - a) / (b - a)
            carried[grid[(row - 1, low)]].append((a, total - right))
            carried[grid[(row - 1, high)]].append((b, right))
    return centres, sorted(tipping)


def height_of(logs, pile):
    laid, _ = cells_of(logs, pile)
    return max((row + 1 for row, _, _, _ in laid), default=0)


def steady(logs, pile, width, height):
    """Is every entry inside the cradle and height, with no log used twice and nothing tipping after any log was laid?"""
    used = set()
    for n, (i, col, flip) in enumerate(pile):
        if i in used or not 0 <= i < len(logs) or not 0 <= col <= width - len(logs[i]) or flip not in (0, 1):
            return False
        used.add(i)
        part = pile[:n + 1]
        if height_of(logs, part) > height or balance(logs, part)[1]:
            return False
    return True


def moves(logs, pile, width, height):
    """Every log that can be laid next without tipping anything, longest logs first."""
    used = {i for i, _, _ in pile}
    seen = set()
    for i in sorted((k for k in range(len(logs)) if k not in used), key=lambda k: (-len(logs[k]), -sum(logs[k]), k)):
        key = tuple(logs[i])
        if key in seen or key[::-1] in seen:      # identical logs: try only one of them
            continue
        seen.add(key)
        for flip in ((0,) if logs[i] == logs[i][::-1] else (0, 1)):
            for col in range(width - len(logs[i]) + 1):
                part = list(pile) + [[i, col, flip]]
                if height_of(logs, part) <= height and not balance(logs, part)[1]:
                    yield [i, col, flip]


def _picture(logs, pile):
    laid, _ = cells_of(logs, pile)
    return frozenset((row, col, tuple(weights)) for row, col, _, weights in laid)


def solve(logs, width, height, pile=(), limit=60000):
    """The pile finished (a full list of entries), or None when there is no way (or the search limit was reached)."""
    seen = set()
    budget = [limit]

    def search(part):
        if len(part) == len(logs):
            return part
        if budget[0] <= 0:
            return None
        budget[0] -= 1
        laid, _ = cells_of(logs, part)
        tops = [0] * width
        for row, col, _, weights in laid:
            for c in range(col, col + len(weights)):
                tops[c] = max(tops[c], row + 1)
        used = {i for i, _, _ in part}
        if sum(height - t for t in tops) < sum(len(logs[i]) for i in range(len(logs)) if i not in used):
            return None
        for step in moves(logs, part, width, height):
            picture = _picture(logs, part + [step])
            if picture in seen:
                continue
            seen.add(picture)
            found = search(part + [step])
            if found:
                return found
        return None

    return search([list(e) for e in pile])
