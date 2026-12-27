"""Salvage Yard -- everything the page draws, worked out from the state."""

import achievements
import art
import build
import jobs
import logs
import parts
import solver

LEVELS = {"easy": "Easy: pile parts keep their names, and tray parts that can go in now are marked.",
          "normal": "Normal: pile parts are unlabelled. Match shape, pins and band against the pictured slots.",
          "hard": "Hard: no pictures of the slots and no empty outlines. Work from the written descriptions."}


def levels(current):
    return [{"id": i, "word": i.title(), "note": note, "current": i == current} for i, note in LEVELS.items()]


def name_of(job, pid):
    return job["by_id"][pid]["name"].lower()


def refusal(job, part, reason, other):
    this, that = name_of(job, part), name_of(job, other) if other in job["by_id"] else other
    if reason == "needs":
        return "The %s has nothing to fix to yet. Fit the %s first." % (this, that)
    if reason == "waiting":
        return "The glue is still wet: the %s has to go in straight away." % that
    if reason == "after":
        return "The %s goes in straight after the %s." % (this, that)
    if reason == "partner":
        return "If the %s goes in now, its partner must follow at once, and that still needs the %s." % (this, that)
    return "The %s is already in." % this


def wrong_sort(item, to):
    words = parts.describe(item["shape"], item["pins"], item["band"])
    if to == "keep":
        return "No slot on this machine takes a part that is %s." % words
    return "Hold on: a slot takes a part that is %s." % words


def suggestion(state):
    """The next move for the hint ladder: (where to look, the move in words, the request that makes it)."""
    job, run = state.job, state.run
    if state.phase == "sort":
        index = next(i for i in range(len(job["pile"])) if i not in run["sorted"])
        item = job["pile"][index]
        keep = bool(item["part"])
        words = parts.describe(item["shape"], item["pins"], item["band"])
        look = "Look at pile part %d (%s) and check the parts list for one just like it." % (index + 1, words)
        say = "Pile part %d goes to the %s." % (index + 1, "tray" if keep else "scrap crate")
        return look, say, {"action": "sort", "item": index, "to": "keep" if keep else "scrap"}
    part = solver.moves(run["fitted"], job["needs"], job["follow"])[0]
    lines = [i for i, line in enumerate(job["lines"]) if part in (line["a"], line["b"])]
    look = "Read line %d on the repair sheet." % (lines[0] + 1) if lines else "Look for a part with nothing under it."
    return look, "The %s can go in now." % name_of(job, part), {"action": "fit", "part": part}


def bench(state, level):
    run = state.run
    if not run:
        return None
    job = state.job
    phase = state.phase
    fitted = run["fitted"]
    pile = []
    for i, item in enumerate(job["pile"]):
        words = parts.describe(item["shape"], item["pins"], item["band"])
        label = item["name"] if level == "easy" else "Part %d" % (i + 1)
        pile.append({"index": i, "label": label, "words": words, "art": art.icon(item["shape"], item["pins"], item["band"]),
                     "sorted": run["sorted"].get(i, "")})
    tray = []
    ready = set(solver.moves(fitted, job["needs"], job["follow"]))
    for item in job["pile"]:
        pid = item["part"]
        if pid and pid not in fitted:
            tray.append({"part": pid, "name": item["name"], "words": parts.describe(item["shape"], item["pins"], item["band"]),
                         "art": art.icon(item["shape"], item["pins"], item["band"]), "ready": level == "easy" and pid in ready})
    kept = {job["pile"][i]["part"] for i, to in run["sorted"].items() if to == "keep"}
    slots = [{"name": p["name"], "words": parts.describe(p["shape"], p["pins"], p["band"]), "found": p["id"] in kept,
              "art": "" if level == "hard" else art.icon(p["shape"], p["pins"], p["band"], "icon slot-icon")} for p in job["parts"]]
    sheet = [{"n": i + 1, "text": line["text"], "done": line["a"] in fitted and line["b"] in fitted} for i, line in enumerate(job["lines"])]
    rung = run["rung"]
    hint = ""
    if rung:
        look, say, _move = suggestion(state)
        hint = look if rung == 1 else say
    label = "%s: %d of %d parts fitted." % (job["title"], len(fitted), len(job["parts"]))
    return {"id": job["id"], "title": job["title"], "owner": job["owner"], "kind": parts.KINDS[job["kind"]]["word"], "phase": phase,
            "drawing": art.drawing(job, fitted, outlines=level != "hard", label=label, newest=fitted[-1] if fitted else ""),
            "pile": pile, "tray": tray, "slots": slots, "sheet": sheet, "fitted": [name_of(job, p) for p in fitted],
            "left_to_sort": len(job["pile"]) - len(run["sorted"]), "can_undo": bool(fitted), "tidy": not run["slips"], "unaided": not run["hinted"],
            "hint": hint, "rung": rung, "hint_word": ("Suggestion?", "Tell me the move", "Do it for me")[rung]}


