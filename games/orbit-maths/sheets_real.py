"""Orbit Maths -- the twelve Real figures sheets. The figures come from facts.py (named, dated sources); the pad's story around them is invented, and a
sheet never claims more accuracy than the numbers it gives."""

import facts
from sheets_base import num

V = facts.value
HOUR = "1 hour = 3600 seconds"


def _real(sid, title, story, givens, ask, unit, answer, expr, page, method, nudge, first, sources, **more):
    sheet = num(sid, title, story, givens, ask, unit, answer, expr, page, method, nudge, first, **more)
    sheet["sources"] = sources
    sheet["real"] = True
    return sheet


def _f(key, name=None):
    value, unit, label, _sid = facts.FIGURES[key]
    return (key, name or label, value, unit)


SHEETS = [
    _real("r1", "A day on the station", "The crew upstairs sees many dawns. How many laps fit in a day?",
          [("day", "Length of a day", "24", "h"), _f("iss_period")],
          "How many orbits does the station make in one day?", "orbits", "16", "day / iss_period", "orbit",
          ["24 hours is 24 x 60 = 1440 minutes.", "1440 / 90.", "The station makes 16 orbits."],
          "Both numbers, in matching units.", "Turn the day into minutes.", ["iss"], reminders=["1 hour = 60 minutes"], scene="station"),
    _real("r2", "Once round the Earth", "A lap of the equator, the long way round a ball.",
          [("pi", "Use this for pi", "3.14", ""), _f("earth_radius")],
          "How long is once round the equator, to the nearest whole number of kilometres?", "km", "40055", "2 * pi * earth_radius", "circle",
          ["The distance round a circle is 2 x pi x radius.", "6.28 x 6378.137 = 40054.70036 km.", "To the nearest whole number: 40055 km."],
          "Both numbers.", "Double the radius, then multiply by pi.", ["earth"], reminders=["the distance round a circle = 2 x pi x radius"],
          scene="orbit"),
    _real("r3", "A message to the Moon", "The pad imagines calling someone on the Moon. There would be a pause.",
          [_f("moon_distance"), _f("light_speed")],
          "How many seconds does light take to get there, to 1 decimal place?", "s", "1.3", "moon_distance / light_speed", "time",
          ["Time = distance / speed.", "384400 / 299792.458 = 1.282 and so on.", "To 1 decimal place that is 1.3 seconds."],
          "Both numbers.", "Divide the distance by the speed of light.", ["moon", "light"], places=1, scene="moon"),
    _real("r4", "Leaving for good", "The speed to leave the Earth, written the way a road sign would.",
          [_f("earth_escape")],
          "What is that speed in kilometres per hour, to the nearest whole number?", "km/h", "40270", "earth_escape", "speed-units",
          ["An hour is 3600 seconds.", "11.186 x 3600 = 40269.6.", "To the nearest whole number: 40270 kilometres per hour."],
          "The one number.", "Multiply by the seconds in an hour.", ["earth"], reminders=[HOUR], scene="climb"),
    _real("r5", "An hour around the Sun", "You have moved rather a long way while reading this.",
          [_f("earth_orbit_speed"), ("t", "Time", "1", "h")],
          "How far does the Earth travel around the Sun in that time, in kilometres?", "km", "107208", "earth_orbit_speed * t", "distance",
          ["An hour is 3600 seconds.", "Distance = speed x time = 29.78 x 3600.", "That is 107208 km."],
          "Both numbers.", "Change the hour into seconds first.", ["earth"], reminders=[HOUR], scene="orbit"),
    _real("r6", "What is left to carry", "Most of a rocket is fuel and tank. The cargo is a small slice.",
          [_f("f9_payload"), _f("f9_mass")],
          "What percent of the rocket's liftoff mass is cargo, to 1 decimal place?", "%", "4.2", "f9_payload / f9_mass", "percent",
          ["Share = cargo / liftoff mass.", "22800 / 549000 = 0.04153.", "As a percentage that is 4.2 percent."],
          "Both numbers.", "Divide the cargo by the liftoff mass.", ["falcon"], places=1, scene="climb"),
    _real("r7", "One engine's share", "Nine engines push together. How much is each one giving?",
          [_f("f9_thrust"), _f("f9_engines")],
          "How many kilonewtons does each engine give, to the nearest whole number?", "kN", "845", "f9_thrust / f9_engines", "proportion",
          ["Share the total push across the engines.", "7607 / 9 = 845.2 and so on.", "To the nearest whole number: 845 kN."],
          "Both numbers.", "Divide the push by the engine count.", ["falcon"], scene="engine"),
    _real("r8", "Does it lift?", "The real rocket's push, against what it weighs on the pad.",
          [_f("f9_thrust"), _f("f9_mass"), _f("earth_gravity")],
          "How many times bigger is the push than the weight, to 1 decimal place?", "", "1.4",
          "f9_thrust / (f9_mass * earth_gravity)", "thrust",
          ["Weight = mass x gravity = 549000 x 9.82 = 5391180 newtons.", "That is 5391.18 kilonewtons.", "7607 / 5391.18 = 1.411 and so on.",
           "To 1 decimal place the ratio is 1.4."],
          "All three numbers.", "Find the weight first.", ["falcon", "earth"], places=1,
          reminders=["weight = mass x gravity", "1 kilonewton = 1000 newtons"], scene="scales"),
    _real("r9", "Driving to the Moon", "If there were a road, and the car never stopped.",
          [_f("moon_distance"), ("car", "Steady car speed", "100", "km/h")],
          "How many days would the drive take, to 1 decimal place?", "d", "160.2", "moon_distance / car", "time",
          ["384400 / 100 = 3844 hours.", "A day is 24 hours.", "3844 / 24 = 160.2 days, to 1 decimal place."],
          "Both numbers.", "Find the hours, then turn them into days.", ["moon"], places=1, reminders=["1 day = 24 hours"], scene="moon"),
    _real("r10", "Weighing less", "A suited visitor steps onto the Moon. The scales are kind.",
          [("m", "Mass of an astronaut in a suit", "70", "kg"), _f("moon_gravity")],
          "What would they weigh on the Moon, in newtons, to 1 decimal place?", "N", "113.4", "m * moon_gravity", "thrust",
          ["Weight = mass x gravity.", "70 x 1.62.", "That is 113.4 newtons."],
          "Both numbers.", "Multiply mass by the Moon's gravity.", ["moon"], places=1, reminders=["weight = mass x gravity"], scene="moon"),
    _real("r11", "Earth pulls harder", "The same person, weighed on both worlds.",
          [_f("earth_gravity"), _f("moon_gravity")],
          "How many times stronger is gravity on the Earth, to 1 decimal place?", "", "6.1", "earth_gravity / moon_gravity", "compare",
          ["Divide the bigger pull by the smaller.", "9.82 / 1.62 = 6.06 and so on.", "To 1 decimal place: 6.1 times."],
          "Both numbers.", "Divide Earth's gravity by the Moon's.", ["earth", "moon"], places=1, scene="moon"),
    _real("r12", "Heavier than a space station", "A fuelled rocket on the pad, against the whole station overhead.",
          [_f("f9_mass"), _f("iss_mass")],
          "How many times heavier is the rocket than the station, to 1 decimal place?", "", "1.3", "f9_mass / iss_mass", "compare",
          ["Divide the rocket's mass by the station's.", "549000 / 419725 = 1.308 and so on.", "To 1 decimal place: 1.3 times."],
          "Both numbers.", "Divide one mass by the other.", ["falcon", "iss"], places=1, scene="station"),
]
