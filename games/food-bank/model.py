"""Food Bank -- the rules. A week: households, days they can be reached, donated lots with a last good day, money that arrives day by day and a van
with room for a few boxes a day.

A plan is {household id: {"day": 1..7, "items": [food ids]}}. Packing a food uses a donated one if one is in date on the box's day (the one that goes
off soonest first), otherwise it is bought from the shop with the money that has arrived by that day. Unused money carries over."""

import foods
import households

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
BOX_LIMIT = 12
SHORT, MOSTLY, MET = 0, 1, 2
STATUS_WORDS = {SHORT: "Short", MOSTLY: "Mostly", MET: "Met"}
STATUS_MARKS = {SHORT: "✕", MOSTLY: "≈", MET: "✓"}
NONE, COVERED, FULL, PAR = 0, 1, 2, 3
STAMP_NAMES = {NONE: "Not covered yet", COVERED: "Covered", FULL: "Full week", PAR: "Full week at par"}


def family_in(week, hid):
    for family in week["families"]:
        if family["id"] == hid:
            return family
    return None


def order(week, plan):
    """Household ids of the boxes in packing order: by day, then by card order."""
    cards = [f["id"] for f in week["families"]]
    return sorted((h for h in plan if h in cards), key=lambda h: (plan[h]["day"], cards.index(h)))


def allocate(week, plan):
    """Which packed foods are donated and which bought. Returns {"boxes": {hid: [(food, lot index or None)]}, "spend": [per day],
    "left": [units left in each lot]}."""
    left = [lot[1] for lot in week["lots"]]
    spend = [0] * 7
    boxes = {}
    for hid in order(week, plan):
        day = plan[hid]["day"]
        out = []
        for food in plan[hid]["items"]:
            best = None
            for index, (lot_food, _qty, arrive, until) in enumerate(week["lots"]):
                if lot_food == food and left[index] and arrive <= day <= until and (best is None or until < week["lots"][best][3]):
                    best = index
            if best is None:
                spend[day - 1] += foods.BY_ID[food]["price"]
            else:
                left[best] -= 1
            out.append((food, best))
        boxes[hid] = out
    return {"boxes": boxes, "spend": spend, "left": left}


def money_by(week, day):
    return sum(week["income"][:day])


def short_day(week, spend):
    """The first day (1..7) by which more has been spent than has arrived, or 0."""
    total = 0
    for day in range(1, 8):
        total += spend[day - 1]
        if total > money_by(week, day):
            return day
    return 0


def van_load(week, plan):
    load = [0] * 7
    for hid, box in plan.items():
        family = family_in(week, hid)
        if family and family["days"].get(box["day"]) == "van":
            load[box["day"] - 1] += 1
    return load


def problem(week, plan):
    """"" when the whole plan is allowed, else why not (in plain words)."""
    for hid, box in plan.items():
        family = family_in(week, hid)
        if family is None:
            return "That household is not on this week's list."
        if box["day"] not in family["days"]:
            return "%s cannot be reached on %s." % (households.BY_ID[hid]["name"], DAYS[box["day"] - 1])
        if len(box["items"]) > BOX_LIMIT:
            return "A box holds %d things at most." % BOX_LIMIT
        for food in box["items"]:
            why = foods.blocked(households.BY_ID[hid], foods.BY_ID[food])
            if why:
                return why
    load = van_load(week, plan)
    for day in range(7):
        if load[day] > week["van"]:
            return "The van is full on %s: it takes %d box%s a day." % (DAYS[day], week["van"], "" if week["van"] == 1 else "es")
    day = short_day(week, allocate(week, plan)["spend"])
    if day:
        return "There is not enough money by %s." % DAYS[day - 1]
    return ""


def needs_of(family, packed):
    """(core rows, want rows) for the foods in one box. A row is (key, have, need)."""
    have = {g: 0 for g in foods.CORE}
    wanted = set()
    for food in packed:
        entry = foods.BY_ID[food]
        if entry["group"] in have:
            have[entry["group"]] += entry["portions"]
        wanted.update(entry["wants"])
    core = [(g, have[g], family["need"][g]) for g in foods.CORE]
    wants = [(w, 1 if w in wanted else 0, 1) for w in family["wants"]]
    return core, wants


def status(family, box):
    if not box or not box["items"]:
        return SHORT
    core, wants = needs_of(family, box["items"])
    if any(have < need for _k, have, need in core):
        return SHORT
    return MET if all(have for _k, have, _n in wants) else MOSTLY


def judge(week, plan):
    """{"status": {hid: level}, "stamp": 0..3, "cost": money spent, "portions": core portions packed}. A plan the rules refuse earns nothing."""
    levels = {f["id"]: status(f, plan.get(f["id"])) for f in week["families"]}
    cost = sum(allocate(week, plan)["spend"])
    portions = sum(foods.BY_ID[x]["portions"] for box in plan.values() for x in box["items"])
    stamp = NONE
    if not problem(week, plan):
        if all(v == MET for v in levels.values()):
            stamp = PAR if cost <= week["par"] else FULL
        elif all(v >= MOSTLY for v in levels.values()):
            stamp = COVERED
    return {"status": levels, "stamp": stamp, "cost": cost, "portions": portions}


def clean(week, saved):
    """A saved plan, keeping only what the rules allow (box by box, food by food), in a fixed order."""
    plan = {}
    if not isinstance(saved, dict):
        return plan
    for family in week["families"]:
        hid = family["id"]
        box = saved.get(hid)
        if not isinstance(box, dict):
            continue
        day = box.get("day")
        if isinstance(day, bool) or not isinstance(day, int) or day not in family["days"]:
            continue
        kept = []
        listed = box.get("items")
        for food in (listed if isinstance(listed, list) else [])[:BOX_LIMIT]:
            if isinstance(food, str) and food in foods.BY_ID:
                trial = dict(plan)
                trial[hid] = {"day": day, "items": kept + [food]}
                if not problem(week, trial):
                    kept.append(food)
        trial = dict(plan)
        trial[hid] = {"day": day, "items": kept}
        if not problem(week, trial):
            plan[hid] = {"day": day, "items": kept}
    return plan


def greedy(week):
    """The obvious plan: take the households in card order, book each on its first open day, and pick the cheapest food for each need. Used to show
    that the planning matters (in the starred weeks it leaves somebody short)."""
    plan = {}
    for family in week["families"]:
        hid = family["id"]
        house = households.BY_ID[hid]
        for day in sorted(family["days"]):
            plan[hid] = {"day": day, "items": []}
            if not problem(week, plan):
                break
            del plan[hid]
        if hid not in plan:
            continue
        allowed = [f for f in foods.ORDER if not foods.blocked(house, foods.BY_ID[f])]
        for kind, key in [("core", g) for g in foods.CORE] + [("want", w) for w in family["wants"]]:
            while True:
                core, wants = needs_of(family, plan[hid]["items"])
                rows = core if kind == "core" else wants
                if all(have >= need for k, have, need in rows if k == key):
                    break
                helpers = [f for f in allowed if (foods.BY_ID[f]["group"] == key if kind == "core" else key in foods.BY_ID[f]["wants"])]
                options = []
                for food in helpers:
                    trial = dict(plan)
                    trial[hid] = {"day": day, "items": plan[hid]["items"] + [food]}
                    if problem(week, trial):
                        continue
                    added = sum(allocate(week, trial)["spend"]) - sum(allocate(week, plan)["spend"])
                    options.append((added / max(1, foods.BY_ID[food]["portions"]), foods.ORDER.index(food), food))
                if not options:
                    break
                plan[hid]["items"].append(min(options)[2])
    return plan
