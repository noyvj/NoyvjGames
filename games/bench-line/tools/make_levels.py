"""Write levels.py: seeded products (jobs, what they need first, stations on offer), kept only when the cheapest belt is not the obvious one. The cheapest
belt is worked out by trying every way of filling the stations. Run from the game folder: python3 tools/make_levels.py."""

import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import balance  # noqa: E402

JOBS = {
    "shape": ["Cut the frame", "Bend the shell", "Drill the eye holes", "Shape the fingers", "Press the plates", "Trim the tread"],
    "join": ["Rivet the joint", "Bolt the hip", "Set the lens", "Fit the springs", "Pin the wrist", "Seat the bearing"],
    "wire": ["Wire the motor", "Solder the board", "Run the sensor lead", "Crimp the plug", "Wind the coil"],
    "check": ["Test the grip", "Check the balance", "Tune the eye", "Inspect the seams"],
}
SKILLS = ["shape", "join", "wire", "check"]


def k(kid, name, skills, capacity, cost):
    return {"id": kid, "name": name, "skills": skills, "capacity": capacity, "cost": cost}


# (title, blurb, kinds, belt length, links, [(id, name, reward, jobs)])
CHAPTERS = [
    ("One good bench", "Every station is the same bench. Fill each one as full as you can.",
     [k("bench", "Bench", SKILLS, 6, 4)], 8, 0.12,
     [("a1", "Thumb", "A robot thumb", 4), ("a2", "Finger", "A robot finger", 5), ("a3", "Palm", "A robot palm", 5),
      ("a4", "Wrist", "A robot wrist", 6), ("a5", "Forearm", "A robot forearm", 6), ("a6", "Elbow", "A robot elbow", 7)]),
    ("Order on the belt", "Some jobs need others first. A job can only be done after them on the belt, or with them on one station.",
     [k("bench", "Bench", SKILLS, 7, 4), k("long", "Long bench", SKILLS, 11, 7)], 8, 0.3,
     [("b1", "Shoulder", "A robot shoulder", 6), ("b2", "Toe", "A robot toe", 6), ("b3", "Ankle", "A robot ankle", 7),
      ("b4", "Shin", "A robot shin", 7), ("b5", "Knee", "A robot knee", 8), ("b6", "Thigh", "A robot thigh", 8)]),
    ("The right tool", "Each station only does its own kind of work.",
     [k("press", "Press", ["shape"], 8, 3), k("arm", "Rivet arm", ["join"], 7, 4), k("post", "Solder post", ["wire"], 6, 4), k("table", "Gauge table", ["check"], 5, 2),
      k("bench", "Bench", SKILLS, 6, 7)], 8, 0.22,
     [("c1", "Ear", "A robot ear", 6), ("c2", "Eye", "A robot eye", 6), ("c3", "Voice", "A robot voice box", 7),
      ("c4", "Head", "A robot head", 8), ("c5", "Neck", "A robot neck", 8), ("c6", "Hip", "A robot hip", 9)]),
    ("The price list", "Twin stations cost more but do two kinds of work. Which is cheaper here?",
     [k("press", "Press", ["shape"], 6, 3), k("twin", "Twin arm", ["shape", "join"], 8, 6), k("post", "Solder post", ["wire"], 6, 4),
      k("mind", "Wiring table", ["wire", "check"], 8, 6), k("table", "Gauge table", ["check"], 4, 2), k("arm", "Rivet arm", ["join"], 5, 3)], 8, 0.22,
     [("d1", "Chest", "A robot chest", 7), ("d2", "Back", "A robot back", 7), ("d3", "Power pack", "A power pack", 8),
      ("d4", "Left arm", "A whole left arm", 8), ("d5", "Right arm", "A whole right arm", 9), ("d6", "Waist", "A robot waist", 9)]),
    ("Short belt", "The belt is short. Big dear stations may be the only way to fit.",
     [k("press", "Press", ["shape"], 7, 3), k("twin", "Twin arm", ["shape", "join"], 10, 7), k("mind", "Wiring table", ["wire", "check"], 9, 7),
      k("post", "Solder post", ["wire"], 6, 4), k("arm", "Rivet arm", ["join"], 6, 4), k("cell", "Master cell", SKILLS, 14, 12)], 4, 0.18,
     [("e1", "Left leg", "A whole left leg", 8), ("e2", "Right leg", "A whole right leg", 9), ("e3", "Sense head", "A sensing head", 9),
      ("e4", "Body", "A robot body", 10), ("e5", "Heart", "A robot heart", 10), ("e6", "First helper", "The first walking helper", 10)]),
]


