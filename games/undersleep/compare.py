"""Everyone's day side by side: each character's ring and rhythm in the way of playing that is on. Looking never changes anything,
and a character who has not had a day yet is shown with the day they would start with."""

import art
import curve
import day as planner
import people
import render
import runs
import sim
from blocks import BLOCKS, clock
from world import S


def cast():
    return ["you"] if S["mode"] in ("shift", "jetlag") else list(people.ORDER)


def one(char, current):
    run = runs.peek(char, S["mode"]) or runs.fresh_run(char, S["mode"])
    body = run["body"]
    person = runs.person(char)
    day = planner.lived_day(char, run)[0]
    return {"id": char, "name": person["name"], "today": char == current,
            "portrait": art.portrait(person["look"], person["name"], body["mood"]),
            "chronotype": curve.CHRONOTYPE_LABELS[person["chronotype"]],
            "day": body["day"] + 1, "rhythm": body["rhythm"], "energy": body["energy"], "mood": body["mood"],
            "wake": clock(curve.wrap(curve.REFERENCE_WAKE + body["shift"])),
            "ring": render.ring(day, sim.phase_hours(body), body["rhythm"]),
            "blocks": ["%s %s %s" % (BLOCKS[b["kind"]]["icon"], BLOCKS[b["kind"]]["label"], clock(b["start"])) for b in day]}


def view_part(view, char, run):
    view["compare"] = [one(c, char) for c in cast()] if "compare" in S.get("want", ()) else None
