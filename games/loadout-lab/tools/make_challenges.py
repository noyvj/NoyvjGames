"""Dev tool: draw the 40 challenges and write challenges_1.py .. challenges_5.py.

    /usr/bin/python3 games/loadout-lab/tools/make_challenges.py

The name, bench, headline stat and brief of every challenge are written here by hand. The requirements are found by a seeded search so that each one
passes the rules in `tools/enumerate.py`. Running it again gives the same files; it overwrites hand edits."""

import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import calc  # noqa: E402
import parts  # noqa: E402
import proofs  # noqa: E402

# (bench, headline, name, brief)
PLAN = (
    (("plain", "haul", "Crate Run", "Stores want one cart that shifts crates to an exact load."),
     ("plain", "speed", "Corridor Lap", "The courier rover has a time card to match."),
     ("cold", "power", "Lamp Post", "The yard lamps need a steady supply from a small rover."),
     ("warm", "haul", "Tea Trolley", "A warm lab, a full urn and a floor that must not be scratched."),
     ("windy", "speed", "Paper Kite", "A test drone for the wind tunnel. Numbers first, style second."),
     ("charged", "power", "Spark Check", "The charged floor is switched on. The meter expects a particular reading."),
     ("ramp", "speed", "Short Ramp", "Up the ramp at a measured pace."),
     ("yard", "haul", "Gate Delivery", "The loading yard scales are fussy today.")),
    (("plain", "haul", "Warm Load", "Haul the samples without cooking them."),
     ("boiler", "speed", "Boiler Round", "The boiler house wants a runner. It is already warm in there."),
     ("warm", "speed", "Summer Courier", "Fast post on a hot day."),
     ("mud", "haul", "Bog Sled", "Drag the gear through the mud pit."),
     ("mist", "power", "Mist Meter", "A sensor rover for the ion mist."),
     ("door", "haul", "Narrow Door", "The store room door was built for small robots."),
     ("shade", "power", "Cellar Watch", "No sun down here. Keep the watcher powered and cool."),
     ("night", "power", "Night Porter", "The night shift runs on what it brings with it.")),
    (("sprung", "speed", "Spring Fair", "Something is bouncing in Bay Three. Make it useful."),
     ("deck", "haul", "Deck Hand", "The steel deck likes some parts very much."),
     ("sunroom", "power", "Sun Bench", "All that light should be good for something."),
     ("ice", "haul", "Ice Fetch", "Bring the cores out of the ice bay."),
     ("static", "speed", "Static Dash", "The floor crackles. The lab wants speed all the same."),
     ("depot", "speed", "Depot Sprint", "The depot has a queue and one very patient foreman."),
     ("forge", "power", "Forge Heart", "The forge needs a mule that brings its own power."),
     ("cable", "speed", "Slack Line", "Somebody left the springs slack.")),
    (("plain", "haul", "Ore Haul", "Turn dead weight into useful work."),
     ("hum", "power", "Humming Wall", "The wall hums. The meter wants power from it."),
     ("crates", "haul", "Crate Tax", "Crates cost extra today. There are other ways to carry."),
     ("draught", "power", "Dry Draught", "A dry wind and a rover that winds itself up."),
     ("headwind", "speed", "Headwind", "Forward, against the fan."),
     ("soft", "haul", "Soft Floor", "Heavy feet sink here."),
     ("gale", "speed", "Side Gale", "Keep the drone moving while the gale pushes sideways."),
     ("overcast", "power", "Grey Skylight", "The clouds are in for the week.")),
    (("plain", "power", "Field Kit", "One rover, the whole rig book: every dial matters."),
     ("damper", "power", "Damper Trial", "A full report on the new ion damper."),
     ("thin", "haul", "Thin Ice", "Across the thin ice with the lab's best china."),
     ("dim", "power", "Dim Lab", "Half the lights are out. Specify everything."),
     ("slack", "speed", "Loose Ends", "The last drone on the list has loose springs and tight rules."),
     ("feather", "haul", "Feather Lift", "Light parts, serious load."),
     ("rust", "speed", "Rust Corner", "The old corner of the lab, where magnets sulk."),
     ("boiler", "power", "Final Audit", "Quarry Lab's full audit. Every number is checked.")),
)