def done(state):
    """The card for the machine just restored."""
    info = state.done
    if not info:
        return None
    job = build.build(info["job"])
    every = [p["id"] for p in job["parts"]]
    notes = []
    notes.append("New on the shelf." if info["first"] and job["crate"] else "Its stars are kept.")
    if info["tidy"]:
        notes.append("Tidy star: not one refused move.")
    if info["unaided"]:
        notes.append("Unaided star: no suggestions.")
    next_id = state.next_job() if job["crate"] else build.ODD_PREFIX + str(state.next_odd())
    return {"id": job["id"], "title": job["title"], "owner": job["owner"], "log": job["log"], "notes": notes, "next": next_id,
            "art": art.drawing(job, every, label="%s, restored and lit." % job["title"], awake=True)}


def board(state):
    current = state.run["job"] if state.run else ""
    out = []
    for crate in jobs.CRATES:
        rows = []
        for job in jobs.JOBS:
            if job["crate"] != crate["id"]:
                continue
            stars = state.shelf.get(job["id"])
            status = "Waiting"
            if stars:
                status = "Restored" + (", tidy" if stars["tidy"] else "") + (", unaided" if stars["unaided"] else "")
            rows.append({"id": job["id"], "title": job["title"], "kind": parts.KINDS[job["kind"]]["word"], "parts": len(job["parts"]),
                         "status": status, "restored": bool(stars), "current": job["id"] == current})
        out.append(dict(crate, jobs=rows, done=sum(1 for r in rows if r["restored"]), total=len(rows)))
    return out


def shelf(state):
    out = []
    for job in jobs.JOBS:
        stars = state.shelf.get(job["id"])
        if not stars:
            continue
        built = build.build(job["id"])
        out.append({"id": job["id"], "title": job["title"], "owner": job["owner"], "log": logs.LOGS.get(job["id"], ""), "tidy": stars["tidy"],
                    "unaided": stars["unaided"], "art": art.drawing(built, [p["id"] for p in built["parts"]], awake=True)})
    return out


def catalogue(state):
    seen = state.seen_parts()
    out = []
    for kind, data in parts.KINDS.items():
        rows = []
        for p in data["parts"]:
            known = "%s:%s" % (kind, p["id"]) in seen
            rows.append({"seen": known, "name": p["name"] if known else "Not met yet", "note": p["note"] if known else "",
                         "art": art.icon(p["shape"], 1 + len(p["name"]) % 3, "plain") if known else ""})
        out.append({"kind": data["word"], "rows": rows, "have": sum(1 for r in rows if r["seen"]), "total": len(rows)})
    return out


def stats(state):
    facts = state.facts()
    return {"shelf": facts["shelf"], "shelf_total": jobs.TOTAL, "logs": facts["logs"], "logs_total": logs.TOTAL, "parts": facts["parts"],
            "parts_total": parts.TOTAL_PARTS, "odd": state.odd_count, "next_job": state.next_job(), "next_odd": state.next_odd()}


def achievement_rows(state):
    facts = state.facts()
    return {"achievements": achievements.view(facts), "achievements_summary": achievements.summary(facts),
            "goals": achievements.next_goals(facts)}
