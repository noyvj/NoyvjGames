"""The hint ladder. Three rungs, all free, each opened only when you ask (the first button says "Would you like a suggestion?"):

  1 Nudge    which command to press next (the most useful probe), or that you already know enough
  2 Hint     one correct cable or part
  3 Answer   the whole wiring, drawn faint on the patch bays and listed, with a "Wire it for me" button

Each is worked out from the bench as it is now. Opening a Hint or Answer (or listening with the Stethoscope) means this go earns no few-probes tag;
a Nudge does not. Difficulty: Easy opens the nudge and the hint together; Hard has no answer."""

import rules
import solver


def rung_cap(difficulty):
    return 2 if difficulty == "hard" else 3


def next_rung(rung, difficulty):
    cap = rung_cap(difficulty)
    if rung >= cap:
        return None
    if difficulty == "easy" and rung == 0:
        return 2
    return rung + 1


def _place(robot, k):
    return "" if len(robot.bays) == 1 else " of patch bay %s" % rules.BAY_NAMES[k]


def _single_seen(robot, log, k):
    single, _groups = solver._observations(robot, log)
    return [(p, part, result) for p in range(robot.n) for part, result in single[k][p]]


def nudge_text(robot, attempt):
    known = solver.knowledge(robot, attempt.log)
    for k, bay in enumerate(robot.bays):
        if known[k]["known"]:
            continue
        choice = solver.best_probe(bay, _single_seen(robot, attempt.log, k))
        if choice is None:                                    # only twin presses left the doubt: press any command on an unsure port
            choice = (next(p for p in range(robot.n) if len(known[k]["ports"][p]["motions"]) > 1 or len(known[k]["ports"][p]["faults"]) > 1), None)
        port, part = choice
        socket = attempt.cables[k].index(port)
        if k == 0:
            text = "Press %s: its cable runs to port %d, which is not settled yet." % (robot.words[socket], port + 1)
        else:
            command = next((i for i in range(robot.n) if _socket_reached(robot, attempt, i) == socket), None)
            if command is None:
                return ("Settle the front half first: at the moment no press reaches port %d of patch bay B. Move a cable and try again."
                        % (port + 1))
            text = "Press %s: its signal ends up in port %d of patch bay B, which is not settled yet." % (robot.words[command], port + 1)
        if part and attempt.parts[k].get(port) != part:
            text += " Fit the %s into port %d%s first." % (rules.PART_NAMES[part], port + 1, _place(robot, k))
        return text
    return "Your probes already pin the whole wiring down. Read the probe log, then move the cables."


def _socket_reached(robot, attempt, i):
    steps = robot.path(attempt.cables, attempt.parts, i)
    if steps[0]["result"] is None:
        return None
    return robot.bays[0].socket_of(steps[0]["result"][0])


def fix_steps(robot, attempt, labels):
    """What still differs from the right wiring: [("cable", bay, socket, port) or ("part", bay, port, part)], cables first."""
    cables, parts = robot.fix()
    out = []
    for k in range(len(robot.bays)):
        out += [("cable", k, s, cables[k][s]) for s in range(robot.n) if attempt.cables[k][s] != cables[k][s]]
    for k in range(len(robot.bays)):
        out += [("part", k, p, part) for p, part in sorted(parts[k].items()) if attempt.parts[k].get(p) != part]
        out += [("part", k, p, "") for p in sorted(attempt.parts[k]) if p not in parts[k]]
    return out


def step_text(robot, step, labels):
    if step[0] == "cable":
        _kind, k, socket, port = step
        return "%s should run to port %d%s." % (labels[k][socket], port + 1, _place(robot, k))
    _kind, k, port, part = step
    if not part:
        return "Port %d%s should be empty." % (port + 1, _place(robot, k))
    return "Port %d%s needs the %s." % (port + 1, _place(robot, k), rules.PART_NAMES[part])


def answer_lines(robot, labels):
    cables, parts = robot.fix()
    lines = []
    for k in range(len(robot.bays)):
        lines += [step_text(robot, ("cable", k, s, cables[k][s]), labels) for s in range(robot.n)]
        lines += [step_text(robot, ("part", k, p, part), labels) for p, part in sorted(parts[k].items())]
    return lines


def view(robot, attempt, fixed_now, difficulty, labels):
    cap = rung_cap(difficulty)
    rung = max(0, min(attempt.rung, cap))
    out = {"rung": rung, "max": cap, "nudge": "", "hint": "", "answer": False, "answer_lines": [], "can_ask": rung < cap and not fixed_now,
           "difficulty": difficulty}
    if fixed_now or rung == 0:
        return out
    out["nudge"] = nudge_text(robot, attempt)
    if rung >= 2:
        steps = fix_steps(robot, attempt, labels)
        out["hint"] = step_text(robot, steps[0], labels) if steps else "Everything is in place: run the Test Rig."
    if rung >= 3:
        out["answer"] = True
        out["answer_lines"] = answer_lines(robot, labels)
    return out
