"""Turns the shop into the one dict the page draws. Every word on screen that describes a motion comes from here."""

import render
import render_bay
import robots
import rules

MOTOR_NOUNS = {"wave": "arm", "turn": "body", "tilt": "head", "step": "foot", "wink": "eye", "flap": "antenna"}


def socket_labels(robot, k):
    """The front half's sockets carry the owner's words; a chain's back half is fed by the front half's motions."""
    if k == 0:
        return list(robot.words)
    return ["when the %s moves" % MOTOR_NOUNS[rules.split(m)[0]] for m in robot.bays[0].wanted]


def wanted_text(robot, i):
    motions = robot.wanted_for(i)
    if len(motions) == 1:
        return rules.motion_words(motions[0])
    return "front half %s, then back half %s" % (rules.motion_words(motions[0]), rules.motion_words(motions[1]))


def got_text(robot, steps):
    bits = []
    for s in steps:
        r = s["result"]
        text = "does nothing" if r is None else rules.motion_words(*r)
        bits.append(text if len(robot.bays) == 1 else "%s half %s" % ("front" if s["bay"] == 0 else "back", text))
    return ", then ".join(bits)


def entry_text(robot, entry):
    """One printed line of the probe log."""
    words = " + ".join(robot.words[c] for c in entry["c"])
    rows = []
    for row in entry["r"]:
        steps = [{"bay": k, "port": port, "result": robot.bays[k].signal(port, part or None)} for k, (port, part) in enumerate(row)]
        where = " then ".join("port %d%s" % (s["port"] + 1, "" if len(row) == 1 else " (%s)" % rules.BAY_NAMES[s["bay"]]) for s in steps)
        rows.append((where, got_text(robot, steps)))
    if len(rows) == 1:
        return "%s (%s): %s." % (words, rows[0][0], rows[0][1])
    return "%s together: %s; %s (the robot does both at once, so which port made which is not shown)." % (words, rows[0][1], rows[1][1])


def bin_view(robot, attempt):
    fitted = {}
    for bay in attempt.parts:
        for part in bay.values():
            fitted[part] = fitted.get(part, 0) + 1
    return [{"part": part, "name": rules.PART_NAMES[part], "count": n, "free": n - fitted.get(part, 0),
             "fixes": rules.FAULT_WORDS[next(f for f, p in rules.PART_FOR.items() if p == part)]} for part, n in sorted(robot.bin().items())]


def figures(shop, poses, mood):
    robot = shop.robot
    out = []
    for k in range(len(robot.bays)):
        pose = poses[k] if k < len(poses) else []
        moved = ", ".join(rules.motion_words(m, t) for m, t in pose) or "standing still"
        half = "" if len(robot.bays) == 1 else (" front half" if k == 0 else " back half")
        label = "%s%s: %s. Lamp: %s." % (robot.name, half, moved, mood)
        out.append({"svg": render.robot_svg((robot.hue + 40 * k) % 360, (robot.shape + k) % 4, pose, label),
                    "caption": ("" if len(robot.bays) == 1 else ("Front half: " if k == 0 else "Back half: ")) + moved.capitalize() + "."})
    return out


def robot_view(shop):
    robot, attempt = shop.robot, shop.attempt
    k = robots.SHELF_OF[robot.id]
    shelf = robots.SHELVES[k]
    bays = []
    for i, _bay in enumerate(robot.bays):
        labels = socket_labels(robot, i)
        title = "%s patch bay" % robot.name if len(robot.bays) == 1 else "%s patch bay %s (%s half)" % (robot.name, rules.BAY_NAMES[i], "front" if i == 0 else "back")
        bays.append({"name": "Patch bay" if len(robot.bays) == 1 else "Patch bay %s: %s half" % (rules.BAY_NAMES[i], "front" if i == 0 else "back"),
                     "labels": labels, "cables": list(attempt.cables[i]), "parts": [attempt.parts[i].get(p, "") for p in range(robot.n)],
                     "svg": render_bay.bay_svg(i, labels, attempt.cables[i], attempt.parts[i], title)})
    number = [r.id for r in shelf["robots"]].index(robot.id) + 1
    return {
        "id": robot.id, "name": robot.name, "shelf": k + 1, "shelf_name": shelf["name"], "shelf_new": shelf["new"], "number": number,
        "of": len(shelf["robots"]), "story": robot.story, "caption": robot.caption, "chain": robot.chain, "n": robot.n,
        "words": list(robot.words), "wanted": [{"word": w, "text": wanted_text(robot, i)} for i, w in enumerate(robot.words)],
        "bays": bays, "bin": bin_view(robot, attempt), "fixed": robot.id in shop.fixed, "tag": robot.id in shop.tags, "par": robot.par,
        "probes": attempt.probes, "rewires": attempt.rewires, "fails": attempt.fails, "helped": attempt.helped, "can_restart": not attempt.pristine(),
        "log": [entry_text(robot, e) for e in attempt.log], "next": robots.next_robot(shop.fixed, robot.id),
    }


def shelves_view(shop):
    out = []
    for k, shelf in enumerate(robots.SHELVES):
        open_now = robots.shelf_open(shop.fixed, k)
        before = robots.SHELVES[k - 1]["name"] if k else ""
        out.append({"number": k + 1, "name": shelf["name"], "blurb": shelf["blurb"], "open": open_now,
                    "need": "" if open_now else "Opens when %d of the %s are fixed (%d so far)." % (
                        robots.OPEN_AFTER, before, robots.shelf_fixed(shop.fixed, k - 1)),
                    "fixed": robots.shelf_fixed(shop.fixed, k),
                    "robots": [{"id": r.id, "name": r.name, "fixed": r.id in shop.fixed, "tag": r.id in shop.tags,
                                "current": r.id == shop.current, "open": open_now} for r in shelf["robots"]]})
    return out


def totals(shop):
    return {"robots": len(robots.ALL_ROBOTS), "fixed": len(shop.fixed), "tags": len(shop.tags), "clean": len(shop.clean)}


def build(shop, message, ok, extra):
    robot = robot_view(shop)
    last = extra.get("last")
    if last:
        poses, mood, lines = last["poses"], last["mood"], last["lines"]
    else:
        poses, lines = [], []
        mood = "content" if robot["fixed"] else "waiting"
    robot["figures"] = figures(shop, poses, mood)
    robot["mood"] = mood
    return {"ok": ok, "message": message, "robot": robot, "shelves": shelves_view(shop), "totals": totals(shop), "tally": dict(shop.tally),
            "last": lines, "test": extra.get("test"), "verdict": extra.get("verdict")}
