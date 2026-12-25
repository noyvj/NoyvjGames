#!/usr/bin/env python3
"""Draw the walks for every story in stories.py and write cases_1.py .. cases_6.py. Fixed seeds: the same stories give the same files.

    /usr/bin/python3 games/night-cameras/tools/make_cases.py            write the files
    /usr/bin/python3 games/night-cameras/tools/make_cases.py c3n2       redraw one case and print it (writes nothing)

A drawn case is kept only if the solver finds exactly one story with all eight cameras, the smallest set of cameras that settles it is big enough for
its chapter, and without any camera several stories still fit. Editing a case by hand is fine: tests/test_cases.py proves every case again."""

import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
sys.path.insert(0, str(GAME / "tools"))

import areas  # noqa: E402
import cast  # noqa: E402
import solver  # noqa: E402
from stories import STORIES  # noqa: E402
from world import FRAMES, Case  # noqa: E402

LEAST_CAMERAS = (1, 2, 2, 2, 2, 2)   # by chapter
MOST_CAMERAS = 5
KEEP = 25            # candidates to choose between
TRIES = 6000


def walk(case_data, who, rng, pins):
    """A walk of 12 rooms for `who` obeying habits and bans and passing through the pins {frame: room}, or None."""
    near = areas.neighbours(case_data["area"])
    banned = set(areas.AREAS[case_data["area"]]["bans"].get(who, ()))
    habit = cast.PEOPLE[who]["habit"]
    rooms = [r for r in areas.AREAS[case_data["area"]]["rooms"] if r not in banned]
    for _ in range(600):
        path = [rng.choice(rooms)]
        stayed = 2
        for t in range(1, FRAMES):
            here = path[-1]
            moves = [n for n in near[here] if n not in banned]
            if habit == "lingers":
                step = here if stayed < 2 or rng.random() < 0.45 or not moves else rng.choice(moves)
            elif habit == "rolls":
                if not moves:
                    break
                step = rng.choice(moves)
            else:
                step = here if rng.random() < 0.3 or not moves else rng.choice(moves)
            stayed = stayed + 1 if step == here else 1
            path.append(step)
        if len(path) == FRAMES and all(path[t - 1] == room for t, room in pins.items()):
            return path
    return None


def draw(index, rng):
    chapter = index // 6
    name, area_id, report, walkers, happenings, extra = STORIES[index]
    spec = areas.AREAS[area_id]
    if len(happenings) == 2:
        k1 = rng.randint(3, 7)
        ks = (k1, rng.randint(k1 + 2, 11))
    else:
        ks = (rng.randint(4, 10),)
    data = {"id": "c%dn%d" % (chapter + 1, index % 6 + 1), "name": name, "area": area_id, "report": report,
            "events": [{"obj": o, "by": by, "k": k, "why": why, "remark": remark}
                       for (o, by, why, remark), k in zip(happenings, ks)]}
    if extra.get("link"):
        data["link"] = extra["link"]
    if extra.get("draught"):
        data["draught"] = True
    data["paths"] = {}
    for who in walkers:
        pins = {e["k"]: spec["objects"][e["obj"]][0] for e in data["events"] if e["by"] == who}
        path = walk(data, who, rng, pins)
        if path is None:
            return None
        data["paths"][who] = path
    rooms = [spec["objects"][e["obj"]][0] for e in data["events"]]
    near = areas.neighbours(area_id)
    filming = [n for n, (_name, sees, _shows) in enumerate(spec["cameras"], 1) if set(sees) & set(rooms)]
    if chapter in (1, 2, 3, 5):
        # nobody is ever filmed doing it: a camera that could see the spot only shows the thing
        data["blind"] = list(filming)
    if chapter == 3:
        # a blind corner: one more camera beside the spot is blind too
        beside = [n for n, (_name, sees, _shows) in enumerate(spec["cameras"], 1) if set(sees) & set(near[rooms[0]]) and n not in filming]
        if beside:
            data["blind"] = sorted(data["blind"] + [rng.choice(beside)])
    if chapter >= 3 and rng.random() < (0.5 if chapter == 3 else 0.35):
        other = [w for w in walkers if w != happenings[0][1]]
        data["unknown"] = [rng.choice(other)] if other else []
    if chapter == 4:
        close = [rooms[0]] + near[rooms[0]]
        beside = [n for n, (_name, sees, shows) in enumerate(spec["cameras"], 1)
                  if n not in filming and (set(sees) & set(close) or happenings[0][0] in shows)]
        data["down"] = {}
        for n in filming:
            first = max(2, ks[0] - rng.randint(0, 1))
            data["down"][str(n)] = list(range(first, min(FRAMES, max(ks[0], first + rng.randint(1, 2))) + 1))
        for n in rng.sample(beside, min(len(beside), rng.choice((1, 1, 2)))):
            first = max(2, ks[0] - rng.randint(0, 2))
            data["down"][str(n)] = list(range(first, min(FRAMES, first + rng.randint(2, 4))))
    return data


