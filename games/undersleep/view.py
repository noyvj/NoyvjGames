"""Everything the page draws, as one plain dict. The page never works anything out for itself."""

import art
import curve
import day as planner
import debrief
import people
import render
import runs
import schedule
import sim
from blocks import BLOCKS, ORDER, clock, lasting
from world import S

parts = []          # f(view, char, run): later features add their own keys


def look_of(char):
    return runs.person(char)["look"]


def fit_words(kind, fit):
    if kind in ("sleep", "nap"):
        return "lovely for sleeping" if fit >= 70 else "fine for sleeping" if fit >= 45 else "wide-awake hour"
    return "bright hour" if fit >= 70 else "fair hour" if fit >= 45 else "low hour"


def block_rows(char, run, level, selected):
    composed, hidden = planner.lived_day(char, run)
    body = run["body"]
    rows = []
    for block in composed:
        info = BLOCKS[block["kind"]]
        fit = sim.block_fit(block, body)
        row = {"i": block["i"], "kind": block["kind"], "label": info["label"], "icon": info["icon"], "start": block["start"],
               "length": block["length"], "time": "%s to %s" % (clock(block["start"]), clock(block["start"] + block["length"])),
               "lasting": lasting(block["length"]), "note": block["note"]}
        if level == "easy":
            row["fit"] = fit
            row["fit_words"] = "%s (%d of 100)" % (fit_words(block["kind"], fit), fit)
        elif level == "normal":
            row["fit"] = fit
            row["fit_words"] = fit_words(block["kind"], fit)
        rows.append(row)
    hidden_words = ["%s at %s" % (BLOCKS[b[0]]["label"], clock(b[1])) for b in hidden]
    return composed, rows, hidden_words


def palette():
    allowed = planner.allowed()
    out = []
    for kind in ORDER:
        info = BLOCKS[kind]
        if kind in allowed:
            out.append({"kind": kind, "label": info["label"], "icon": info["icon"], "length": info["default"],
                        "lasting": lasting(info["default"])})
    return out


def meters(body):
    top = sim.ceiling(body, {"ceiling": 0})
    return [{"id": "energy", "label": "Energy", "icon": "\U0001f50b", "value": body["energy"],
             "note": "tops out at %d today" % top if top < 100 else ""},
            {"id": "mood", "label": "Mood", "icon": "\U0001f33c", "value": body["mood"], "note": ""},
            {"id": "focus", "label": "Focus", "icon": "\U0001f3af", "value": body["focus"], "note": ""},
            {"id": "rhythm", "label": "Rhythm", "icon": "\U0001f3b5", "value": body["rhythm"],
             "note": "x%.2f bonus" % curve.multiplier(body["rhythm"])}]


def build(level="normal", selected=None):
    char, run = planner.active()
    body = run["body"]
    person = runs.person(char)
    composed, rows, hidden = block_rows(char, run, level, selected)
    phase = sim.phase_hours(body)
    view = {
        "mode": S["mode"], "char": char, "level": level,
        "who": {"id": char, "name": person["name"], "blurb": person["blurb"],
                "chronotype": curve.CHRONOTYPE_LABELS[person["chronotype"]], "portrait": art.portrait(person["look"], person["name"], body["mood"])},
        "day": body["day"] + 1, "days_done": body["day"], "meters": meters(body), "streak": body["streak"], "best_streak": body["best_streak"],
        "clock_words": debrief.clock_words(body["shift"]), "blocks": rows, "hidden": hidden, "palette": palette(),
        "ring": render.ring(composed, phase, body["rhythm"], selected),
        "covered": "%s of 24 h planned" % lasting(schedule.covered([[b["kind"], b["start"], b["length"]] for b in composed])),
        "pending": None, "last": run["last"], "history": run["history"], "has_my_plan": bool(S["my_plan"]),
        "templates": [{"id": k, "label": v[0]} for k, v in people.TEMPLATES.items()],
        "intro_seen": S["intro_seen"],
    }
    if run["last"]:
        stars = run["last"]["stars"]
        sky = "sunny" if stars == 3 else "soft" if stars == 2 else "rain"
    else:
        sky = "soft"
    view["scene"] = art.room(person["look"], person["name"], [], sky=sky, mood=body["mood"], stars=run["last"]["stars"] if run["last"] else 0)
    for part in parts:
        part(view, char, run)
    return view