def greedy_cost(level):
    """The obvious belt: jobs in the order given, each on the current station if it fits, else a new cheapest station that can take it."""
    order, done = [], set()
    while len(order) < len(level["jobs"]):
        for j in level["jobs"]:
            if j["id"] not in done and all(x in done for x in level["after"].get(j["id"], [])):
                order.append(j)
                done.add(j["id"])
                break
    belt = []
    for j in order:
        if belt:
            s = belt[-1]
            station = balance.kind(level, s["kind"])
            if j["skill"] in station["skills"] and balance.load(level, s) + j["work"] <= station["capacity"]:
                s["jobs"].append(j["id"])
                continue
        options = [x for x in level["kinds"] if j["skill"] in x["skills"] and x["capacity"] >= j["work"]]
        belt.append({"kind": min(options, key=lambda x: (x["cost"], -x["capacity"]))["id"], "jobs": [j["id"]]})
    return balance.cost(level, belt) if len(belt) <= level["belt"] else 10 ** 6


def make(seed, kinds, belt, links, count):
    rng = random.Random(seed)
    for _ in range(4000):
        skills = sorted((rng.choice(SKILLS) for _ in range(count)), key=lambda s: SKILLS.index(s) + rng.random() * 2.2)
        pool = {s: rng.sample(JOBS[s], len(JOBS[s])) for s in SKILLS}
        if any(skills.count(s) > len(pool[s]) for s in SKILLS):
            continue
        jobs = [{"id": "j%d" % i, "name": pool[s].pop(), "skill": s, "work": rng.randint(1, 4)} for i, s in enumerate(skills)]
        after = {}
        for i in range(1, count):
            need = [jobs[x]["id"] for x in range(i) if rng.random() < links]
            if need:
                after[jobs[i]["id"]] = need[-2:]
        offered = kinds
        if len(kinds) > 1:
            offered = [x for x in kinds if len(x["skills"]) == 4 or any(j["skill"] in x["skills"] for j in jobs)]
        level = {"jobs": jobs, "after": after, "kinds": offered, "belt": belt}
        best = balance.cheapest(level)
        if best is None or len(best) < 2 or len(best) > 5:
            continue
        gap = greedy_cost(level) - balance.cost(level, best)
        if count >= 5 and gap <= 0:
            continue
        level["solution"] = best
        return level
    raise SystemExit("no product for seed %s" % seed)


def main():
    out = ['"""Robot Line\'s products. Generated by tools/make_levels.py: do not edit by hand. "solution" is a cheapest belt."""', "", "CHAPTERS = ["]
    for number, (title, blurb, kinds, belt, links, rows) in enumerate(CHAPTERS):
        out.append('    {"title": %r, "blurb": %r, "levels": [' % (title, blurb))
        for n, (lid, name, reward, count) in enumerate(rows):
            level = make(100 * (number + 1) + n, kinds, belt, links, count)
            print(lid, balance.cost(level, level["solution"]), len(level["solution"]), file=sys.stderr)
            note = "Make the %s: every job on a station, at the lowest cost. The belt holds %d stations." % (name.lower(), level["belt"])
            out.append("        %r," % dict({"id": lid, "name": name, "reward": reward, "note": note}, **level))
        out.append("    ]},")
    out.append("]")
    (GAME / "levels.py").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
