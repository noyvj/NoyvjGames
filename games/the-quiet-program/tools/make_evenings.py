#!/usr/bin/env python3
"""Draw the thirty Evenings from fixed seeds and write evenings_1.py to evenings_5.py.

A candidate is kept only when the solver delivers everything, its fewest-lines plan lies in the wanted range, and a plan made without reading
Wick's faults (or, with no fault, a plain shortest-road plan) does not already deliver everything. It overwrites hand edits.

    /usr/bin/python3 games/the-quiet-program/tools/make_evenings.py [--only 7]
"""

import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
sys.path.insert(0, str(GAME / "tools"))

import net  # noqa: E402
import plan  # noqa: E402
import solver  # noqa: E402
from words import WORDS  # noqa: E402

HOMES = ["hm", "sd", "ct", "pl", "yw", "br",
         "sd", "ql", "ts", "pl", "ml", "fw",
         "ct", "br", "ts", "os", "ql", "cb",
         "yw", "ml", "fw", "os", "hl", "cb",
         "lp", "cb", "hl", "lp", "fw", "hm"]

# nodes, messages, two-address messages, urgent messages, flickering lines, dead lines, hold, faults, fewest, most
SPECS = [
    (4, 1, 0, 0, 0, 0, 1, "", 2, 2), (4, 1, 0, 0, 0, 1, 1, "", 3, 3), (4, 2, 0, 0, 0, 0, 2, "", 4, 4),
    (5, 2, 0, 1, 0, 1, 1, "", 4, 5), (5, 3, 0, 1, 0, 1, 2, "", 6, 7), (5, 2, 0, 1, 0, 1, 2, "shy", 4, 6),

    (5, 2, 1, 0, 0, 0, 2, "", 5, 6), (6, 3, 0, 1, 0, 1, 2, "", 7, 8), (6, 2, 1, 1, 0, 1, 2, "shy", 5, 7),
    (7, 3, 0, 2, 0, 2, 2, "", 7, 9), (7, 3, 1, 1, 0, 2, 3, "shy", 7, 9), (7, 4, 1, 2, 0, 1, 3, "", 9, 11),

    (6, 2, 0, 1, 2, 0, 2, "", 5, 6), (6, 2, 0, 1, 3, 0, 2, "echo", 5, 7), (7, 3, 0, 1, 3, 1, 2, "echo", 7, 9),
    (8, 3, 1, 1, 3, 1, 2, "echo", 8, 10), (8, 3, 0, 1, 4, 1, 3, "echo shy", 8, 10), (9, 4, 0, 2, 4, 1, 3, "echo", 10, 13),

    (7, 2, 0, 1, 0, 1, 2, "forgets", 6, 8), (8, 3, 0, 1, 0, 1, 3, "forgets", 8, 10), (8, 3, 0, 1, 0, 1, 2, "ignores", 7, 10),
    (9, 3, 0, 1, 0, 1, 3, "forgets ignores", 9, 12), (10, 3, 1, 1, 0, 1, 3, "forgets shy", 9, 12), (11, 4, 0, 2, 0, 1, 3, "forgets ignores", 11, 15),

    (10, 3, 0, 1, 3, 1, 3, "forgets echo", 9, 12), (11, 3, 1, 1, 3, 1, 3, "echo ignores", 10, 13), (12, 4, 0, 2, 2, 2, 3, "ignores shy", 11, 14),
    (12, 4, 0, 1, 3, 1, 3, "forgets shy", 11, 15), (13, 4, 1, 1, 3, 1, 3, "forgets echo ignores", 12, 16), (14, 4, 1, 1, 4, 1, 3, "forgets echo ignores shy", 13, 18),
]


def neighbours(node):
    return [b if a == node else a for a, b in net.WIRING if node in (a, b)]


def connected(nodes, links):
    seen, edge = {nodes[0]}, [nodes[0]]
    while edge:
        n = edge.pop()
        for a, b in links:
            for x, y in ((a, b), (b, a)):
                if x == n and y not in seen:
                    seen.add(y)
                    edge.append(y)
    return len(seen) == len(nodes)


