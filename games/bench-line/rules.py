"""Robot Line: choose stations along a belt and share out the jobs so the product is made at the lowest cost. The rules module
shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"belt": [{"kind": station kind, "jobs": [job ids]}, ...]} from the start of the belt to its end. The mechanics are in balance.py."""

import balance
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "product", "products"
REWARD_TITLE, REWARD_TITLE_ONE = "Robot parts", "Off the belt"
BEST_WORDS = "at the lowest cost"

LABELS = {
    "first_solve": "First Off the Line", "five_solves": "Line Hand", "one_chapter": "A Full Shift", "half_way": "Half a Robot",
    "all_solved": "Master of the Line", "own_hands": "By Eye", "second_opinion": "Second Opinion", "best_one": "Lean Line",
    "best_ten": "Ten Lean Lines", "best_all": "Not a Coin Spare", "helper": "It Walks",
}
ABOUT = {
    "framing": "Piece by piece, a helper is being built. Set up the stations along the belt, give each one its jobs, and spend as little as you can. The helper is invented.",
    "how": [
        "Add stations to the belt, then pick a job and put it on a station.",
        "A station does only the kinds of job it lists, and only as much work as its capacity.",
        "A job that needs another must be on the same station or a later one. Jobs that break this are marked.",
        "The belt holds a limited number of stations. Every station costs, whether it is busy or not.",
        "The product is finished when every job is placed and nothing is marked. The lowest cost is the best result.",
    ],
    "pledge": ["Nothing is timed: capacity is a size, not a clock.", "Coins are a score: there is nothing to run out of.",
               "No luck: every product is checked by trying every way to fill the belt.", "Every product is open from the start."],
}


def _last_built(workshop):
    last = workshop.levels[-1]["id"]
    return 1 if last in workshop.solved_ids else 0


EXTRA = [("helper", "Finish the first walking helper.", 1, _last_built)]


def _pack(belt):
    return {"belt": [{"kind": s["kind"], "jobs": list(s["jobs"])} for s in belt]}


def start(level):
    return {"belt": []}


def solved(level, work):
    return balance.complete(level, work["belt"])


def score(level, work):
    return balance.cost(level, work["belt"])


def par(level):
    return balance.cost(level, level["solution"])


def score_words(level, work):
    return "This belt costs %d. The cheapest possible is %d." % (score(level, work), par(level))


def _job_name(level, jid):
    return balance.job(level, jid)["name"].lower()


def move(level, work, request):
    do, belt = request.get("do"), _pack(work["belt"])["belt"]
    at, jid = request.get("at"), request.get("job")
    if do == "add":
        kid = request.get("kind")
        if not isinstance(kid, str) or kid not in [k["id"] for k in level["kinds"]]:
            return None, "There is no such station."
        if len(belt) >= level["belt"]:
            return None, "The belt is full. Take a station off first."
        belt.append({"kind": kid, "jobs": []})
        return {"belt": belt}, "%s added as station %d." % (balance.kind(level, kid)["name"], len(belt))
    if do in ("assign", "unassign"):
        if not isinstance(jid, str) or jid not in [j["id"] for j in level["jobs"]]:
            return None, "There is no such job."
        was = balance.placed(belt).get(jid)
        if do == "unassign":
            if was is None:
                return None, "That job is not on the belt."
            belt[was]["jobs"].remove(jid)
            return {"belt": belt}, "Took back: %s." % _job_name(level, jid)
        if type(at) is not int or not 0 <= at < len(belt):
            return None, "There is no such station."
        station = balance.kind(level, belt[at]["kind"])
        if balance.job(level, jid)["skill"] not in station["skills"]:
            return None, "A %s cannot do %s work." % (station["name"].lower(), balance.job(level, jid)["skill"])
        if was == at:
            return None, "That job is already there."
        if was is not None:
            belt[was]["jobs"].remove(jid)
        belt[at]["jobs"].append(jid)
        return {"belt": belt}, "%s on station %d." % (balance.job(level, jid)["name"], at + 1)
    if type(at) is not int or not 0 <= at < len(belt):
        return None, "There is no such station."
    if do == "remove":
        gone = belt.pop(at)
        return {"belt": belt}, "%s taken off the belt." % balance.kind(level, gone["kind"])["name"]
    by = request.get("by")
    if do == "shift" and type(by) is int and by in (1, -1) and 0 <= at + by < len(belt):
        belt[at], belt[at + by] = belt[at + by], belt[at]
        return {"belt": belt}, "Station moved."
    return None, "There is no such move."


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"belt"} or not isinstance(data["belt"], list) or len(data["belt"]) > level["belt"]:
        return None
    kinds = {k["id"]: k for k in level["kinds"]}
    jobs = {j["id"]: j for j in level["jobs"]}
    seen = set()
    for s in data["belt"]:
        if not isinstance(s, dict) or set(s) != {"kind", "jobs"} or not isinstance(s["kind"], str) or s["kind"] not in kinds or not isinstance(s["jobs"], list):
            return None
        for jid in s["jobs"]:
            if not isinstance(jid, str) or jid not in jobs or jid in seen or jobs[jid]["skill"] not in kinds[s["kind"]]["skills"]:
                return None
            seen.add(jid)
    return _pack(data["belt"])