def judge(chapter, data):
    """A score for a drawn case, or None when it is not good enough. Fills in data["key"]."""
    case = Case(data)
    if not solver.settles(case, tuple(range(1, 9))):
        return None
    blank = solver.stories(case, ())
    causes = {story[0][0] for story in blank}
    if len(blank) < 4 or len(causes) < 2:
        return None
    if chapter > 0:
        for i, event in enumerate(case.events):
            if event["by"] != "draught" and case.camera_on(case.event_room(i), event["k"], range(1, 9)):
                return None   # somebody would be filmed doing it
    key = solver.fewest_cameras(case)
    if key is None or not LEAST_CAMERAS[chapter] <= len(key) <= MOST_CAMERAS:
        return None
    if chapter == 4 and not any(abs(t - e["k"]) <= 1 for n in key for t in case.camera(n)["down"] for e in case.events):
        return None   # the drop-out has to matter: a camera you need is out around the moment
    data["key"] = list(key)
    return len(key) * 10 + min(len(blank), 30) / 10.0 + len(causes)


def make(index):
    chapter = index // 6
    rng = random.Random("night-cameras-%d" % index)
    best, found = None, 0
    for _ in range(TRIES):
        data = draw(index, rng)
        if data is None:
            continue
        score = judge(chapter, data)
        if score is None:
            continue
        found += 1
        if best is None or score > best[0]:
            best = (score, data)
        if found >= KEEP:
            break
    if best is None:
        raise SystemExit("no case found for story %d (%s)" % (index, STORIES[index][0]))
    return best[1]


def quote(value):
    """Python source for a value, double-quoted strings, long lines broken at dictionary level."""
    if isinstance(value, str):
        return '"%s"' % value.replace("\\", "\\\\").replace('"', '\\"')
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, (list, tuple)):
        return "[%s]" % ", ".join(quote(v) for v in value)
    return "{%s}" % ", ".join("%s: %s" % (quote(k), quote(v)) for k, v in value.items())


ORDER = ("id", "name", "area", "report", "draught", "link", "unknown", "blind", "down", "key", "paths", "events")


def source(chapter, cases):
    out = ['"""Night Cameras -- chapter %d. Written by tools/make_cases.py from tools/stories.py; see world.py for the fields."""' % (chapter + 1),
           "", "CASES = ("]
    for data in cases:
        out.append("    {")
        for key in ORDER:
            if not data.get(key):
                continue
            if key == "paths":
                out.append('     "paths": {')
                for who, path in data[key].items():
                    out.append("         %s: %s," % (quote(who), quote(path)))
                out.append("     },")
            elif key == "events":
                out.append('     "events": [')
                for event in data[key]:
                    out.append("         {%s," % ", ".join("%s: %s" % (quote(f), quote(event[f])) for f in ("obj", "by", "k")))
                    out.append("          %s: %s," % (quote("why"), quote(event["why"])))
                    out.append("          %s: %s}," % (quote("remark"), quote(event["remark"])))
                out.append("     ],")
            else:
                out.append("     %s: %s," % (quote(key), quote(data[key])))
        out.append("    },")
    out.append(")")
    return "\n".join(out) + "\n"


def main():
    if len(sys.argv) > 1:
        want = sys.argv[1]
        index = (int(want[1]) - 1) * 6 + int(want[3]) - 1
        print(source(index // 6, [make(index)]))
        return
    for chapter in range(6):
        cases = []
        for n in range(6):
            cases.append(make(chapter * 6 + n))
            data = cases[-1]
            print(data["id"], data["name"], "cameras", data["key"])
        (GAME / ("cases_%d.py" % (chapter + 1))).write_text(source(chapter, cases), encoding="utf-8")


if __name__ == "__main__":
    main()
