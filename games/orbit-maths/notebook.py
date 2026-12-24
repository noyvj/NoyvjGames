"""Orbit Maths -- the Notebook: twenty short method pages that fill as the matching sheets are ticked. Data and pure functions."""

PAGES = (
    ("ratio", "Ratio", ["A ratio like 2 : 3 says for every 2 of one there are 3 of the other.", "Find what one part is worth, then multiply."]),
    ("proportion", "Proportion", ["If two amounts grow together, work out the amount for one thing.", "Then multiply by how many you need."]),
    ("parts", "Parts of a whole", ["Add the parts to find how many shares there are.", "Share the total, then count out the parts you want."]),
    ("scale", "Scale", ["A scale says how many times bigger the real thing is.", "Multiply the drawing length, then tidy the units."]),
    ("compare", "Comparing", ["Make each choice into the same kind of number (per one, or a time).", "Then compare those."]),
    ("inverse", "Inverse proportion", ["More hands means less time.", "Find the total work (people x time), then share it again."]),
    ("percent", "Percent", ["Percent means out of 100.", "Find 1 percent, or divide the part by the whole and multiply by 100."]),
    ("time", "Time from distance", ["Time = distance / speed.", "Check the units match before dividing."]),
    ("units", "Changing units", ["1 kilometre = 1000 metres, 1 minute = 60 seconds, 1 hour = 3600 seconds.", "Change first, then work."]),
    ("distance", "Distance", ["Distance = speed x time.", "Metres per second times seconds gives metres."]),
    ("speed-units", "Speed units", ["To get metres per second from kilometres per hour, turn km into m and hours into s.",
                                    "That is the same as dividing by 3.6."]),
    ("acceleration", "Rate of change", ["Acceleration = the speed gained / the time it took.", "The unit is metres per second, each second."]),
    ("average", "Averages", ["Add the values and share by how many.", "For average speed use total distance over total time."]),
    ("burn-rate", "Burn rate", ["Fuel used = rate x time.", "Time it can burn = fuel / rate."]),
    ("thrust", "Thrust and weight", ["A rocket lifts when its push is bigger than its weight.", "The ratio push / weight says by how much."]),
    ("mass-ratio", "Mass ratio", ["Full mass divided by empty mass.", "A bigger ratio means more speed from the same engine."]),
    ("speed-gain", "Speed factor", ["Speed added = exhaust speed x a factor from the pad table.", "The table has already turned the mass ratio into the factor."]),
    ("circle", "Round a circle", ["The distance round a circle = 2 x pi x radius.", "Use the value of pi the sheet gives."]),
    ("orbit", "Laps and speed", ["Lap time = lap length / speed.", "Speed = lap length / lap time."]),
    ("two-steps", "Two ideas at once", ["Do one small sum, write it down, then use it in the next.", "The last line answers the question asked."]),
)
PAGE_IDS = tuple(p[0] for p in PAGES)


def filled(ticked_pages):
    return [p for p in PAGE_IDS if p in ticked_pages]


def view(ticked_pages, stage_of):
    """`ticked_pages` is the set of page ids filled; `stage_of` maps page id to the stage names that use it."""
    out = []
    for pid, title, lines in PAGES:
        have = pid in ticked_pages
        out.append({"id": pid, "title": title, "filled": have, "lines": list(lines) if have else [], "where": ", ".join(stage_of.get(pid, []))})
    return out
