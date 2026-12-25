"""Night Cameras -- the whole view the page draws, built from the game's state. Reads, never changes."""

import achievements
import areas
import cases
import cast
import explain
import frames
import info
import notebook
import render
import solver
from world import ALL_CAMERAS, TIMES

SEALS = ("Clean", "Steady", "Rough")


def room_code(name):
    return "Ai" + name[-1] if name.startswith("Aisle") else name[:3]


def _sheet(game, case):
    events = []
    for i, event in enumerate(case.events):
        thing = case.obj(event["obj"])
        events.append({"thing": thing["name"], "room": case.room_name(thing["room"]),
                       "words": "The %s (%s) was %s at %s and %s at %s. %s" % (
                           thing["name"], case.room_name(thing["room"]), thing["old"], TIMES[0], thing["new"], TIMES[-1],
                           cast.NEED_WORDS[thing["need"]])})
    actors = []
    for who in case.causes:
        person = cast.PEOPLE[who]
        lines = []
        if who == "draught":
            lines.append(cast.HABIT_WORDS["air"])
        else:
            start = case.known_start(who)
            lines.append("Was in the %s at %s." % (case.room_name(start), TIMES[0]) if start
                         else "Where they were at %s is not on the sheet." % TIMES[0])
            lines.append(cast.HABIT_WORDS[person["habit"]])
            banned = [case.room_name(r) for r in case.banned(who) if r in case.rooms]
            if banned:
                lines.append("Never goes into: %s." % ", ".join(banned))
        could = [case.obj(e["obj"])["name"] for i, e in enumerate(case.events) if solver.capable(case, i, who)]
        lines.append("Could have changed: the %s." % " and the ".join(could) if could else "Could not have changed anything on the sheet.")
        actors.append({"id": who, "name": person["name"], "role": person["role"], "icon": render.icon(who), "lines": lines})
    link = {"": "", "same": "One and the same did both, one after the other.",
            "after": "The second thing only happened after the first."}[case.link if len(case.events) > 1 else ""]
    if game.difficulty == "easy":
        spans = []
        for i, event in enumerate(case.events):
            lo, hi, _a, _b = solver.window(case, i, ALL_CAMERAS)
            spans.append("The %s changed after %s and no later than %s." % (case.obj(event["obj"])["name"], TIMES[lo - 1], TIMES[hi - 1]))
        window = " ".join(spans)
    else:
        window = ""
    return {"id": case.id, "name": cases.BY_ID[case.id]["name"], "chapter": cases.CHAPTER_OF[case.id] + 1,
            "chapter_name": cases.CHAPTERS[cases.CHAPTER_OF[case.id]][0], "report": case.data["report"], "area": case.area["name"],
            "events": events, "actors": actors, "link": link, "window": window}


def _cameras(game, case, work):
    out = []
    for camera in case.cameras:
        things = [case.obj(o)["name"] for o in case.shown_things(camera)]
        note = ""
        if game.difficulty != "hard" and things:
            note = "shows the %s" % " and the ".join(things)
        out.append({"n": camera["n"], "name": camera["name"], "watched": camera["n"] in work["cams"], "note": note})
    return out


def _screen(game, case):
    if not game.cam:
        return {"n": 0, "shots": [], "words": "Pick a camera to look through.", "down": False, "people": []}
    shot = frames.look(case, game.cam, game.frame)
    words = frames.words(case, shot)
    people = [{"who": w, "name": cast.name(w), "room": p["room"], "room_name": p["name"]} for p in shot["panels"] for w in p["people"]]
    return {"n": game.cam, "name": shot["name"], "shots": render.still(case, shot, words), "words": words, "down": shot["down"],
            "partial": shot["partial"], "people": people}


def _hint(game, case, work):
    rung = work["rungs"]
    out = {"rung": rung, "nudge": "", "hint": "", "answer": "", "route": {}, "fill": []}
    if rung >= 1:
        out["nudge"] = explain.nudge(case)
    if rung >= 2:
        out["hint"] = explain.hint(case)
    if rung >= 3:
        out["answer"] = explain.answer(case)
        out["route"] = explain.route(case)
        out["fill"] = [{"cause": e["by"], "k": e["k"]} for e in case.events]
    return out


def _result(game, case, work):
    if not work["done"]:
        return None
    best = game.best[case.id]
    return {"seal": SEALS[min(work["wrongs"], 2)], "best": SEALS[best["grade"]], "few": best["few"],
            "notes": [{"thing": case.obj(e["obj"])["name"], "who": cast.name(e["by"]), "time": TIMES[e["k"] - 1], "why": e["why"],
                       "remark": e["remark"]} for e in case.events]}


def _chapters(game):
    out = []
    for name, blurb, members in cases.CHAPTERS:
        rows = []
        for data in members:
            best = game.best.get(data["id"])
            rows.append({"id": data["id"], "name": data["name"], "seal": SEALS[best["grade"]] if best else ""})
        out.append({"name": name, "blurb": blurb, "cases": rows, "closed": sum(1 for r in rows if r["seal"])})
    return out


def _nightbook(game):
    out = []
    for case_id in cases.ORDER:
        if case_id not in game.best:
            continue
        case = cases.get(case_id)
        for event in case.events:
            out.append({"title": "%s: the %s" % (case.data["name"], case.obj(event["obj"])["name"]), "area": case.area["name"],
                        "why": event["why"], "remark": event["remark"]})
    return out


def whole_view(game, message="", ok=True):
    case = cases.get(game.current)
    work = game.work_of(game.current)
    facts = achievements.facts(game.best, game.opinion)
    rows = achievements.view(facts)
    lit = [a for a in areas.AREA_ORDER if any(cases.BY_ID[i]["area"] == a for i in game.best)]
    return {
        "message": message,
        "ok": ok,
        "case": _sheet(game, case),
        "rooms": [{"id": r, "name": case.room_name(r), "code": room_code(case.room_name(r))} for r in case.rooms],
        "times": list(TIMES),
        "cam": game.cam,
        "frame": game.frame,
        "cameras": _cameras(game, case, work),
        "screen": _screen(game, case),
        "plan": render.plan(case, game.cam),
        "walkers": [{"id": w, "name": cast.name(w), "icon": render.icon(w)} for w in case.actors],
        "causes": [{"id": w, "name": cast.name(w)} for w in case.causes],
        "event_count": len(case.events),
        "marks": dict(work["marks"]),
        "against": notebook.contradictions(case, work["marks"], work["cams"]),
        "wrongs": work["wrongs"],
        "feedback": game.feedback,
        "hint": _hint(game, case, work),
        "result": _result(game, case, work),
        "chapters": _chapters(game),
        "totals": {"closed": facts["closed"], "total": cases.TOTAL, "clean": facts["clean"], "looks": game.looks,
                   "notes": facts["notes"], "notes_total": cases.NOTES_TOTAL, "percent": round(100 * facts["closed"] / cases.TOTAL)},
        "nightbook": _nightbook(game),
        "map": {"svg": render.annex_map(lit),
                "plaques": [{"name": areas.AREAS[a]["name"], "lit": a in lit, "plaque": areas.AREAS[a]["plaque"] if a in lit else ""}
                            for a in areas.AREA_ORDER]},
        "achievements": rows,
        "achievements_summary": achievements.summary(facts),
        "goals": achievements.goals(rows),
        "info": info.view(),
        "difficulty": game.difficulty,
    }
