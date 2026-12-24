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
home_of = lambda char: []          # replaced by shop: what stands in a character's room
spots_of = lambda char: {}          # replaced by game: where the player moved them
pet_of = lambda char: runs.person(char)["pet"]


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
        if block["i"] >= 0 and runs.pinned(run, run["plan"][block["i"]]):
            row["pinned"] = block["pinned"] = True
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


def rhythm_card(body, usual):
    rhythm = body["rhythm"]
    peaks = "tall" if rhythm >= 70 else "middling" if rhythm >= 45 else "low and a bit wobbly"
    drift = curve.signed_gap(curve.wrap(curve.REFERENCE_WAKE + body["shift"]), usual)
    if abs(drift) < 15:
        drifted = "Your clock is just where it usually sits."
    else:
        drifted = "Your clock has wandered %s %s than usual." % (lasting(abs(drift)), "later" if drift > 0 else "earlier")
    return {"rhythm": rhythm, "bonus": "x%.2f" % curve.multiplier(rhythm),
            "lines": ["Peaks are %s today." % peaks,
                      "Days in a row at Rhythm 70 or more: %d (best %d)." % (body["streak"], body["best_streak"]),
                      drifted + " It moves at most half an hour a day toward the times you keep."]}


def debrief_of(char, report):
    """The picture and words for the day just lived, which may belong to somebody other than tomorrow's character."""
    person = runs.person(char)
    stars = report["stars"]
    person_id = char
    scene = art.room(person["look"], person["name"], home_of(char), pet=pet_of(char), sky="sunny" if stars == 3 else "soft" if stars == 2 else "rain",
                     mood=80 if stars == 3 else 55 if stars == 2 else 40, owned=S.get("owned", []), stars=stars, spots=spots_of(person_id))
    return {"report": report, "scene": scene, "name": person["name"]}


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
        "strip": render.strip(composed, phase, body["rhythm"], selected),
        "curve": [int(round(curve.alertness(i / 4.0, phase, body["rhythm"]))) for i in range(96)],
        "wake": curve.wrap(curve.REFERENCE_WAKE + body["shift"]) // 15 * 15, "chronotype": person["chronotype"],
        "covered": "%s of 24 h planned" % lasting(schedule.covered([[b["kind"], b["start"], b["length"]] for b in composed])),
        "pending": None,
        "recent_stars": [r["stars"] for r in run["history"]], "has_my_plan": bool(S["my_plan"]),
        "templates": [{"id": k, "label": v[0]} for k, v in people.TEMPLATES.items()],
        "intro_seen": S["intro_seen"],
    }
    placed = home_of(char)
    pet = pet_of(char)
    view["pet"] = pet
    owned = S.get("owned", [])
    view["debrief"] = debrief_of(*planner.LIVED[0]) if planner.LIVED else None
    view["roster"] = [{"id": c, "name": runs.name_of(c), "on": c == char, "blurb": runs.person(c)["blurb"],
                       "portrait": art.portrait(look_of(c), runs.name_of(c)),
                       "day": (runs.peek(c, "days") or {"body": {"day": 0}})["body"]["day"]} for c in people.ORDER]
    view["rhythm_card"] = rhythm_card(body, runs.usual_wake(char))
    view["presets"] = [{"id": k, "label": v["label"], "blurb": v["blurb"], "on": S["preset"] == k} for k, v in people.PRESETS.items()]
    view["room"] = art.room(person["look"], person["name"], placed, pet=pet, owned=owned, mood=body["mood"], spots=spots_of(char),
                            sky="winter" if S.get("season") == "winter" else "soft")
    for part in parts:
        part(view, char, run)
    return view
