#!/usr/bin/env python3
"""Slingshot -- dev tool: the reference plans for chapters 4 and 5 (the outer planets and the big moons). Never run by the game.

Usage:  python3 tools/solve_far.py phases <mission-id> ...      print the moon phases that open a launch window at about step 120
        python3 tools/solve_far.py <mission-id> ... [--save]    find the cheapest plans (and write tools/solved/<id>.json with --save)
        python3 tools/solve.py --assemble                       then rebuild refplans.py from every tools/solved/*.json

Two kinds of mission:
  far Sun   a planet seen from the Sun (Jupiter, Saturn, Uranus): the departure burn is scanned over a launch window, its strength is searched until the
            closest approach sits in the middle of what the goal allows (a small course correction when the band is narrow), then, for a capture, the
            closest-approach burn comes from the closed form. The window is near the Hohmann one: the epoch of each mission is chosen so it opens within
            the first weeks (see windows below).
  system    a planet and its moons (Jupiter's four, Titan, Triton): a probe on a circular orbit goes down or up to a moon with one burn (head 0 up, 180
            down), then a course correction when the band is narrow, then the closest-approach burn. The moon's start angle is set so the launch window
            opens at step 120 (`phase_for`), which keeps the search short.
Everything is judged by the same engine the game runs; nothing is random.
"""

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import bodies  # noqa: E402
import bodies_data as D  # noqa: E402
import missions  # noqa: E402
import orbit  # noqa: E402
import solve as V  # noqa: E402
import solvelib as S  # noqa: E402

AU = D.AU_KM
LAUNCH = 120


def phase_for(central, child, r0, probe_sense=1, moon_sense=1, t_launch=LAUNCH, dt=360.0):
    """The moon's start angle (degrees) that makes a one-burn transfer launched at step t_launch from a circular orbit of radius r0 arrive at the moon."""
    mu = bodies.body(central)["gm"]
    m = bodies.body(child)
    n0 = math.sqrt(mu / r0 ** 3)
    a = (r0 + m["a"]) / 2.0
    half = math.pi * math.sqrt(a ** 3 / mu)
    tl = t_launch * dt
    theta_burn = probe_sense * n0 * tl
    phi = theta_burn + probe_sense * math.pi - moon_sense * m["n"] * (tl + half)
    return math.degrees(phi) % 360.0


def print_phases(mid):
    m = missions.BY_ID[mid]
    spec = m["scene"]
    child = m["goal"]["body"]
    o = spec["start"]["orbit"]
    moon_sense = -1 if child in spec.get("retrograde_bodies", ()) else 1
    print(mid, child, "phase %.1f" % phase_for(spec["central"], child, o["r"], 1 if o.get("dir", 1) >= 0 else -1, moon_sense))


def aim_target(goal):
    return V.band_target(goal)


def solve_system(mid, t_range=(LAUNCH - 14, LAUNCH + 15, 2), dv_span=0.1, n=100, tcm_lead=400):
    """Plans for a moon mission from a circular orbit. Returns [(fuel, plan)] sorted by fuel."""
    m, scene, goal = V.setup(mid)
    kind = goal["kind"]
    child = goal["body"]
    mu = scene["central"]["gm"]
    r0 = m["scene"]["start"]["orbit"]["r"]
    d1 = orbit.hohmann(mu, r0, scene["by_id"][child]["a"])[0]
    head = 0.0 if d1 > 0 else 180.0
    dvc = abs(d1)
    sense = -1 if goal.get("sense") == "retro" else (1 if goal.get("sense") == "pro" else None)
    target = aim_target(goal)
    lo, hi = (goal.get("min", 0.0), goal["within"]) if kind == "flyby" else goal["q"]
    narrow = hi - lo < 4000.0 or sense is not None
    soi = scene["by_id"][child]["soi"]
    modes = [(target, False)] + ([(min(3.0 * hi, 0.8 * soi), True)] if narrow else [])
    out = []
    for t0 in range(*t_range):
        for aim, with_tcm in modes:
            def fun(dv, t0=t0, aim=aim):
                p, _ = V.first_pass(scene, {"burns": [S.burn(t0, head, dv)], "pass": {}}, child)
                if p is None or p.get("impact") or (sense is not None and not with_tcm and p["sense"] != sense):
                    return None
                return p["rp"] - aim
            for dv0 in V.bracket_roots(fun, dvc - dv_span, dvc + dv_span, n):
                base = {"burns": [S.burn(t0, head, dv0)], "pass": {}}
                options = [(None, None)]
                if with_tcm:
                    options = V.tcm_options(scene, base, child, t0 + tcm_lead, target, sense)[:3]
                for opt in options:
                    plan = {"burns": [dict(b) for b in base["burns"]], "pass": {}}
                    if opt != (None, None):
                        plan["burns"].append(S.burn(t0 + tcm_lead, opt[1], opt[0]))
                    if kind == "capture":
                        plan = V.with_pass_burn(scene, goal, plan, child, scene["by_id"][child]["gm"], goal["big_q"] * 0.7)
                        if plan is None:
                            continue
                    plan = S.snap(plan)
                    good, r = V.ok(scene, goal, plan)
                    if good:
                        out.append((r["fuel"], plan))
    out.sort(key=lambda a: (round(a[0], 3), a[1]["burns"][0]["t"]))
    return out


def solve_far_sun(mid, t_range=(0, 70, 2), span=0.5, n=160, tcm_lead=60):
    """Plans for a planet seen from the Sun: departure window scan, aim by the strength of the first burn, optional course correction, capture burn."""
    m, scene, goal = V.setup(mid)
    kind = goal["kind"]
    body = goal["body"]
    mu = scene["by_id"][body]["gm"]
    d1 = orbit.hohmann(D.GM_SUN, AU, scene["by_id"][body]["a"])[0]
    target = aim_target(goal)
    out = []
    for t0 in range(*t_range):
        def fun(dv, t0=t0):
            p, _ = V.first_pass(scene, {"burns": [S.burn(t0, 0.0, dv)], "pass": {}}, body)
            if p is None or p.get("impact"):
                return None
            return p["rp"] - target
        for dv0 in V.bracket_roots(fun, d1 - span, d1 + span, n):
            plan = S.snap({"burns": [S.burn(t0, 0.0, dv0)], "pass": {}})
            if kind == "capture":
                plan = V.with_pass_burn(scene, goal, plan, body, mu, goal["big_q"] * 0.7)
                if plan is None:
                    continue
                plan = S.snap(plan)
            good, r = V.ok(scene, goal, plan)
            if good:
                out.append((r["fuel"], plan))
    out.sort(key=lambda a: (round(a[0], 3), a[1]["burns"][0]["t"]))
    return out


def run(mid):
    m = missions.BY_ID[mid]
    results = solve_far_sun(mid) if m["scene"]["central"] == "sun" else solve_system(mid)
    if not results:
        print("NO PLAN for", mid)
        return
    V.report(mid, results)
    if "--save" in sys.argv:
        V.save(mid, results, spread_steps=10 ** 6)       # these missions have one window in the flight: no second plan is asked for


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args and args[0] == "phases":
        for mid in args[1:]:
            print_phases(mid)
    else:
        for mid in args:
            run(mid)
