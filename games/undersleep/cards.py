"""What one block is doing for the day, for the Desktop hover card: how its hour suits it, what the day would be without it,
and how it sits against its neighbours. On Hard only the neighbours are told (no hints on blocks there)."""

import day as planner
import sim
from blocks import BLOCKS, PRODUCTIVE, clock, lasting
from world import S

EFFECTS = (("energy", "Energy"), ("mood", "Mood"), ("focus", "Focus"), ("rhythm", "Rhythm"), ("output", "Output"),
           ("goodwill", "Goodwill"))


def totals(body, day, bonus, level):
    after, report = sim.simulate(body, day, bonus, level)
    return {"energy": after["energy"], "mood": after["mood"], "focus": after["focus"], "rhythm": after["rhythm"],
            "output": report["output"], "goodwill": report["goodwill"]}


def effects(body, day, index, bonus, level):
    """What the block adds to today: the day with it, minus the day without it."""
    with_it = totals(body, day, bonus, level)
    without = totals(body, day[:index] + day[index + 1:], bonus, level)
    out = ["%s %+d" % (label, with_it[key] - without[key]) for key, label in EFFECTS if with_it[key] != without[key]]
    return out or ["No change to today's numbers."]


def neighbours(day, index):
    block = day[index]
    others = [b for i, b in enumerate(day) if i != index]
    if not others:
        return ["Nothing else on the ring, so it can sit anywhere."]
    end = block["start"] + block["length"]
    before = min(others, key=lambda b: (block["start"] - b["start"] - b["length"]) % 1440)
    after = min(others, key=lambda b: (b["start"] - end) % 1440)
    gap_before = (block["start"] - before["start"] - before["length"]) % 1440
    gap_after = (after["start"] - end) % 1440

    def words(gap, way):
        return "they touch, so it cannot slide %s" % way if not gap else "room to slide %s %s" % (lasting(gap), way)

    return ["Before: %s, %s." % (BLOCKS[before["kind"]]["label"], words(gap_before, "earlier")),
            "After: %s, %s." % (BLOCKS[after["kind"]]["label"], words(gap_after, "later"))]


def notes(day, index):
    block = day[index]
    out = []
    worked = sum(b["length"] for b in day[:index] if b["kind"] in ("work", "deep", "meeting"))
    if block["kind"] in PRODUCTIVE and block["kind"] != "errands" and worked + block["length"] > 540:
        out.append("It takes work past nine hours, which earns less and weighs on mood.")
    meals = [b for b in day if b["kind"] == "meal"]
    sleeps = [b for b in day if b["kind"] == "sleep"]
    if sleeps and block is max(sleeps, key=lambda b: (b["length"], b["start"])):
        out.append("The clock compares when this starts and ends, day to day.")
    if block["kind"] == "meal" and meals:
        wake = sim.anchors(day)[2]
        if block["start"] == wake:
            out.append("This is the first meal, whose time the clock compares.")
    if block["i"] < 0:
        out.append("Fixed: %s." % (block["note"] or "it cannot be moved"))
    return out


def view_part(view, char, run):
    view["cards"] = {}
    if "cards" not in S.get("want", ()):
        return
    level = view["level"]
    day = planner.lived_day(char, run)[0]
    bonus = planner.bonuses(char, run)
    for index, block in enumerate(day):
        fit = sim.block_fit(block, run["body"])
        card = {"title": "%s %s" % (BLOCKS[block["kind"]]["icon"], BLOCKS[block["kind"]]["label"]),
                "time": "%s to %s (%s)" % (clock(block["start"]), clock(block["start"] + block["length"]), lasting(block["length"])),
                "fit": "" if level == "hard" else "Fit for this hour: %d of 100" % fit,
                "effects": [] if level == "hard" else effects(run["body"], day, index, bonus, level),
                "neighbours": neighbours(day, index), "notes": notes(day, index)}
        view["cards"][str(block["start"])] = card
