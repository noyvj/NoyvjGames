"""Shoring's solver. Pure Python, no DOM, no clock, no luck.

A tunnel map is a list of rows: "#" rock, "." open tunnel, "x" tunnel with cart rails (no prop can stand there). A span is a straight run of tunnel,
across or down, with no prop in it. Every span must be at most `limit` squares long. `fewest` tries every useful place for a prop, so the number it
returns is proved to be the smallest."""


def lines(tunnels):
    """Every unbroken straight line of tunnel, across then down."""
    height, width = len(tunnels), len(tunnels[0])
    out = []
    for across in (True, False):
        for i in range(height if across else width):
            run = []
            for j in range(width if across else height):
                r, c = (i, j) if across else (j, i)
                if tunnels[r][c] == "#":
                    if run:
                        out.append(run)
                    run = []
                else:
                    run.append((r, c))
            if run:
                out.append(run)
    return out


def long_spans(tunnels, limit, props):
    out = []
    for line in lines(tunnels):
        span = []
        for cell in line + [None]:
            if cell is None or cell in props:
                if len(span) > limit:
                    out.append(span)
                span = []
            else:
                span.append(cell)
    return out


def _windows(tunnels, limit, props):
    """For each long span, the places a prop could go in its first limit + 1 squares: one of them must be used."""
    return [[cell for cell in span[:limit + 1] if tunnels[cell[0]][cell[1]] == "."] for span in long_spans(tunnels, limit, props)]


def _need(windows):
    """A lower bound: windows that share no square each need their own prop."""
    used, count = set(), 0
    for window in sorted(windows, key=len):
        if not used.intersection(window):
            used.update(window)
            count += 1
    return count


def _search(tunnels, limit, props, spare, banned):
    windows = _windows(tunnels, limit, props)
    if not windows:
        return set()
    if _need(windows) > spare:
        return None
    window = min(windows, key=len)
    tried = set()
    for cell in window:
        if cell in banned:
            continue
        more = _search(tunnels, limit, props | {cell}, spare - 1, banned | tried)
        if more is not None:
            return more | {cell}
        tried.add(cell)
    return None


def fewest(tunnels, limit, props=(), most=40):
    """The fewest extra props that finish the map from `props`, as a set, or None if it cannot be done within `most`."""
    props = set(props)
    for spare in range(_need(_windows(tunnels, limit, props)), most + 1):
        found = _search(tunnels, limit, props, spare, set())
        if found is not None:
            return found
    return None