def draw(rng, number):
    n, k, twos, urgent, flaky, down, hold, faults, _lo, _hi = SPECS[number]
    nodes = [HOMES[number]]
    while len(nodes) < n:
        nodes.append(rng.choice(sorted({m for x in nodes for m in neighbours(x) if m not in nodes})))
    links = [(a, b) for a, b in net.WIRING if a in nodes and b in nodes]
    rng.shuffle(links)
    dead = []
    for link in links:
        if len(dead) < down and connected(nodes, [x for x in links if x != link and x not in dead]):
            dead.append(link)
    if len(dead) < down:
        return None
    alive = [x for x in links if x not in dead]
    if len(alive) < flaky:
        return None
    shaky = set(rng.sample(alive, flaky))
    kinds = [(a, b, "down" if (a, b) in dead else "flaky" if (a, b) in shaky else "open") for a, b in sorted(links, key=net.WIRING.index)]
    data = {"id": "c%de%d" % (number // 6 + 1, number % 6 + 1), "links": kinds, "hold": hold, "beats": 9, "faults": faults.split(), "msgs": [],
            "at": HOMES[number]}
    for i in range(k):
        data["msgs"].append({"id": "ABCD"[i], "from": rng.choice(nodes), "to": [], "text": ""})
    probe = plan.Evening(dict(data, msgs=[]))
    for i, msg in enumerate(data["msgs"]):
        least = 1 if number < 1 else 2
        far = [x for x in nodes if least <= probe.distance(msg["from"], x) <= 4]
        want = 2 if i < twos else 1
        if len(far) < want:
            return None
        msg["to"] = rng.sample(far, want)
    if "ignores" in data["faults"]:
        msg = data["msgs"][0]
        here, goal = msg["from"], msg["to"][0]
        path = []
        while here != goal:
            step = min(probe.near[here], key=lambda p: (probe.distance(p[0], goal), net.ORDER.index(p[0])))
            path.append(step[1])
            here = step[0]
        data["ignored"] = rng.choice(path)
    return data


def greedy(ev):
    """The plan a hurried player makes: each beat, move waiting messages along a shortest road, ignoring every fault."""
    state, said_lines = plan.start(ev), []
    while not plan.finished(ev, state):
        lines = []
        for mid, here in zip(ev.ids, state[0]):
            for goal in ev.msgs[mid]["to"]:
                if (mid, goal) in state[1]:
                    continue
                src = min(here, key=lambda p: ev.distance(p, goal))
                for dst, _link in sorted(ev.near[src], key=lambda p: (ev.distance(p[0], goal), net.ORDER.index(p[0]))):
                    if ev.distance(dst, goal) >= ev.distance(src, goal):
                        continue
                    token = "s:%s:%s>%s" % (mid, src, dst)
                    if not plan.refusal(ev, state, lines, token):
                        lines.append(token)
                        break
                break
        said_lines.append(lines)
        state, _events = plan.play(ev, state, lines)
    return plan.grade(ev, state), plan.lines_in(said_lines)


def careless(data, ev, par):
    """True when a plan that does not think about the faults (or the roads) does as well as the best one."""
    if set(data["faults"]) <= {"shy"}:
        grade, lines = greedy(ev)
        return grade == "delivered" and lines <= par
    plain = plan.Evening(dict(data, faults=[]))
    beats = solver.solve(plain, limit=6000)
    if beats is None:
        return False
    state = plan.start(ev)
    for lines in beats:
        said = []
        for token in lines:
            if not plan.refusal(ev, state, said, token):
                said.append(token)
        if plan.finished(ev, state):
            break
        state, _events = plan.play(ev, state, said)
    return plan.grade(ev, state) == "delivered"


def make(number):
    lo, hi = SPECS[number][8:10]
    urgent = SPECS[number][3]
    for attempt in range(4000):
        rng = random.Random(number * 100003 + attempt)
        data = draw(rng, number)
        if data is None:
            continue
        ev = plan.Evening(data)
        beats = solver.solve(ev, limit=6000)
        if beats is None or not lo <= plan.lines_in(beats) <= hi or len(beats) > 8:
            continue
        data["beats"] = max(3, len(beats) + 1)
        for msg in data["msgs"][::-1][:urgent]:
            for by in range(1 if number < 2 else 2, data["beats"]):
                msg["by"] = by
                if solver.solve(plan.Evening(data), limit=4000) is not None:
                    break
            else:
                msg.pop("by", None)
        ev = plan.Evening(data)
        beats = solver.solve(ev, limit=20000)
        if beats is None or not lo <= plan.lines_in(beats) <= hi:
            continue
        if number >= 3 and careless(data, ev, plan.lines_in(beats)):
            continue
        data["par"] = plan.lines_in(beats)
        data["ref"] = beats
        return data, attempt
    raise SystemExit("no Evening found for number %d" % (number + 1))


def emit(data):
    title, hello, thanks, texts = WORDS[int(data["id"][1]) * 6 - 6 + int(data["id"][3]) - 1]
    lines = ["    {", '        "id": "%s", "name": "%s", "at": "%s", "hold": %d, "beats": %d, "par": %d,' %
             (data["id"], title, data["at"], data["hold"], data["beats"], data["par"])]
    if data["faults"]:
        lines.append('        "faults": [%s],%s' % (", ".join('"%s"' % f for f in data["faults"]),
                                                    ' "ignored": "%s",' % data["ignored"] if "ignored" in data else ""))
    links = ['("%s", "%s", "%s")' % link for link in data["links"]]
    lines.append('        "links": [')
    for i in range(0, len(links), 5):
        lines.append("            %s," % ", ".join(links[i:i + 5]))
    lines.append("        ],")
    lines.append('        "msgs": [')
    for msg, text in zip(data["msgs"], texts):
        by = ', "by": %d' % msg["by"] if "by" in msg else ""
        lines.append('            {"id": "%s", "from": "%s", "to": [%s]%s, "text": "%s"},' %
                     (msg["id"], msg["from"], ", ".join('"%s"' % d for d in msg["to"]), by, text))
    lines.append("        ],")
    lines.append('        "hello": "%s",' % hello)
    lines.append('        "thanks": "%s",' % thanks)
    ref = ["[%s]" % ", ".join('"%s"' % t for t in beat) for beat in data["ref"]]
    lines.append('        "ref": [')
    for beat in ref:
        lines.append("            %s," % beat)
    lines.append("        ],")
    lines.append("    },")
    return "\n".join(lines)


def main():
    only = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == "--only" else None
    for chapter in range(5):
        blocks = []
        for i in range(6):
            number = chapter * 6 + i
            if only is not None and number + 1 != only:
                continue
            assert len(WORDS[number][3]) == SPECS[number][1], number
            data, attempt = make(number)
            print(data["id"], "par", data["par"], "beats", data["beats"], "after", attempt, "tries", flush=True)
            blocks.append(emit(data))
        if only is None:
            text = '"""Chapter %d of The Quiet Program: six Evenings (drawn by tools/make_evenings.py; hand edits are fine, tests re-prove them)."""\n\n' % (chapter + 1)
            (GAME / ("evenings_%d.py" % (chapter + 1))).write_text(text + "EVENINGS = [\n" + "\n".join(blocks) + "\n]\n", encoding="utf-8")


if __name__ == "__main__":
    main()
