"""Write levels.py. Each level is a small netlist; this places the parts and routes the wires (seeded, many tries, the tidiest kept), then checks it with
circuit.py. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from collections import deque
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import circuit  # noqa: E402

L, M, B = "lamp", "motor", "bell"


def dev(kind, name, a, b="-"):
    return (kind, name, a, b)


MP, BP, MD, BD, MH, BH, MW = "make-button", "break-button", "make-dark", "break-dark", "make-warm", "break-warm", "make-wet"

# (chapter title, blurb, [(id, name, reward, width, height, burnt, devices, contacts, note)])
CHAPTERS = [
    ("First light", "Join the battery to one part. A part works when one end reaches + and the other reaches -.", [
        ("a1", "Shed Lamp", "A shed lamp", 3, 3, 0, [dev(L, "Lamp", "+")], [], "Light the lamp. It should always shine."),
        ("a2", "Door Button", "A door light", 3, 3, 1, [dev(L, "Lamp", "a")], [(MP, "+", "a")], "The lamp shines only while the button is pressed."),
        ("a3", "Rain Bell", "A rain bell", 4, 3, 2, [dev(B, "Bell", "a")], [(MW, "+", "a")], "The bell rings only when it is wet."),
        ("a4", "Dusk Lamp", "A dusk lamp", 4, 3, 2, [dev(L, "Lamp", "a")], [(MD, "+", "a")], "The lamp shines only when it is dark."),
        ("a5", "Stove Fan", "A stove fan", 4, 4, 4, [dev(M, "Fan", "a")], [(MH, "+", "a")], "The fan runs forward only when it is warm."),
        ("a6", "Twin Lamps", "A pair of lamps", 4, 4, 5, [dev(L, "Left lamp", "+"), dev(L, "Right lamp", "+")], [], "Both lamps always shine. Two parts can share the same rails."),
    ]),
    ("Two at once", "Several parts on one board. They share the + and - rails, never one after another.", [
        ("b1", "Greeting", "A doorbell set", 4, 4, 2, [dev(L, "Lamp", "a"), dev(B, "Bell", "a")], [(MP, "+", "a")], "Pressing the button lights the lamp and rings the bell."),
        ("b2", "Night Porter", "A porter's desk", 4, 4, 3, [dev(L, "Lamp", "+"), dev(B, "Bell", "a")], [(MP, "+", "a")], "The lamp always shines; the bell rings while pressed."),
        ("b3", "Greenhouse", "A greenhouse box", 4, 4, 3, [dev(L, "Lamp", "a"), dev(M, "Fan", "b")], [(MD, "+", "a"), (MH, "+", "b")], "The lamp shines in the dark. The fan runs when warm."),
        ("b4", "Path Lights", "A string of path lights", 5, 4, 5, [dev(L, "Near lamp", "a"), dev(L, "Far lamp", "a"), dev(B, "Bell", "b")], [(MD, "+", "a"), (MP, "+", "b")], "Both lamps shine in the dark. The bell rings while pressed."),
        ("b5", "Weather Desk", "A weather desk", 5, 4, 3, [dev(M, "Fan", "a"), dev(B, "Bell", "b"), dev(L, "Lamp", "c")], [(MH, "+", "a"), (MP, "+", "b"), (MD, "+", "c")], "Fan when warm, bell when pressed, lamp when dark."),
        ("b6", "Sorting Signs", "A pair of signs", 5, 4, 7, [dev(L, "Red sign", "a"), dev(L, "Blue sign", "b")], [(MP, "+", "a"), (MD, "+", "b")], "The red sign follows the button, the blue sign the dark."),
    ]),
    ("Either and both", "Two contacts one after another mean both. Two contacts side by side mean either.", [
        ("c1", "Careful Light", "A careful light", 4, 3, 1, [dev(L, "Lamp", "b")], [(MP, "+", "a"), (MD, "a", "b")], "The lamp shines only when pressed AND dark."),
        ("c2", "Alarm Cord", "An alarm cord", 4, 4, 4, [dev(B, "Bell", "a")], [(MP, "+", "a"), (MW, "+", "a")], "The bell rings when pressed OR wet."),
        ("c3", "Guarded Fan", "A guarded fan", 4, 4, 4, [dev(M, "Fan", "b")], [(MH, "+", "a"), (MP, "a", "b")], "The fan runs only when warm AND pressed."),
        ("c4", "Way Home", "A way-home lamp", 4, 4, 4, [dev(L, "Lamp", "a")], [(MD, "+", "a"), (MP, "+", "a")], "The lamp shines when dark OR pressed."),
        ("c5", "Flood Watch", "A flood watch", 5, 4, 5, [dev(B, "Bell", "b")], [(MW, "+", "a"), (MD, "a", "b"), (MP, "a", "b")], "The bell rings when it is wet, and also dark or pressed."),
        ("c6", "Two Signs", "A two-stage sign", 5, 4, 4, [dev(L, "First lamp", "a"), dev(L, "Second lamp", "b")], [(MD, "+", "a"), (MP, "a", "b")], "The first lamp shines in the dark. The second needs dark AND the button."),
    ]),
    ("Break contacts", "A break contact is closed until its sensor comes on, then it opens.", [
        ("d1", "Quiet Button", "A hush button", 4, 3, 2, [dev(L, "Lamp", "a")], [(BP, "+", "a")], "The lamp shines until the button is pressed."),
        ("d2", "Day Sign", "A day sign", 4, 4, 5, [dev(L, "Sign", "a")], [(BD, "+", "a")], "The sign shines only when it is NOT dark."),
        ("d3", "Mute", "A mutable alarm", 4, 4, 3, [dev(B, "Bell", "b")], [(MW, "+", "a"), (BP, "a", "b")], "The bell rings when wet, unless the button is held."),
        ("d4", "Cool Porch", "A porch switch", 5, 4, 5, [dev(L, "Lamp", "b")], [(MD, "+", "a"), (BH, "a", "b")], "The lamp shines when dark and NOT warm."),
        ("d5", "Turn About", "A day-night box", 5, 4, 4, [dev(L, "Day lamp", "a"), dev(B, "Night bell", "b")], [(BD, "+", "a"), (MD, "+", "b")], "The lamp shines by day; the bell sounds in the dark."),
        ("d6", "Stairwell", "A two-way stair light", 5, 4, 1, [dev(L, "Lamp", "m")], [(MP, "+", "a"), (BD, "a", "m"), (BP, "+", "b"), (MD, "b", "m")], "The lamp shines when exactly one of pressed and dark is true."),
    ]),
    ("Turning things", "A motor turns forward when its marked end is on +, backward when it is on -.", [
        ("e1", "Winder", "A rewinding drum", 4, 3, 1, [dev(M, "Motor", "-", "a")], [(MP, "+", "a")], "The motor turns BACKWARD while pressed, and is still otherwise."),
        ("e2", "Pump", "A drain pump", 4, 4, 5, [dev(M, "Pump", "a"), dev(L, "Lamp", "a")], [(MW, "+", "a")], "When wet the pump turns forward and the lamp shows it."),
        ("e3", "Reverser", "A reversing drive", 5, 5, 3, [dev(M, "Motor", "x", "y")], [(BP, "+", "x"), (MP, "x", "-"), (MP, "+", "y"), (BP, "y", "-")], "Forward normally, backward while pressed."),
        ("e4", "Night Shutter", "A night shutter", 5, 5, 3, [dev(M, "Shutter", "x", "y")], [(MD, "+", "x"), (BD, "x", "-"), (BD, "+", "y"), (MD, "y", "-")], "The shutter turns forward in the dark and backward in the light."),
        ("e5", "Tug of War", "A balanced winch", 5, 5, 3, [dev(M, "Winch", "x", "y")], [(MD, "+", "x"), (BD, "x", "-"), (MH, "+", "y"), (BH, "y", "-")], "Forward when only dark, backward when only warm, still when both or neither."),
        ("e6", "Gatekeeper", "A gatekeeper", 5, 5, 2, [dev(M, "Gate", "x", "y"), dev(L, "Lamp", "a")], [(MP, "+", "x"), (BP, "x", "-"), (BP, "+", "y"), (MP, "y", "-"), (MD, "+", "a")], "The gate goes forward while pressed, backward otherwise. The lamp shines in the dark."),
    ]),
]


def adjacent(p, w, h):
    r, c = p
    for q in ((r, c + 1), (r + 1, c), (r, c - 1), (r - 1, c)):
        if 0 <= q[0] < h and 0 <= q[1] < w:
            yield q


def name_of(p, q):
    (r, c), (s, d) = sorted((p, q))
    return "h-%d-%d" % (r, c) if r == s else "v-%d-%d" % (r, c)


def fixed_places(rng, w, h, comps):
    """The battery on the bottom row and the gadgets higher up, none sharing a peg."""
    owner, placed, used = {}, [], set()
    for number, (_tag, a, b) in enumerate(comps):
        options = []
        for edge in circuit.edges(w, h):
            p, q = circuit.pins(edge)
            if p in owner or q in owner or (number == 0 and not (p[0] == q[0] == h - 1)) or (number and max(p[0], q[0]) > max(h - 3, 1)):
                continue
            options.append(edge)
        if not options:
            return None
        edge = rng.choice(options)
        p, q = circuit.pins(edge)
        mark = rng.randrange(2)
        owner[(p, q)[mark]], owner[(p, q)[1 - mark]] = a, b
        used.add(edge)
        placed.append((edge, mark))
    return owner, placed, used


def attempt(rng, w, h, fixed, contacts):
    """Place the contacts and route the wires around the fixed parts. Returns (placements, wires) or None."""
    all_edges = circuit.edges(w, h)
    owner, placed, used = dict(fixed[0]), list(fixed[1]), set(fixed[2])
    for _tag, a, b in contacts:
        options = []
        for edge in all_edges:
            if edge in used:
                continue
            p, q = circuit.pins(edge)
            for first, second, mark in ((p, q, 0), (q, p, 1)):
                if owner.get(first, a) == a and owner.get(second, b) == b:
                    close = sum(1 for pin, net in ((first, a), (second, b)) for o, n in owner.items() if n == net and abs(o[0] - pin[0]) + abs(o[1] - pin[1]) <= 1)
                    options.append((close + rng.random() * 2.5, edge, first, second, mark))
        if not options:
            return None
        options.sort(reverse=True)
        _, edge, first, second, mark = options[rng.randrange(min(len(options), 10))]
        owner[first], owner[second] = a, b
        used.add(edge)
        placed.append((edge, mark))
    nets = {}
    for p, net in owner.items():
        nets.setdefault(net, []).append(p)
    order = sorted(nets)
    rng.shuffle(order)
    wires = []
    for net in order:
        pts = sorted(nets[net])
        rng.shuffle(pts)
        tree, left = {pts[0]}, set(pts[1:])
        while left:
            queue, came = deque(tree), {p: None for p in tree}
            found = None
            while queue and not found:
                p = queue.popleft()
                steps = list(adjacent(p, w, h))
                rng.shuffle(steps)
                for q in steps:
                    if q in came or owner.get(q, net) != net or name_of(p, q) in used:
                        continue
                    came[q] = p
                    if q in left:
                        found = q
                        break
                    queue.append(q)
            if not found:
                return None
            q = found
            while came[q] is not None:
                edge = name_of(q, came[q])
                wires.append(edge)
                used.add(edge)
                owner[q] = net
                tree.add(q)
                left.discard(q)
                q = came[q]
    return placed, wires


def build(seed, w, h, burnt, devices, contacts, tries):
    rng = random.Random(seed)
    heads = [("battery", "+", "-")] + [(d, d[2], d[3]) for d in devices]
    best = None
    for _ in range(200):
        fixed = fixed_places(rng, w, h, heads)
        if not fixed:
            continue
        found = None
        for _ in range(tries // 4):
            got = attempt(rng, w, h, fixed, contacts)
            if got and (found is None or len(got[1]) < len(found[1])):
                found = got
        if found and len(found[1]) >= (2 if seed >= 1000 else 1) + min(len(devices), 2) - 1:
            best = found
            break
    if best is None:
        raise SystemExit("no layout for seed %s" % seed)
    placed, wires = best
    sensors = sorted({circuit.contact(c[0])[1] for c in contacts}, key=list(circuit.SENSORS).index)
    level = {"w": w, "h": h, "battery": {"edge": placed[0][0], "plus": placed[0][1]}, "sensors": sensors, "devices": []}
    for (kind, label, _a, _b), (edge, mark) in zip(devices, placed[1:]):
        level["devices"].append({"kind": kind, "name": label, "edge": edge, "mark": mark})
    solution = {edge: "wire" for edge in wires}
    for (part, _a, _b), (edge, _mark) in zip(contacts, placed[1 + len(devices):]):
        solution[edge] = part
    # the wanted behaviour is that of the plan, then checked against what the netlist says it should be
    for i, device in enumerate(level["devices"]):
        device["want"] = [circuit.evaluate(level, solution, on)[1][i] for on in circuit.combos(sensors)]
    for on in circuit.combos(sensors):
        assert not circuit.evaluate(level, solution, on)[0], seed
    wanted = netlist_states(devices, contacts, sensors)
    assert [d["want"] for d in level["devices"]] == wanted, (seed, wanted, [d["want"] for d in level["devices"]])
    fixed = {level["battery"]["edge"]} | {d["edge"] for d in level["devices"]} | set(solution)
    spare = [e for e in circuit.edges(w, h) if e not in fixed]
    level["blocked"] = sorted(rng.sample(spare, min(burnt, len(spare))))
    level["tray"] = {}
    for part in solution.values():
        level["tray"][part] = level["tray"].get(part, 0) + 1
    level["tray"]["wire"] = level["tray"].get("wire", 0) + 2
    level["solution"] = dict(sorted(solution.items()))
    assert circuit.meets(level, solution)
    return level


def netlist_states(devices, contacts, sensors):
    """What the parts should do, worked out from the netlist alone."""
    out = [[] for _ in devices]
    for on in circuit.combos(sensors):
        nets = {}

        def find(x):
            while nets.setdefault(x, x) != x:
                x = nets[x]
            return x

        for part, a, b in contacts:
            if circuit.closed(part, on):
                nets[find(a)] = find(b)
        plus, minus = find("+"), find("-")
        assert plus != minus
        for i, (kind, _label, a, b) in enumerate(devices):
            x, y = find(a), find(b)
            if x == plus and y == minus:
                out[i].append("fwd" if kind == "motor" else "on")
            elif x == minus and y == plus:
                out[i].append("back" if kind == "motor" else "on")
            else:
                out[i].append("off")
    return out


def main():
    out = ['"""Circuit Bench\'s boards. Generated by tools/make_levels.py: do not edit by hand. "solution" is the bench plan (a working layout)."""', "", "CHAPTERS = ["]
    for number, (title, blurb, rows) in enumerate(CHAPTERS):
        out.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for n, (lid, name, reward, w, h, burnt, devices, contacts, note) in enumerate(rows):
            level = build(1000 * number + n + 7, w, h, burnt, devices, contacts, 16000)
            print(lid, len(level["solution"]), file=sys.stderr)
            level = dict({"id": lid, "name": name, "reward": reward, "note": note}, **level)
            out.append("        " + repr(level) + ",")
        out.append("    ]},")
    out.append("]")
    (GAME / "levels.py").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
