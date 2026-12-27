"""Orbital Postmaster -- everything the page draws, worked out from the state. Nothing here changes the game."""

import achievements
import art
import network
import rounds
import sim
import state as states

LEVELS = ("easy", "normal", "hard")
NOTES = {"easy": "The plan shows fuel, the chute and what happens at each stop before you launch.",
         "normal": "The plan shows fuel and hop numbers. The chute stays a secret until you launch.",
         "hard": "The plan shows lane costs only. Keep your own count, then launch."}


def letter(pid):
    return chr(65 + pid)


def levels(current):
    return [{"id": i, "word": i.title(), "current": i == current, "note": NOTES[i]} for i in LEVELS]


def _parcel(rnd, pid):
    p = sim.parcel(rnd, pid)
    return {"id": pid, "letter": letter(pid), "name": p["name"], "tag": p["tag"],
            "from": network.BY_ID[p["from"]]["name"], "to": network.BY_ID[p["to"]]["name"]}


def _station(sid):
    st = network.BY_ID[sid]
    return {"id": sid, "name": st["name"], "kind": st["kind"], "kind_name": network.KINDS[st["kind"]][0], "rule": network.KINDS[st["kind"]][1],
            "mark": art.mark(st["kind"], 26)}


def _stops(rnd, bench, level):
    """The plan with what the chosen difficulty lets it say. The preview flies the real rules."""
    tug = sim.Tug(rnd)
    out, broken = [], ""
    for index, (station, loads) in enumerate(bench["stops"]):
        previous = bench["stops"][index - 1][0] if index else None
        frame = None
        if not broken:
            frame = sim.step(rnd, tug, index, station, loads)
            if frame["fail"]:
                broken = frame["fail"][1]
        row = {"index": index, "station": station, "name": network.BY_ID[station]["name"],
               "kind_name": network.KINDS[network.BY_ID[station]["kind"]][0], "cost": sim.lane_cost(rnd, previous, station) if index else 0,
               "chips": []}
        for p in rnd["parcels"]:
            if p["from"] != station:
                continue
            on = p["id"] in loads
            if level == "easy" and not on and frame and (p["id"] in frame["done"] or p["id"] in frame["hold"]):
                continue
            row["chips"].append(dict(_parcel(rnd, p["id"]), on=on, order=loads.index(p["id"]) + 1 if on else 0))
        if level != "hard" and frame:
            row["hop"] = frame["hop"]
            if not frame["fail"]:
                row["fuel"] = frame["fuel"]
        if level == "easy" and frame:
            row["hold"] = [letter(p) for p in frame["hold"]]
            row["events"] = frame["events"] if not frame["fail"] else []
        if level == "easy" and broken and frame and frame["fail"]:
            row["problem"] = broken
        out.append(row)
    return out


def desk(game, level):
    bench = game.bench
    if not bench:
        return None
    rnd = game.round
    stops = bench["stops"]
    here = stops[-1][0]
    nexts = [dict(_station(s), cost=c) for s, c in sim.neighbours(rnd, here)] if len(stops) <= sim.MAX_HOPS else []
    spent = sum(sim.lane_cost(rnd, a[0], b[0]) for a, b in zip(stops, stops[1:]))
    sector = next((s for s in rounds.SECTORS if s[0] == rnd["sector"]), None)
    return {"id": rnd["id"], "title": rnd["title"], "sector": sector[1] if sector else "Night Post",
            "blurb": sector[2] if sector else "A generated round: the same number is always the same round.",
            "map": art.map_svg(rnd, stops, [n["id"] for n in nexts], here), "pos": dict(zip(rnd["stations"], rnd["pos"])),
            "tank": rnd["tank"], "cap": rnd["cap"], "par": rnd["par"], "lane_fuel": spent,
            "parcels": [_parcel(rnd, p["id"]) for p in rnd["parcels"]], "stations": [_station(s) for s in rnd["stations"]],
            "lanes": [{"a": a, "b": b, "cost": cost, "oneway": bool(oneway)} for a, b, cost, oneway in rnd["lanes"]],
            "stops": _stops(rnd, bench, level), "next": nexts, "failed": bench["failed"], "rung": bench["rung"], "hinted": bench["hinted"]}