def answer(level, work):
    return _pack(level["solution"])


def _station_words(level, s):
    return "%s (%s)" % (balance.kind(level, s["kind"])["name"], ", ".join(_job_name(level, j) for j in s["jobs"]))


def hint(level, work):
    plan, belt = level["solution"], work["belt"]
    whole = "A cheapest belt: %s." % "; then ".join(_station_words(level, s) for s in plan)
    if solved(level, work) and score(level, work) <= par(level):
        return {"nudge": "This is as cheap as it gets.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    left = len(level["jobs"]) - len(balance.placed(belt))
    if balance.early(level, belt):
        jid, need = balance.early(level, belt)[0]
        nudge = "%s needs %s done first." % (balance.job(level, jid)["name"], _job_name(level, need))
    elif balance.over(level, belt):
        nudge = "Station %d has more work than it can hold." % (balance.over(level, belt)[0] + 1)
    elif left:
        nudge = "%d job%s still to place. Start with the jobs that need nothing." % (left, "" if left == 1 else "s")
    else:
        nudge = "Everything is placed. A cheaper set of stations exists."
    at = 0
    while at < min(len(belt), len(plan)) and belt[at]["kind"] == plan[at]["kind"] and sorted(belt[at]["jobs"]) == sorted(plan[at]["jobs"]):
        at += 1
    if at < len(plan):
        words = "In a cheapest belt, station %d is a %s." % (at + 1, _station_words(level, plan[at]))
        marks = {"jobs": list(plan[at]["jobs"]), "at": at, "kind": plan[at]["kind"]}
    else:
        words, marks = "A cheapest belt stops after station %d: take the others off." % len(plan), {"at": at}
    return {"nudge": nudge, "hint": words, "answer": whole, "marks": marks}


def status(level, work):
    belt = work["belt"]
    left = len(level["jobs"]) - len(balance.placed(belt))
    wrong = len(balance.early(level, belt)) + len(balance.over(level, belt))
    if not left and not wrong:
        return "Every job is placed. The belt runs."
    return "%d job%s to place%s." % (left, "" if left == 1 else "s", ", %d problem%s marked" % (wrong, "" if wrong == 1 else "s") if wrong else "")


def board(level, work, marks):
    belt = work["belt"]
    early = balance.early(level, belt)
    over = balance.over(level, belt)
    where = balance.placed(belt)

    def view(jid):
        j = balance.job(level, jid)
        return {"id": jid, "name": j["name"], "skill": j["skill"], "work": j["work"], "needs": [balance.job(level, n)["name"] for n in level["after"].get(jid, [])],
                "early": any(a == jid for a, _ in early)}

    stations = []
    for at, s in enumerate(belt):
        k = balance.kind(level, s["kind"])
        stations.append({"name": k["name"], "skills": k["skills"], "capacity": k["capacity"], "cost": k["cost"], "load": balance.load(level, s), "over": at in over,
                         "jobs": [view(j) for j in s["jobs"]], "takes": [j["id"] for j in level["jobs"] if j["skill"] in k["skills"]]})
    return {"stations": stations, "tray": [view(j["id"]) for j in level["jobs"] if j["id"] not in where],
            "kinds": [dict(k, skills=list(k["skills"])) for k in level["kinds"]], "belt": level["belt"], "cost": score(level, work),
            "made": len(where), "jobs": len(level["jobs"]), "done": solved(level, work), "marks": marks}
