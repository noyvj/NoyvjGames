"""Puzzle shed, part 3: the lighthouse lens (R4-PI-26). Mirrors turn the beam, prisms split it. Each level has one answer."""

from tide_keep import button, has_keep, keep_add, keep_ids, note, section

LENS_SIZE = 5
# (beam row on the left, mirror squares, prism squares, boat squares, starting tilt of every piece in that order)
LENS_LEVELS = (
    (3, (24, 19), (), (21,), "\\/"),
    (0, (20, 21, 0), (), (11,), "/\\/"),
    (4, (18, 20, 15, 13), (), (14, 17), "\\\\\\\\"),
    (2, (11, 4, 1), (2,), (12, 14), "\\/\\/"),
    (0, (3, 15, 19, 13), (14,), (8, 17, 20), "/\\\\//"),
    (2, (13, 23, 7, 20), (5, 12), (15, 2, 9), "/\\\\/\\\\"),
    (3, (8, 2, 20, 3, 5), (17,), (10, 23, 12), "\\\\//\\\\"),
    (3, (22, 16, 20, 15, 10), (11, 17), (0, 1, 2, 7), "\\//////"),
)


def lens_pieces(level):
    _row, mirrors, prisms, _boats, _start = LENS_LEVELS[level]
    return tuple(mirrors) + tuple(prisms)


def lens_start(level):
    return dict(zip(lens_pieces(level), LENS_LEVELS[level][4]))


def lens_lit(level, tilt):
    """Every square the beam crosses. "/" turns an eastward beam north, "\\" turns it south; a prism also lets it through."""
    row, _mirrors, prisms, _boats, _start = LENS_LEVELS[level]
    lit, seen, beams = set(), set(), [(row, -1, 0, 1)]
    while beams:
        r, c, dr, dc = beams.pop()
        r, c = r + dr, c + dc
        if not (0 <= r < LENS_SIZE and 0 <= c < LENS_SIZE) or (r, c, dr, dc) in seen:
            continue
        seen.add((r, c, dr, dc))
        square = r * LENS_SIZE + c
        lit.add(square)
        if square in tilt:
            turned = (-dc, -dr) if tilt[square] == "/" else (dc, dr)
            beams.append((r, c) + turned)
            if square in prisms:
                beams.append((r, c, dr, dc))
        else:
            beams.append((r, c, dr, dc))
    return lit


def lens_solved(level, tilt):
    return set(LENS_LEVELS[level][3]) <= lens_lit(level, tilt)


_lens = {"level": 0, "tilt": lens_start(0)}


def lens_body(state):
    level, tilt = _lens["level"], _lens["tilt"]
    row, _mirrors, prisms, boats, _start = LENS_LEVELS[level]
    lit = lens_lit(level, tilt)
    levels = "".join(button("lens", "level", ("\u2713 " if has_keep("lens", str(i)) else "") + str(i + 1), arg=i, pressed=i == level)
                     for i in range(len(LENS_LEVELS)))
    cells = []
    for square in range(LENS_SIZE * LENS_SIZE):
        r, c = divmod(square, LENS_SIZE)
        mark = " lens-cell--lit" if square in lit else ""
        where = f"Row {r + 1}, column {c + 1}"
        if square in tilt:
            kind = "prism" if square in prisms else "mirror"
            face = ("\u27cb" if tilt[square] == "/" else "\u27cd") + ("\u25c7" if square in prisms else "")
            cells.append(button("lens", "turn", face, arg=square, cls="secondary lens-cell" + mark,
                                title=f"{where}: {kind} tilted {'up' if tilt[square] == '/' else 'down'}{', beam on it' if square in lit else ''}. Turn it."))
        else:
            boat = "\u26f5" if square in boats else ""
            glow = ("\u2737" if square in boats else "\u00b7") if square in lit else ""
            cells.append(f'<span class="lens-cell{mark}" role="img" aria-label="{where}: {"boat" if boat else "water"}{", lit" if square in lit else ""}">{boat}{glow}</span>')
    done = lens_solved(level, tilt)
    status = "Every boat is in the light." if done else f"{len([b for b in boats if b in lit])} of {len(boats)} boats lit. The beam enters row {row + 1} from the left."
    return (f'<div class="hb-row" role="group" aria-label="Level">{levels}</div>'
            f'<div class="lens-board" role="group" aria-label="Lens board">{"".join(cells)}</div>'
            + note(status) + note("A mirror turns the beam. A prism (diamond) turns it and also lets it straight through.")
            + note(f"Lenses aimed: {len(keep_ids('lens'))} of {len(LENS_LEVELS)}."))


def lens_act(state, name, arg):
    if not arg.isdigit():
        return ""
    number = int(arg)
    if name == "level" and number < len(LENS_LEVELS):
        _lens.update(level=number, tilt=lens_start(number))
        return f"Level {number + 1}."
    if name != "turn" or number not in _lens["tilt"]:
        return ""
    _lens["tilt"][number] = "\\" if _lens["tilt"][number] == "/" else "/"
    if lens_solved(_lens["level"], _lens["tilt"]):
        keep_add("lens", str(_lens["level"]))
        return "Every boat is in the light."
    return "Turned."


section("lens", "puzzles", "Lighthouse lens", "Tap a mirror or prism to tilt it until the beam reaches every boat.", lens_body, lens_act)
