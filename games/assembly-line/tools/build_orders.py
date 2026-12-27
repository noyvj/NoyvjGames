#!/usr/bin/env python3
"""Solve every order and write orders.py. Run from anywhere: python3 games/assembly-line/tools/build_orders.py

A floor map is drawn with: . floor, # pillar, D loading dock, > < ^ v a feeder sending that way (their raw stock is listed in reading order).
Do not renumber or reshape an order that players may have designs for: saved designs that no longer fit are dropped."""

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import line  # noqa: E402
import solver  # noqa: E402

ARROWS = {"^": 0, ">": 1, "v": 2, "<": 3}
BASE = ["belt", "long", "thrower"]


def m(*ops):
    """The small and bench machine for each operation."""
    return [t for op in ops for t in (op, "bench-" + op)]


def order(name, target, rows, raws, tools):
    return {"name": name, "target": target, "rows": rows, "raws": raws, "tools": tools}


CHAPTERS = (
    ("First belts", "One feeder, one machine. Lead the part to the dock and work it on the way.", (
        order("Toy plank", "plank", [">....D", "......", "......"], ["block"], ["belt"] + m("saw")),
        order("Wooden peg", "peg", [">.....", "......", "......", ".....D"], ["block"], ["belt"] + m("lathe")),
        order("Tin cup", "cup", [">.....D", ".......", "......."], ["sheet"], BASE + m("press")),
        order("Tin tube", "tube", ["..D...", "..#...", "......", "..^..."], ["sheet"], BASE + m("roll")),
        order("Spring", "spring", [">....#.", ".....#.", ".....#D", "......."], ["wire"], BASE + m("wind")),
        order("Sail", "sail", ["v.....", "......", "....##", ".D...."], ["cloth"], BASE + m("shear")),
    )),
    ("Two machines", "Two jobs in the right order: a part must be shaped before it can be shaped again.", (
        order("Wheel", "wheel", [">.....", "......", "......", ".....D"], ["block"], BASE + m("saw", "lathe") + ["combo-saw-lathe"]),
        order("Frame", "frame", [">.....D", ".......", "......."], ["block"], BASE + m("saw", "drill") + ["combo-saw-drill"]),
        order("Bell", "bell", ["v.....", "......", "......", ".....D"], ["sheet"], BASE + m("press", "drill") + ["combo-press-drill"]),
        order("Whistle", "whistle", [">....", ".....", "..#..", ".....", "....D"], ["sheet"], BASE + m("roll", "drill") + ["combo-roll-drill"]),
        order("Curtain ring", "ring", ["D......", ".......", "...#...", ".....<."], ["sheet"], BASE + m("roll", "saw") + ["combo-roll-saw"]),
        order("Red peg", "peg.red", [">....D.", ".......", "......."], ["block"], BASE + m("lathe", "red") + ["combo-lathe-red"]),
    )),
    ("Paint shop", "Shapes and colours. A paint works on anything, before or after the other machines.", (
        order("Blue wheel", "wheel.blue", [">.....", "......", "......", "D....."], ["block"],
              BASE + m("saw", "lathe", "blue") + ["combo-saw-lathe"]),
        order("Yellow bell", "bell.yellow", ["v.....", "......", "...#..", "......", ".....D"], ["sheet"],
              BASE + m("press", "drill", "yellow") + ["combo-press-drill", "combo-press-yellow"]),
        order("Blue sail", "sail.blue", ["....D", ".....", ".....", ">...."], ["cloth"], BASE + m("shear", "blue") + ["combo-shear-blue"]),
        order("Red whistle", "whistle.red", [">......", ".......", ".......", "......D"], ["sheet"],
              BASE + m("roll", "drill", "red") + ["combo-roll-drill"]),
        order("Red spring", "spring.red", ["...v...", "..#....", "...#...", "D......"], ["wire"], BASE + m("wind", "red")),
        order("Yellow frame", "frame.yellow", [">.....", ".##...", "......", "....#D"], ["block"],
              BASE + m("saw", "drill", "yellow") + ["combo-saw-drill"]),
    )),
    ("Two feeders", "Two parts, one toy. Both lines meet at a joiner, which takes them from its back or sides.", (
        order("Spinning top", "top", [">.....", "......", ">....D"], ["block", "block"], BASE + ["joiner"] + m("saw", "lathe")),
        order("Sail boat", "boat", [">.....", "......", "......", ">....D"], ["block", "cloth"], BASE + ["joiner"] + m("saw", "shear")),
        order("Drum", "drum", [">.....", ".....D", "......", ">....."], ["sheet", "cloth"], BASE + ["joiner"] + m("press")),
        order("Rattle", "rattle", ["v....v", "......", "......", "..D..."], ["sheet", "block"], BASE + ["joiner"] + m("press", "lathe")),
        order("Bouncing jack", "jack", [">.....", "......", "......", ">.....", ".....D"], ["wire", "block"],
              BASE + ["joiner"] + m("wind", "lathe")),
        order("Rocket", "rocket", [">......", ".......", ".......", ">.....D"], ["sheet", "sheet"], BASE + ["joiner"] + m("roll", "shear")),
    )),
    ("Crowded floor", "Pillars in the way. A thrower can toss a part clean over one.", (
        order("Red top", "top.red", [">..#..", "......", "...#..", ">....D"], ["block", "block"],
              BASE + ["joiner"] + m("saw", "lathe", "red") + ["combo-saw-lathe", "combo-lathe-red"]),
        order("Cart", "cart", ["v.....v", "...#...", ".......", ".#...#.", "...D..."], ["block", "block"],
              BASE + ["joiner"] + m("saw", "lathe", "drill") + ["combo-saw-lathe", "combo-saw-drill"]),
        order("Kite", "kite", [">..#...", "...#...", ".......", "......D", ">..#..."], ["block", "cloth"],
              BASE + ["joiner"] + m("saw", "drill", "shear") + ["combo-saw-drill"]),
        order("Blue sail boat", "boat.blue", ["v......", ".......", "..##...", ".......", "^.....D"], ["block", "cloth"],
              BASE + ["joiner"] + m("saw", "shear", "blue") + ["combo-shear-blue"]),
        order("Yellow drum", "drum.yellow", [">....#.", ".......", ".##....", ".......", ">.....D"], ["sheet", "cloth"],
              BASE + ["joiner"] + m("press", "yellow") + ["combo-press-yellow"]),
        order("Wind chime", "chime", [">..#..<", ".......", ".#...#.", ".......", "...D..."], ["block", "sheet"],
              BASE + ["joiner"] + m("saw", "drill", "press") + ["combo-saw-drill", "combo-press-drill"]),
    )),
    ("Grand toys", "Three feeders and two joiners. Build one toy, then join it to the last part.", (
        order("Paddle steamer", "steamer", [">.....", "......", ">.....", "......", ">....D"], ["block", "cloth", "block"],
              BASE + ["joiner"] + m("saw", "shear", "lathe") + ["combo-saw-lathe"]),
        order("Drummer", "drummer", [">.....", "......", ">.....", ".....D", ">....."], ["sheet", "cloth", "block"],
              BASE + ["joiner"] + m("press", "lathe")),
        order("Jack-in-a-cup", "popup", [">.....", "......", ">.....", "......", ">....D"], ["wire", "block", "sheet"],
              BASE + ["joiner"] + m("wind", "lathe", "press")),
        order("Land yacht", "yacht", [">.....", "......", ">.....", "......", ">....D"], ["block", "block", "cloth"],
              BASE + ["joiner"] + m("saw", "drill", "lathe", "shear") + ["combo-saw-drill", "combo-saw-lathe"]),
        order("Comet car", "comet", [">.....", "......", ">.....", "......", ">....D"], ["sheet", "sheet", "block"],
              BASE + ["joiner"] + m("roll", "shear", "saw", "lathe") + ["combo-saw-lathe"]),
        order("Yellow jack-in-a-cup", "popup.yellow", ["v..v..v", ".......", ".......", ".......", "...D..."], ["wire", "block", "sheet"],
              BASE + ["joiner"] + m("wind", "lathe", "press", "yellow") + ["combo-press-yellow"]),
    )),
)


