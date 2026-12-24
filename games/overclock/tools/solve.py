"""Builds tools/plans.json: for every sector a stored way to earn each medal, on Hard, with only the starting ship and modules.

    /usr/bin/python3 games/overclock/tools/solve.py                 rebuild every plan and set each sector's par
    /usr/bin/python3 games/overclock/tools/solve.py s04 s05         only these sectors
    add --keep-par to leave content/sectors.json alone

Hard hits hardest and changes nothing else, so a plan found here plays out turn for turn on Normal and Easy too.
tests/test_plans.py replays every plan."""

import itertools
import json
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))

import run as runs                   # noqa: E402
from content import CONTENT          # noqa: E402
from engine import Fight             # noqa: E402
from search import solve             # noqa: E402

PLANS = Path(__file__).resolve().parent / "plans.json"
SHIP = "wren"
PAR_SLACK = 2


def arrangements():
    """Every ring the starting kit can make: up to two of each starter module."""
    owned = {m["id"] for m in CONTENT.module_rows if m["starter"]}
    slots = CONTENT.ships[SHIP]["slots"]
    pool = sorted(owned) * runs.MAX_COPIES
    return sorted(set(itertools.permutations(pool, slots)))


RINGS = arrangements()


def cool(fight):
    return fight.peak_heat <= runs.COOL_LIMIT and not fight.meltdowns


def no_overclock(fight):
    return fight.overclocks == 0


def chain(sector_id, accept):
    """Play the whole sector the best way found; returns (plan, total turns) or (None, fight number that failed)."""
    attempt = runs.Run(sector_id, SHIP, list(CONTENT.ships[SHIP]["default"]), "hard")
    plan = []
    for number, spec in enumerate(attempt.fights):
        starts = [Fight(ring, spec["enemy"], "hard", CONTENT.ships[SHIP]["swaps"], attempt.hull, spec["hp"]) for ring in RINGS]
        found = solve(starts, width=250, accept=accept)
        if not found:
            return None, number
        _fight, origin, path = found
        attempt.ring = list(RINGS[origin])
        attempt.engage()
        for swaps, overclock in path:
            for i in swaps:
                assert attempt.swap(i)
            attempt.fire(overclock)
        plan.append({"ring": list(RINGS[origin]), "moves": [[list(s), int(o)] for s, o in path]})
    assert attempt.phase == "cleared"
    return plan, attempt.turns


def main(argv):
    wanted = [a for a in argv if not a.startswith("-")] or [s["id"] for s in CONTENT.sector_rows]
    plans = json.loads(PLANS.read_text()) if PLANS.exists() else {}
    pars = {}
    for sector_id in wanted:
        quick, turns = chain(sector_id, None)
        cool_plan, cool_turns = chain(sector_id, cool)
        print(sector_id, "quick", turns if quick else "FAILED at fight %d" % turns, "cool", cool_turns if cool_plan else "FAILED at fight %d" % cool_turns, flush=True)
        if quick and cool_plan:
            plans[sector_id] = {"quick": quick, "cool": cool_plan}
            if sector_id == "s01":                                  # for the Cold Reactor achievement
                calm, _turns = chain(sector_id, no_overclock)
                if calm:
                    plans[sector_id]["no_overclock"] = calm
            pars[sector_id] = turns + PAR_SLACK
    PLANS.write_text(json.dumps(plans, separators=(",", ":")) + "\n")
    if "--keep-par" not in argv:
        path = GAME / "content" / "sectors.json"
        data = json.loads(path.read_text())
        for region in data["regions"]:
            for sector in region["sectors"]:
                sector["par"] = pars.get(sector["id"], sector["par"])
        path.write_text(json.dumps(data, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
