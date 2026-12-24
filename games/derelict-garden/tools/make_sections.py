"""Dev tool: how the 12 boards in sections_1.py .. sections_3.py were made.

    python3 games/derelict-garden/tools/make_sections.py [section number ...]     rebuild them (prints and rewrites the data files)

For each section: set the plants down one at a time, adding a fixture only when a need is not met yet, then turn spare floor into hull until
tools/place.py counts at most 12 full-bloom layouts. Every board it writes is proved again by the tests. The seeds are fixed, so a rerun gives the
same boards; change a plan below (or the plants' needs) and rerun."""

import random
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
GAME_DIR = TOOLS.parent
for path in (str(GAME_DIR), str(TOOLS)):
    if path not in sys.path:
        sys.path.insert(0, path)

import place  # noqa: E402
import plants  # noqa: E402
import rules  # noqa: E402

NEEDS_OF = place.NEEDS_OF

# (name, size, plants, spare empty beds for pots, starting hull squares, file)
PLAN = (
    ("Seedling Bay", 4, "mint thyme carrot basil", 0, 2, 1),
    ("Galley Beds", 4, "lettuce spinach marigold parsley sunflower", 0, 0, 1),
    ("Stern Planter", 5, "rosemary chives pea tomato calendula", 0, 3, 1),
    ("Shaded Walk", 5, "sage dill rocket watercress kale radish", 0, 2, 1),
    ("Porthole Garden", 5, "coriander lemonbalm zinnia pansy tomato nasturtium", 2, 1, 2),
    ("Orchard Locker", 5, "oregano chard cucumber chamomile pea thyme onion", 2, 1, 2),
    ("Spice Gallery", 6, "tarragon pakchoi pepper cornflower strawberry lavender bean", 2, 4, 2),
    ("Long Trough", 6, "mustard potato cosmos basil marigold lettuce mint sunflower", 0, 4, 2),
    ("Hull Greenhouse", 6, "verdigris_bell hull_moss lamp_lily rivet_clover drift_fern spinach chives radish rosemary", 0, 3, 3),
    ("Observation Deck", 7, "porthole_poppy coil_vine static_thistle ballast_bulb airlock_orchid hull_moss lamp_lily carrot dill parsley", 2, 7, 3),
    ("Signal Atrium", 7, "copper_cress gyro_daisy bulkhead_ivy signal_reed tidewater_cap drift_fern basil kale thyme cosmos pansy", 2, 6, 3),
    ("Heart of the Ship", 7, "quiet_tulip gasket_rose nebula_nettle keel_blossom moss_lantern mint tomato sage chard zinnia cucumber verdigris_bell",
     2, 6, 3),
)


def happy(board, placed, lit, growing, cell, needs):
    return rules.needs_met(board, placed, needs, cell, lit, growing)


def unbroken(board, placed, growing):
    """No shade plant is lit and nothing that wants space is crowded."""
    lit = rules.lit_cells(board, placed)
    for cell, pid in growing.items():
        needs = NEEDS_OF[pid]
        if "D" in needs and cell in lit:
            return False
        space = tuple(n for n in needs if n.startswith("Y:"))
        if space and not all(rules.needs_met(board, placed, space, cell, lit, growing)):
            return False
    return True


def attempt(rng, size, names, spare, hull_count):
    """One random board whose stored layout brings everything to bloom, or None. Plants are set down one at a time; a fixture is added only when
    a need is not already met by what is there."""
    cells = list(range(size * size))
    hull = set(rng.sample(cells, hull_count))
    board = {"size": size, "hull": hull, "beds": {}, "plots": set(), "pots": (), "plants": (), "kit": {}}
    placed, growing = {}, {}
    wanted = {n[2:] for pid in names for n in NEEDS_OF[pid] if n.startswith("N:")}
    order = sorted(names, key=lambda pid: (pid not in wanted, any(n.startswith("Y:") for n in NEEDS_OF[pid]), -len(NEEDS_OF[pid]), rng.random()))
    for pid in order:
        needs = NEEDS_OF[pid]
        free = [c for c in cells if c not in hull and c not in placed and c not in growing]
        lit = rules.lit_cells(board, placed)
        scored = []
        for cell in free:
            trial = dict(growing)
            trial[cell] = pid
            if not unbroken(board, placed, trial):
                continue
            if any(n.startswith("N:") and not rules.needs_met(board, placed, (n,), cell, lit, trial)[0] for n in needs):
                continue
            scored.append((sum(rules.needs_met(board, placed, needs, cell, lit, trial)) + rng.random() * 1.4, cell))
        scored.sort(reverse=True)
        for _score, cell in scored[:12]:
            trial = dict(growing)
            trial[cell] = pid
            added = {}
            for need in needs:
                if need[0] in "NY":
                    continue
                now = dict(placed, **{})
                now.update(added)
                if rules.needs_met(board, now, (need,), cell, rules.lit_cells(board, now), trial)[0]:
                    continue
                kind = rules.NEED_FIXTURE[need]
                spots = []
                for spot in cells:
                    if spot in hull or spot in now or spot in trial:
                        continue
                    more = dict(now)
                    more[spot] = kind
                    if rules.needs_met(board, more, (need,), cell, rules.lit_cells(board, more), trial)[0] and unbroken(board, more, trial):
                        spots.append(spot)
                if not spots:
                    added = None
                    break
                added[rng.choice(spots)] = kind
            if added is None:
                continue
            placed.update(added)
            growing = trial
            break
        else:
            return None

    beds = {c: pid for c, pid in growing.items() if not plants.is_pot(pid)}
    pots = tuple(pid for pid in names if plants.is_pot(pid))
    plots = {c for c, pid in growing.items() if plants.is_pot(pid)}
    kit = {}
    for item in placed.values():
        kit[item] = kit.get(item, 0) + 1
    for c, pid in growing.items():
        if plants.is_pot(pid):
            placed[c] = rules.pot_item(pid)
    rest = [c for c in cells if c not in hull and c not in placed and c not in beds]
    if len(rest) < spare:
        return None
    plots |= set(rng.sample(rest, spare))
    ordered = tuple(beds[c] for c in sorted(beds)) + pots
    board.update(beds=beds, plots=plots, pots=pots, plants=ordered, answer=placed, kit=dict(sorted(kit.items())))
    if not rules.is_full_bloom(rules.judge(board, placed, NEEDS_OF)):
        return None
    for cell, item in placed.items():               # every fixture has to matter
        if item.startswith("pot:"):
            continue
        without = {c: i for c, i in placed.items() if c != cell}
        if rules.is_full_bloom(rules.judge(board, without, NEEDS_OF)):
            return None
    return board


