"""Slingshot -- Chapter 4, Giants: Jupiter from Earth, then its four big moons from a circular orbit (hand-written; the plans are in refplans.py)."""

from missions_base import far_sun_scene, mission, system_scene

CHAPTER = {"id": 4, "name": "Giants", "blurb": "Jupiter is five times as far from the Sun as Earth. The trip takes years; its four big moons take days."}

_JUPITER_TRIP = ("earth", "mars", "jupiter")
_MOONS = ("io", "europa", "ganymede", "callisto")
_EPOCH = (2026, 10, 1)


def _moons(child, phase):
    """Every moon is on the chart; the goal moon's start angle is the one that opens a launch window at step 120 (tools/solve_far.py phases)."""
    others = {"io": 30.0, "europa": 120.0, "ganymede": 210.0, "callisto": 300.0}
    others[child] = phase
    return others


MISSIONS = [
    mission("c4m1", 4, 1, "Jupiter Flyby", "jupiter",
            "Jupiter is the first giant. The trip is nearly three years, mostly coasting; a launch window like this one is open for only a few weeks, and the chart already shows where Jupiter will be.",
            "Pass within 3,000,000 km of Jupiter's centre.",
            "It is a very large target. The desk still wants you to hit it.",
            far_sun_scene(_EPOCH, _JUPITER_TRIP, 1300, 5.7), {"kind": "flyby", "body": "jupiter", "within": 3000000.0}),
    mission("c4m2", 4, 2, "Jupiter Orbit", "jupiter",
            "Arriving at Jupiter is fast: it pulls hard. Staying takes a big brake at the closest point, and that brake is most of the bill.",
            "Settle into a Jupiter orbit: lowest point 450,000 to 3,000,000 km from Jupiter's centre, highest point no more than 30,000,000 km.",
            "A long, lazy loop is cheaper than a tight one. The desk likes lazy.",
            far_sun_scene(_EPOCH, _JUPITER_TRIP, 1300, 5.7), {"kind": "capture", "body": "jupiter", "q": [450000.0, 3000000.0], "big_q": 30000000.0}),
    mission("c4m3", 4, 3, "Callisto", "callisto",
            "Wren is in a wide circular orbit round Jupiter, 1.5 million km out. Callisto is the outermost of the four big moons: climb to it with one burn and let it catch you.",
            "Settle into a Callisto orbit: lowest point 2,800 to 9,000 km from its centre, highest point no more than 30,000 km.",
            "Callisto is the oldest face in the Solar System and does not mind waiting.",
            system_scene("jupiter", _MOONS, 1500000.0, _moons("callisto", 31.1), 2300000.0), {"kind": "capture", "body": "callisto", "q": [2800.0, 9000.0], "big_q": 30000.0}),
    mission("c4m4", 4, 4, "Ganymede", "ganymede",
            "Ganymede is bigger than Mercury and has its own sphere of influence the size of a small country's worth of sky. Wren drops down to it from the same orbit.",
            "Settle into a Ganymede orbit: lowest point 3,000 to 9,000 km from its centre, highest point no more than 20,000 km.",
            "Down is cheaper than up, until you want to stop.",
            system_scene("jupiter", _MOONS, 1500000.0, _moons("ganymede", 293.2), 2300000.0), {"kind": "capture", "body": "ganymede", "q": [3000.0, 9000.0], "big_q": 20000.0}),
    mission("c4m5", 4, 5, "Europa Flyby", "europa",
            "Europa is smaller and deeper in Jupiter's pull. Its sphere of influence is only about 9,700 km across from the centre, so the aim matters. A small course correction on the way will do it.",
            "Pass between 1,800 and 5,000 km of Europa's centre.",
            "Skim, do not scrape.",
            system_scene("jupiter", _MOONS, 1500000.0, _moons("europa", 134.2), 2300000.0), {"kind": "flyby", "body": "europa", "within": 5000.0, "min": 1800.0}),
    mission("c4m6", 4, 6, "Io Flyby", "io",
            "Io is the innermost of the four and the fastest: it races round Jupiter once in 42 hours. Wren arrives from outside at a great speed, so the aim has to be good.",
            "Pass between 2,100 and 5,500 km of Io's centre.",
            "Io has more volcanoes than anything else we know of. Stay out of the plumes.",
            system_scene("jupiter", _MOONS, 1500000.0, _moons("io", 194.5), 2300000.0), {"kind": "flyby", "body": "io", "within": 5500.0, "min": 2100.0}),
    mission("c4m7", 4, 7, "Europa the Other Way", "europa",
            "Capture at Europa again, but this time the orbit has to go clockwise on the chart, against Jupiter's spin. Which side of Europa you pass decides it.",
            "Settle into a clockwise Europa orbit: lowest point 1,800 to 5,500 km from its centre, highest point no more than 9,000 km.",
            "Left or right of the moon is the whole question.",
            system_scene("jupiter", _MOONS, 1500000.0, _moons("europa", 134.2), 2300000.0), {"kind": "capture", "body": "europa", "q": [1800.0, 5500.0], "big_q": 9000.0, "sense": "retro"}),
]
