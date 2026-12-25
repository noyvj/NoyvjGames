"""Puzzle shed, part 4: the tidal turbine gears (R4-PI-30). Put gears on pegs so the tide wheel turns the turbine.
Two gears mesh when their centres are exactly the two sizes apart; closer than that and they jam."""

from tide_keep import button, has_keep, keep_add, keep_ids, note, section

# (tide wheel (x, y, size), turbine (x, y, size), peg positions, gears in the box of size 1, 2 and 3, turbine turns clockwise)
GEAR_LEVELS = (
    ((0, 0, 3), (5, 5, 3), ((3, 1), (0, 5)), (1, 1, 0), True),
    ((0, 3, 1), (7, 0, 1), ((6, 2), (4, 0), (0, 0)), (1, 2, 0), False),
    ((0, 2, 1), (10, 0, 3), ((3, 2), (2, 0), (0, 0), (4, 0)), (1, 1, 1), False),
    ((0, 0, 2), (7, 6, 1), ((4, 6), (0, 4), (3, 3), (3, 0), (7, 3)), (1, 3, 0), True),
    ((0, 5, 2), (8, 3, 2), ((5, 0), (6, 2), (8, 0), (6, 4), (5, 3), (0, 0)), (1, 1, 2), True),
    ((0, 0, 3), (12, 9, 2), ((0, 5), (5, 7), (3, 9), (0, 9), (7, 9), (4, 1)), (1, 3, 1), False),
)


def gear_check(level, placed):
    """(solved, sentence) for a tuple of peg sizes, 0 meaning empty."""
    drive, turbine, pegs, _box, clockwise = GEAR_LEVELS[level]
    gears = [drive] + [(x, y, size) for (x, y), size in zip(pegs, placed) if size] + [turbine]
    links = [[] for _ in gears]
    for i, a in enumerate(gears):
        for j in range(i + 1, len(gears)):
            b = gears[j]
            gap = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
            reach = (a[2] + b[2]) ** 2
            if gap < reach:
                return False, "Two gears overlap and jam."
            if gap == reach:
                links[i].append(j)
                links[j].append(i)
    spin, queue = {0: 1}, [0]
    while queue:
        i = queue.pop()
        for j in links[i]:
            if j not in spin:
                spin[j] = -spin[i]
                queue.append(j)
            elif spin[j] == spin[i]:
                return False, "The gears lock: a loop is trying to turn both ways."
    last = len(gears) - 1
    if last not in spin:
        return False, "The turbine is not turning yet."
    if (spin[last] == 1) != clockwise:
        return False, "The turbine turns the wrong way. Add or remove one gear in the train."
    return True, "The turbine spins the right way. The lights come on."


_gears = {"level": 0, "placed": [0] * len(GEAR_LEVELS[0][2])}


def gear_svg(level, placed):
    drive, turbine, pegs, _box, _cw = GEAR_LEVELS[level]
    xs = [drive[0], turbine[0]] + [p[0] for p in pegs]
    ys = [drive[1], turbine[1]] + [p[1] for p in pegs]
    u = 20
    left, top = min(xs) - 3.5, min(ys) - 3.5
    width, height = (max(xs) - min(xs) + 7) * u, (max(ys) - min(ys) + 7) * u

    def at(x, y):
        return (x - left) * u, (y - top) * u

    def cog(x, y, size, label, kind):
        cx, cy = at(x, y)
        return (f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{size * u - 3}" class="cog {kind}"/>'
                f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{size * u}" fill="none" stroke="currentColor" stroke-width="3" stroke-dasharray="4 4"/>'
                f'<text x="{cx:.0f}" y="{cy + 5:.0f}" text-anchor="middle" font-size="14" fill="currentColor">{label}</text>')

    parts = [cog(*drive, "Tide", "cog--drive"), cog(*turbine, "Turbine", "cog--turbine")]
    for i, ((x, y), size) in enumerate(zip(pegs, placed)):
        letter = "ABCDEFGH"[i]
        if size:
            parts.append(cog(x, y, size, f"{letter}:{size}", "cog--peg"))
        else:
            cx, cy = at(x, y)
            parts.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="7" fill="none" stroke="currentColor"/>'
                         f'<text x="{cx:.0f}" y="{cy - 10:.0f}" text-anchor="middle" font-size="13" fill="currentColor">{letter}</text>')
    return (f'<svg viewBox="0 0 {width:.0f} {height:.0f}" class="gear-board" role="img" '
            f'aria-label="Gear board: a tide wheel, a turbine and {len(pegs)} pegs">{"".join(parts)}</svg>')


def gear_body(state):
    level, placed = _gears["level"], _gears["placed"]
    drive, turbine, pegs, box, clockwise = GEAR_LEVELS[level]
    levels = "".join(button("gears", "level", ("\u2713 " if has_keep("gears", str(i)) else "") + str(i + 1), arg=i, pressed=i == level)
                     for i in range(len(GEAR_LEVELS)))
    spare = [box[s - 1] - placed.count(s) for s in (1, 2, 3)]
    buttons = "".join(
        button("gears", "peg", f"Peg {'ABCDEFGH'[i]}: {'size ' + str(size) if size else 'empty'}", arg=i,
               title=f"Peg {'ABCDEFGH'[i]}, column {pegs[i][0]}, row {pegs[i][1]}: {'size ' + str(size) if size else 'empty'}. Change its gear.")
        for i, size in enumerate(placed))
    _ok, words = gear_check(level, placed)
    goal = (f"The tide wheel (size {drive[2]}, column {drive[0]}, row {drive[1]}) turns clockwise. Make the turbine "
            f"(size {turbine[2]}, column {turbine[0]}, row {turbine[1]}) turn {'clockwise' if clockwise else 'anticlockwise'}.")
    return (f'<div class="hb-row" role="group" aria-label="Level">{levels}</div>' + note(goal)
            + gear_svg(level, placed)
            + note(f"In the box: {spare[0]} small (1), {spare[1]} middle (2), {spare[2]} large (3).")
            + f'<div class="hb-row">{buttons}</div>' + note(words)
            + f'<div class="hb-row">{button("gears", "clear", "Take every gear off")}</div>'
            + note(f"Turbines turned: {len(keep_ids('gears'))} of {len(GEAR_LEVELS)}."))


def gear_act(state, name, arg):
    level = _gears["level"]
    if name == "level" and arg.isdigit() and int(arg) < len(GEAR_LEVELS):
        _gears.update(level=int(arg), placed=[0] * len(GEAR_LEVELS[int(arg)][2]))
        return f"Level {int(arg) + 1}."
    if name == "clear":
        _gears["placed"] = [0] * len(GEAR_LEVELS[level][2])
        return "Gears taken off."
    if name != "peg" or not arg.isdigit() or int(arg) >= len(_gears["placed"]):
        return ""
    peg = int(arg)
    box, placed = GEAR_LEVELS[level][3], _gears["placed"]
    current = placed[peg]
    for step in range(1, 5):  # the next size that is still in the box, then empty
        size = (current + step) % 4
        if size == 0 or box[size - 1] - placed.count(size) > 0:
            placed[peg] = size
            break
    solved, words = gear_check(level, placed)
    if solved:
        keep_add("gears", str(level))
    return words


section("gears", "puzzles", "Tidal turbine gears", "Choose gears for the pegs so the tide wheel drives the turbine. Gears touch exactly or not at all.", gear_body, gear_act)