def replay(rnd, stops, frames, tug, success):
    """The run, stop by stop, with its report. Built by launch() before the plan leaves the desk."""
    pos = dict(zip(rnd["stations"], rnd["pos"]))
    out = []
    for f in frames:
        out.append({"index": f["index"], "station": f["at"], "name": network.BY_ID[f["at"]]["name"], "pos": pos[f["at"]], "fuel": f["fuel"],
                    "tank": rnd["tank"], "hold": [_parcel(rnd, p) for p in f["hold"]], "delivered": [letter(p) for p in f["delivered"]],
                    "events": f["events"] if not f["fail"] else f["events"] + [f["fail"][1]], "failed": bool(f["fail"]),
                    "left": len(rnd["parcels"]) - len(f["done"])})
    left, fail = [], None
    if not success:
        if frames[-1]["fail"]:
            fail = {"text": frames[-1]["fail"][1], "stop": frames[-1]["index"]}
        left = [sim.why_left(rnd, stops, frames, p["id"]) for p in rnd["parcels"] if p["id"] not in tug.done]
    return {"success": success, "title": rnd["title"], "map": art.map_svg(rnd, stops[:1], [], rnd["home"]), "frames": out, "fail": fail,
            "left": left, "spent": tug.spent, "par": rnd["par"], "route": [pos[f["at"]] for f in frames]}


def done(game):
    result = game.done
    if not result:
        return None
    rnd = states.round_for(result["id"])
    night = states.night_number(result["id"]) is not None
    seals = [w for w, on in (("Thrifty", result["thrifty"]), ("Unaided", result["unaided"])) if on]
    notes = ["%d fuel used; the fewest possible is %d." % (result["spent"], rnd["par"]),
             "Seals earned: %s." % " and ".join(seals) if seals else "No seal this time. The round is still yours; try it again whenever you like."]
    if rnd["note"]:
        notes.insert(0, "“%s”" % rnd["note"])
    return {"id": result["id"], "title": rnd["title"], "notes": notes, "first": result["first"],
            "postmark": "" if night else art.postmark(rnd, True), "new": [_station(s) for s in result["new"]]}


def board(game):
    out = []
    current = game.bench["id"] if game.bench else None
    for sid, title, blurb in rounds.SECTORS:
        rows = []
        for r in rounds.ROUNDS:
            if r["sector"] != sid:
                continue
            seals = game.delivered.get(r["id"])
            status = "Not delivered"
            if seals:
                words = [w for w in ("thrifty", "unaided") if seals.get(w)]
                status = "Delivered" + (" · " + ", ".join(words) if words else "")
            rows.append({"id": r["id"], "title": r["title"], "status": status, "delivered": bool(seals), "current": r["id"] == current,
                         "size": "%d parcels" % len(r["parcels"])})
        out.append({"id": sid, "title": title, "blurb": blurb, "rounds": rows, "done": sum(1 for r in rows if r["delivered"]), "total": len(rows)})
    return out


def album(game):
    out = []
    for sid, title, _blurb in rounds.SECTORS:
        cards = []
        for r in rounds.ROUNDS:
            if r["sector"] != sid:
                continue
            seals = game.delivered.get(r["id"])
            cards.append({"id": r["id"], "title": r["title"], "got": seals is not None, "art": art.postmark(r, seals is not None),
                          "note": r["note"] if seals is not None else "",
                          "seals": [w.title() for w in ("thrifty", "unaided") if seals and seals.get(w)]})
        out.append({"sector": title, "cards": cards, "have": sum(1 for c in cards if c["got"]), "total": len(cards)})
    return out


def register(game):
    rows = []
    for sid in network.IDS:
        st = network.BY_ID[sid]
        met = sid in game.met
        rows.append({"id": sid, "name": st["name"], "kind_name": network.KINDS[st["kind"]][0], "kind": st["kind"], "met": met,
                     "mark": art.mark(st["kind"], 44), "rule": network.KINDS[st["kind"]][1],
                     "keeper": st["keeper"] if met else "", "line": st["line"] if met else ""})
    return rows


def stats(game):
    facts = game.facts()
    return {"delivered": facts["rounds"], "rounds": len(rounds.ROUNDS), "met": facts["stations"], "stations": len(network.IDS),
            "thrifty": facts["thrifty"], "unaided": facts["unaided"], "night": facts["night"], "next_round": game.next_round(),
            "next_night": game.next_night()}


def achievement_rows(game):
    facts = game.facts()
    return {"achievements": achievements.view(facts), "achievements_summary": achievements.summary(facts),
            "goals": achievements.next_goals(facts)}
