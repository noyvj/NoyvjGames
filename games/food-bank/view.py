"""Food Bank -- turns the state into everything the page draws (plain dictionaries of words, numbers and SVG)."""

import achievements
import foods
import goals
import hints
import households
import info
import model
import render
import state
import voices
import weeks


def _money(n):
    return "$%d" % n


def _stock(week, plan, day):
    """Donated lots in date on `day` with what is left of each after the boxes on the board."""
    left = model.allocate(week, plan)["left"]
    return [(food, left[i], until) for i, (food, _qty, arrive, until) in enumerate(week["lots"]) if arrive <= day <= until]


def _days(week, plan, day):
    spend = model.allocate(week, plan)["spend"]
    load = model.van_load(week, plan)
    out = []
    for n in range(1, 8):
        here = [f["id"] for f in week["families"] if n in f["days"]]
        booked = [households.BY_ID[h]["name"] for h in model.order(week, plan) if plan[h]["day"] == n]
        arriving = [{"name": foods.BY_ID[f]["name"], "qty": q, "until": model.DAYS[u - 1]} for f, q, a, u in week["lots"] if a == n]
        out.append({"n": n, "name": model.DAYS[n - 1], "short": model.DAYS[n - 1][:3], "current": n == day, "money_in": week["income"][n - 1],
                    "spent": spend[n - 1], "left": model.money_by(week, n) - sum(spend[:n]), "van_used": load[n - 1], "van": week["van"],
                    "booked": booked, "reachable": len(here), "arriving": arriving})
    return out


def _family(week, plan, family, result, day, donated):
    hid = family["id"]
    house = households.BY_ID[hid]
    box = plan.get(hid)
    packed = box["items"] if box else []
    core, wants = model.needs_of(family, packed)
    level = result["status"][hid]
    load = model.van_load(week, plan)
    days = []
    for n in sorted(family["days"]):
        mode = family["days"][n]
        full = mode == "van" and load[n - 1] >= week["van"] and not (box and box["day"] == n)
        days.append({"day": n, "name": model.DAYS[n - 1], "mode": "Van" if mode == "van" else "Collects", "chosen": bool(box) and box["day"] == n,
                     "full": full})
    counts = {}
    for index, food in enumerate(packed):
        lot = donated.get(hid, [])[index][1] if hid in donated else None
        entry = counts.setdefault(food, {"item": food, "name": foods.BY_ID[food]["name"], "count": 0, "donated": 0, "bought": 0})
        entry["count"] += 1
        entry["donated" if lot is not None else "bought"] += 1
    needs = [{"label": foods.GROUP_NAMES[g], "have": have, "need": need, "met": have >= need} for g, have, need in core]
    wishes = [{"label": foods.WANT_SHORT[w], "have": have, "need": need, "met": bool(have)} for w, have, need in wants]
    marks = [foods.DIETS[d][0] for d in house["diets"]]
    if not house["cooker"]:
        marks.append("No cooker")
    if not house["fridge"]:
        marks.append("No fridge")
    return {"id": hid, "name": house["name"], "people": house["people"], "line": house["line"], "marks": marks, "days": days,
            "day": box["day"] if box else 0, "today": day in family["days"], "box": list(counts.values()), "size": len(packed), "needs": needs,
            "wants": wishes, "status": level, "status_word": model.STATUS_WORDS[level] if packed else "No box yet",
            "status_mark": model.STATUS_MARKS[level] if packed else "·"}


def _shelf(week, plan, family, day):
    """Every food, for the household whose box is being packed, on the day it would be delivered."""
    house = households.BY_ID[family["id"]]
    box = plan.get(family["id"])
    on = box["day"] if box else (day if day in family["days"] else min(family["days"]))
    stock = {}
    for food, left, until in _stock(week, plan, on):
        if left:
            stock[food] = (stock.get(food, (0, 0))[0] + left, until)
    groups = []
    for group in foods.GROUPS:
        rows = []
        for fid in foods.ORDER:
            food = foods.BY_ID[fid]
            if food["group"] != group:
                continue
            why = foods.blocked(house, food)
            helps = [foods.WANT_SHORT[w] for w in food["wants"] if w in family["wants"]]
            free = stock.get(fid, (0, 0))
            rows.append({"id": fid, "name": food["name"], "price": food["price"], "portions": food["portions"], "chips": foods.chips(food),
                         "blocked": why, "donated": free[0], "until": model.DAYS[free[1] - 1] if free[0] else "", "helps": helps})
        rows.sort(key=lambda r: (bool(r["blocked"]), 0 if r["donated"] else 1))
        groups.append({"id": group, "name": foods.GROUP_NAMES[group], "rows": rows})
    return {"family": family["id"], "name": house["name"], "day": on, "day_name": model.DAYS[on - 1], "groups": groups}