def floor_of(rows, raws):
    w, h = len(rows[0]), len(rows)
    assert all(len(r) == w for r in rows), rows
    feeders, pillars, dock = [], [], None
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            cell = y * w + x
            if ch in ARROWS:
                feeders.append((cell, ARROWS[ch], raws[len(feeders)]))
            elif ch == "#":
                pillars.append(cell)
            elif ch == "D":
                dock = cell
    assert len(feeders) == len(raws) and dock is not None, rows
    return {"w": w, "h": h, "feeders": feeders, "dock": dock, "pillars": set(pillars)}


HEADER = '''"""Generated by tools/build_orders.py: do not edit. The orders, their floors, the medal targets and one reference design for each target."""

ORDERS = (
'''


def main(only=None):
    out = [HEADER]
    chapters = []
    for c, (title, blurb, orders) in enumerate(CHAPTERS, 1):
        chapters.append((title, blurb))
        for i, spec in enumerate(orders, 1):
            oid = "o%d-%d" % (c, i)
            if only and oid not in only:
                continue
            floor = floor_of(spec["rows"], spec["raws"])
            targets, refs = [], []
            for k, metric in enumerate(solver.METRICS):
                start = time.time()
                layout, nodes = solver.solve(floor, spec["tools"], spec["target"], metric)
                assert layout is not None, (oid, spec["name"], "cannot be made")
                result = line.run(floor, layout, spec["target"])
                assert result["ok"], (oid, metric, result["why"])
                targets.append(line.figures(layout)[k])
                refs.append(line.encode(layout))
                print("%s %-22s %-6s %3d  %8d nodes %6.1fs  %s" % (oid, spec["name"], metric, targets[-1], nodes, time.time() - start,
                                                                  line.figures(layout)), flush=True)
            out.append("    {\"id\": %r, \"name\": %r, \"target\": %r,\n     \"w\": %d, \"h\": %d, \"dock\": %d, \"pillars\": %r,\n"
                       "     \"feeders\": %r,\n     \"tools\": %r,\n     \"targets\": %r, \"refs\": %r},\n" % (
                           oid, spec["name"], spec["target"], floor["w"], floor["h"], floor["dock"], tuple(sorted(floor["pillars"])),
                           tuple(floor["feeders"]), tuple(spec["tools"]), tuple(targets), tuple(refs)))
    out.append(")\n\nCHAPTERS = (\n" + "".join("    (%r,\n     %r),\n" % c for c in chapters) + ")\n")
    if not only:
        (HERE.parent / "orders.py").write_text("".join(out), encoding="utf-8")
        print("wrote orders.py")


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