# Extra wishes for particular slots, so every achievement has somewhere to happen: a cap on Mass low enough for the Light Load one, and two Heat 0 rigs.
LIGHT_SLOT = (3, 3)             # must keep a passing build of Mass 5 or less
FORCE = {LIGHT_SLOT: (("mass", "max", 6),), (1, 3): (("heat", "eq", 0),), (2, 7): (("heat", "eq", 0),)}
LOW = ("heat", "mass")          # stats a challenge caps; the others it asks for at least


def requirements(rng, chapter, rig, head, target, forced):
    """A list of requirements built around one target build."""
    stats = calc.table(rig)[target]
    reqs = []
    if chapter == 1:
        reqs.append((head, "eq", stats[head]))
    else:
        reqs.append((head, "min", max(stats[head] - rng.choice((0, 0, 1, 2)), 1)))
    reqs.extend(forced)
    others = [s for s in parts.STATS if s != head and s not in [f[0] for f in forced]]
    rng.shuffle(others)
    if chapter == 5:
        want = 4
    elif chapter in (1, 3):
        want = 2 - len(forced) if forced else rng.choice((1, 2))
    else:
        want = 2
        if chapter == 2 and "heat" in others:
            others.remove("heat")
            others.insert(0, "heat")
    for s in others[:max(want, 0)]:
        slack = rng.choice((0, 1, 2, 3))
        if s in LOW:
            reqs.append((s, "max", max(stats[s] + slack, 0)))
        elif chapter == 1 and rng.random() < 0.3:
            reqs.append((s, "eq", stats[s]))
        else:
            reqs.append((s, "min", max(stats[s] - slack, 1)))
    order = {s: n for n, s in enumerate(parts.STATS)}
    return tuple(sorted(reqs, key=lambda r: (r[0] != head, order[r[0]])))


def draw(chapter, slot, rig, head, used):
    rng = random.Random("loadout-%d-%d" % (chapter, slot))
    top, leaders = calc.best(rig, head)
    assert len(leaders) == 1, (rig, head, leaders)
    codes = [c for c, s in calc.table(rig).items() if 0.2 * top <= s[head] <= top / 1.8]
    low, high = (3, 40) if chapter == 1 else ((2, 14) if chapter == 5 else (3, 24))
    best = None
    if (chapter, slot) == LIGHT_SLOT:
        codes = [c for c, s in calc.table(rig).items() if s["mass"] <= 5 and s[head] * 9 <= top * 5]
    for attempt in range(12000):
        target = rng.choice(codes)
        reqs = requirements(rng, chapter, rig, head, target, FORCE.get((chapter, slot), ()))
        passes = calc.passing(rig, reqs)
        if not low <= len(passes) <= high:
            continue
        if proofs.problems(chapter, rig, head, reqs, passes):
            continue
        if reqs in used or target not in passes:
            continue
        # Prefer challenges whose passes are spread over many parts (more to find), then higher targets.
        score = (len({(i, c[i]) for c in passes for i in range(4)}), calc.table(rig)[target][head])
        if best is None or score > best[0]:
            best = (score, reqs, passes)
        if attempt > 1200 and best is not None:
            break
    assert best is not None, "no challenge for %d-%d %s %s" % (chapter, slot, rig, head)
    return best[1], best[2]


def main():
    used = set()
    for chapter, rows in enumerate(PLAN, 1):
        lines = ['"""Loadout Lab -- chapter %d challenges. Written by tools/make_challenges.py; checked by tests/test_challenges.py."""' % chapter, "",
                 "CHALLENGES = ("]
        for slot, (rig, head, name, brief) in enumerate(rows, 1):
            reqs, passes = draw(chapter, slot, rig, head, used)
            used.add(reqs)
            _top, leaders = calc.best(rig, head)
            par = min(calc.table(rig)[c]["mass"] for c in passes)
            fields = ['"id": "c%dw%d"' % (chapter, slot), '"name": "%s"' % name, '"rig": "%s"' % rig, '"head": "%s"' % head]
            lines.append("    {" + ", ".join(fields) + ",")
            lines.append('     "brief": "%s",' % brief)
            lines.append('     "req": (%s,),' % ", ".join('("%s", "%s", %d)' % r for r in reqs))
            lines.append('     "passes": %d, "par": %d, "broken": "%s"},' % (len(passes), par, leaders[0]))
            print(chapter, slot, rig, head, len(passes), reqs, "broken", leaders[0])
        lines.append(")")
        (HERE.parent / ("challenges_%d.py" % chapter)).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
