"""Slingshot -- Chapter 5, Far Shore: Saturn and Titan, Uranus, and Neptune's backwards moon Triton (hand-written; the plans are in refplans.py)."""

from missions_base import far_sun_scene, mission, system_scene

CHAPTER = {"id": 5, "name": "Far Shore", "blurb": "Saturn, Uranus and Neptune: trips of six to sixteen years, and two moons worth the wait, Titan and Triton."}

_SATURN_TRIP = ("earth", "jupiter", "saturn")

MISSIONS = [
    mission("c5m1", 5, 1, "Saturn Flyby", "saturn",
            "Saturn is twice as far as Jupiter, a six-year trip. The cheapest way is the same shape as before, just longer; the chart already shows where Saturn will be.",
            "Pass within 3,000,000 km of Saturn's centre.",
            "Six years is a long time to be right about the date.",
            far_sun_scene((2027, 6, 15), _SATURN_TRIP, 2500, 10.4), {"kind": "flyby", "body": "saturn", "within": 3000000.0}),
    mission("c5m2", 5, 2, "Saturn Orbit", "saturn",
            "Staying at Saturn means a brake at its closest point. The rings reach out to about 140,000 km from the centre, so the lowest point has to be well above them.",
            "Settle into a Saturn orbit: lowest point 200,000 to 3,000,000 km from Saturn's centre, highest point no more than 40,000,000 km.",
            "Rings are a lovely thing to look at and a poor thing to fly through.",
            far_sun_scene((2027, 6, 15), _SATURN_TRIP, 2500, 10.4), {"kind": "capture", "body": "saturn", "q": [200000.0, 3000000.0], "big_q": 40000000.0}),
    mission("c5m3", 5, 3, "Titan Flyby", "titan",
            "Wren is in a circular orbit round Saturn, 1.6 million km out. Titan is the only moon in the Solar System with a thick atmosphere. One burn takes Wren down to it.",
            "Pass between 3,000 and 8,000 km of Titan's centre.",
            "Titan's sky is orange. Titan's lakes are methane. Titan is, on the whole, cold.",
            system_scene("saturn", ("titan",), 1600000.0, {"titan": 312.9}, 1900000.0), {"kind": "flyby", "body": "titan", "within": 8000.0, "min": 3000.0}),
    mission("c5m4", 5, 4, "Titan Orbit", "titan",
            "Same orbit, same moon, but this time Wren stays. The brake happens at the closest point of the pass.",
            "Settle into a Titan orbit: lowest point 3,000 to 9,000 km from its centre, highest point no more than 30,000 km.",
            "In the game Titan's air is only a number. In real life it would be a lot of drag.",
            system_scene("saturn", ("titan",), 1600000.0, {"titan": 312.9}, 1900000.0), {"kind": "capture", "body": "titan", "q": [3000.0, 9000.0], "big_q": 30000.0}),
    mission("c5m5", 5, 5, "Uranus Flyby", "uranus",
            "Uranus is nineteen times as far from the Sun as Earth: a sixteen-year trip, and the longest burn-free coast in the game. The chart will show you every year of it.",
            "Pass within 3,000,000 km of Uranus's centre.",
            "The plan is one burn. The patience is sixteen years.",
            far_sun_scene((2026, 7, 20), ("earth", "uranus"), 6200, 20.5), {"kind": "flyby", "body": "uranus", "within": 3000000.0}),
    mission("c5m6", 5, 6, "Triton Flyby", "triton",
            "Neptune's big moon Triton goes round clockwise, backwards against the planet's own spin, which is why most people think it was captured. Wren is in a clockwise orbit too, so the meeting is gentle.",
            "Pass between 1,600 and 5,000 km of Triton's centre.",
            "Going the same way as Triton is the cheap choice. It is also the rarer one.",
            system_scene("neptune", ("triton",), 700000.0, {"triton": 165.8}, 800000.0, retro=("triton",), direction=-1), {"kind": "flyby", "body": "triton", "within": 5000.0, "min": 1600.0}),
    mission("c5m7", 5, 7, "Against the Tide", "triton",
            "This time Wren goes the usual way, anticlockwise, and Triton comes at it head on. The meeting is fast and the brake is the biggest in the game.",
            "Settle into a Triton orbit: lowest point 1,600 to 5,000 km from its centre, highest point no more than 9,000 km.",
            "Anything that can be done the hard way can also be done the hard way on purpose.",
            system_scene("neptune", ("triton",), 700000.0, {"triton": 187.9}, 800000.0, retro=("triton",)), {"kind": "capture", "body": "triton", "q": [1600.0, 5000.0], "big_q": 9000.0}),
]