def tighten(rng, board):
    """Turn spare floor into hull until there are at most 12 layouts. Returns the number of layouts, or None."""
    size = board["size"]
    for _ in range(size * size):
        found = place.solve(board, limit=40)
        if board["answer"] not in found and len(found) < 40:
            return None
        if len(found) <= 12:
            floor = [c for c in range(size * size) if c not in board["hull"] and c not in board["beds"] and c not in board["plots"]]
            fixtures = sum(board["kit"].values())
            return len(found) if len(floor) >= fixtures + max(3, fixtures // 2) else None
        used = {}
        for layout in found:
            for cell in layout:
                if cell not in board["answer"]:
                    used[cell] = used.get(cell, 0) + 1
        ranked = sorted(used, key=lambda c: (-used[c], rng.random()))
        for cell in ranked:
            if cell in board["plots"]:
                continue
            board["hull"].add(cell)
            if rules.is_full_bloom(rules.judge(board, board["answer"], NEEDS_OF)):
                break
            board["hull"].discard(cell)
        else:
            return None
    return None


def build(number):
    name, size, names, spare, hull_count, _file = PLAN[number - 1]
    names = names.split()
    rng = random.Random(7000 + number)
    most = max(5, int(len(names) * 0.95) + 1)
    for tries in range(1, 40000):
        board = attempt(rng, size, names, spare, hull_count)
        if board is None or sum(board["kit"].values()) > most:
            continue
        count = tighten(rng, board)
        if count:
            board.update(number=number, name=name)
            print("section %d: %d layouts after %d tries, hull %d, kit %s" % (number, count, tries, len(board["hull"]), board["kit"]))
            return board
    raise SystemExit("section %d: no board found" % number)


def rows_of(board):
    """The board as text rows: . floor, # hull, + empty bed for a pot, a..z fixed beds in reading order."""
    size = board["size"]
    letters = {cell: "abcdefghijklmnopqrstuvwxyz"[i] for i, cell in enumerate(sorted(board["beds"]))}
    return ["".join("#" if r * size + c in board["hull"] else "+" if r * size + c in board["plots"] else letters.get(r * size + c, ".")
                    for c in range(size)) for r in range(size)]


def entry(board):
    answer = {}
    for cell, item in sorted(board["answer"].items()):
        answer.setdefault(item, []).append(cell)
    beds = [board["beds"][c] for c in sorted(board["beds"])]
    lines = ["    {", '        "number": %d, "name": "%s",' % (board["number"], board["name"]),
             '        "rows": (%s),' % ", ".join('"%s"' % r for r in rows_of(board)),
             '        "beds": "%s",' % " ".join(beds),
             '        "pots": "%s",' % " ".join(board["pots"]),
             '        "kit": {%s},' % ", ".join('"%s": %d' % kv for kv in board["kit"].items()),
             '        "answer": {%s},' % ", ".join('"%s": %s' % (k, tuple(v) if len(v) > 1 else "(%d,)" % v[0]) for k, v in answer.items()),
             "    },"]
    return "\n".join(lines)


def main(argv):
    wanted = [int(a) for a in argv] or list(range(1, len(PLAN) + 1))
    built = {n: build(n) for n in wanted}
    if len(built) != len(PLAN):
        for n in wanted:
            print(entry(built[n]))
        return
    for part in (1, 2, 3):
        chosen = [built[n] for n in wanted if PLAN[n - 1][5] == part]
        text = ('"""Derelict Garden -- boards %d to %d. Written by tools/make_sections.py; proved by tools/place.py in tests/test_sections.py."""\n\n'
                "SECTIONS = (\n%s\n)\n" % (chosen[0]["number"], chosen[-1]["number"], "\n".join(entry(b) for b in chosen)))
        (GAME_DIR / ("sections_%d.py" % part)).write_text(text, encoding="utf-8")
        print("wrote sections_%d.py" % part)


if __name__ == "__main__":
    main(sys.argv[1:])