def _seasons(s):
    done = s.done()
    out = []
    for number, season in enumerate(weeks.SEASONS):
        opened = weeks.is_open(number, done)
        rows = [{"id": w["id"], "number": w["number"], "name": w["name"], "stamp": s.stamps.get(w["id"], 0),
                 "stamp_name": model.STAMP_NAMES[s.stamps.get(w["id"], 0)], "current": w["id"] == s.current} for w in season["weeks"]]
        lock = "" if opened else "Opens when %d weeks of %s are covered (%d so far)." % (
            weeks.NEED_TO_OPEN, weeks.SEASONS[number - 1]["name"], weeks.covered_in(number - 1, done))
        out.append({"number": number + 1, "name": season["name"], "intro": season["intro"], "open": opened, "lock": lock, "weeks": rows,
                    "done": weeks.covered_in(number, done), "total": len(rows)})
    return out


def _book(s):
    out = []
    for person in households.PEOPLE:
        volunteer = person["kind"] == "volunteer"
        times = s.shift_weeks(person["id"]) if volunteer else s.served_weeks(person["id"])
        if not times:
            out.append({"id": person["id"], "kind": person["kind"], "met": False})
            continue
        shown = [note for note, at in zip(person["notes"], households.NOTE_AT) if times >= at]
        out.append({"id": person["id"], "kind": person["kind"], "met": True, "name": person["name"],
                    "about": "Volunteer: %s" % person["role"] if volunteer else person["line"], "times": times, "notes": shown,
                    "more": len(person["notes"]) - len(shown)})
    return out


def build(s, day, selected, level, message="", ok=True):
    week = weeks.BY_ID[s.current]
    plan = s.plan()
    result = model.judge(week, plan)
    donated = model.allocate(week, plan)["boxes"]
    family = model.family_in(week, selected) or week["families"][0]
    ladder = hints.view(week, plan, result, min(s.rungs.get(week["id"], 0), hints.TOP_RUNG[level]), level)
    season_list = _seasons(s)
    value = achievements.facts(s)
    done = s.done()
    spent = result["cost"]
    best = s.stamps.get(week["id"], 0)
    totals = {"covered": len(done), "full": value["full"], "total": weeks.TOTAL, "families": value["families"],
              "households": len(households.HOUSEHOLDS), "meals": value["meals"], "tally": s.tally, "people": value["people"],
              "people_total": len(households.PEOPLE), "percent": int(100 * len(done) / weeks.TOTAL)}
    helper = households.BY_ID.get(week["volunteer"]) or next(v for v in households.VOLUNTEERS if v["id"] == week["volunteer"])
    return {
        "ok": ok, "message": message,
        "week": {"id": week["id"], "name": week["name"], "season": week["season"] + 1, "number": week["number"],
                 "season_name": weeks.SEASONS[week["season"]]["name"], "volunteer": "%s %s this week." % (helper["name"], helper["role"]),
                 "money": state.budget(week), "spent": spent, "left": state.budget(week) - spent, "par": week["par"], "van": week["van"],
                 "day": day, "days": _days(week, plan, day), "stamp": result["stamp"], "stamp_name": model.STAMP_NAMES[result["stamp"]],
                 "best": best, "best_name": model.STAMP_NAMES[best], "boxes": len(plan), "can_clear": bool(plan)},
        "families": [_family(week, plan, f, result, day, donated) for f in week["families"]],
        "selected": family["id"], "shelf": _shelf(week, plan, family, day), "review": voices.review(week, plan, result),
        "room": render.storeroom(week, plan, result, day, family["id"], _stock(week, plan, day), ladder["ghost"]),
        "hint": ladder, "seasons": season_list, "totals": totals,
        "wall": render.wall(weeks.SEASONS, s.stamps, [i for i, x in enumerate(season_list) if x["open"]],
                            "Pantry Wall: %d of %d weeks covered, %d Full weeks." % (len(done), weeks.TOTAL, value["full"])),
        "book": _book(s), "goals": goals.next_goals(value), "info": info.view(), "achievements": achievements.view(value),
        "achievements_summary": achievements.summary(value), "difficulty": level}
