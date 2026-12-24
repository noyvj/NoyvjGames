"""Housing Board -- the judges. Pure functions: no DOM, no clock, no luck.

A round (rounds.build) has `homes` (dicts from homes.py), `households` (dicts from people.py plus this round's `need` and `months`), `held` (home ids
that may stand empty), `chapter` (0 to 4) and `spare` (the most spare bedrooms Finance accepts from chapter 3 on). An assignment is {home id:
household id}; a home not listed stays empty.

judge() gives each of the five voices a level and one plain reason ending in the rule that decided it."""

from voices import VOICE_IDS

CONCERNED, MIXED, PLEASED = 0, 1, 2
LEVEL_WORDS = ("Concerned", "Mixed", "Pleased")
LEVEL_MARKS = ("▼", "◆", "▲")
SETTLED, GOOD_FIT, COMMON = 1, 2, 3
STAMP_NAMES = {0: "Not settled", 1: "Settlement", 2: "Good Fit", 3: "Common Ground"}
STAMP_MARKS = {0: "○", 1: "●", 2: "◆", 3: "★"}
TONIGHT, HIGH, STANDARD = 3, 2, 1
NEED_WORDS = {3: "Needs a safe place tonight", 2: "High need", 1: "Waiting"}
LONG_GAP = 12
FIT_VOICES = 3


def fits(home, household):
    """Enough bedrooms, and step-free if they need it."""
    return home["beds"] >= household["beds"] and (home["step"] or not household["step"])


def can_take(home, household):
    return fits(home, household) and home["rent"] <= household["rent"]


def clean(round_, data):
    """A safe assignment from saved or typed data: real homes and households of this round, each household at most once."""
    out, used = {}, set()
    if isinstance(data, dict):
        people = {h["id"] for h in round_["households"]}
        for home in round_["homes"]:
            who = data.get(home["id"])
            if isinstance(who, str) and who in people and who not in used:
                out[home["id"]] = who
                used.add(who)
    return out


def _pairs(round_, assignment):
    by_id = {h["id"]: h for h in round_["households"]}
    placed = [(home, by_id[assignment[home["id"]]]) for home in round_["homes"] if home["id"] in assignment]
    housed = set(assignment.values())
    waiting = [h for h in round_["households"] if h["id"] not in housed]
    return placed, waiting


def _voids(round_, assignment, waiting):
    """Empty homes that may not be held, with someone on the list who could live there."""
    out = []
    for home in round_["homes"]:
        if home["id"] in assignment or home["id"] in round_["held"]:
            continue
        who = next((h for h in waiting if can_take(home, h)), None)
        if who:
            out.append((home, who))
    return out


def _tenants(round_, placed, waiting, voids):
    for home, h in placed:
        if home["beds"] < h["beds"]:
            return CONCERNED, "Too few bedrooms for %s: %s has %d and they need %d. Rule: nobody is housed in too few bedrooms." % (
                h["name"], home["name"], home["beds"], h["beds"])
    for h in waiting:
        if h["need"] == TONIGHT:
            home = next((x for x in round_["homes"] if can_take(x, h)), None)
            if home:
                return CONCERNED, "%s: a safe place is needed tonight and there is none yet, though %s would suit. Rule: tonight comes first." % (
                    h["name"], home["name"])
    if voids:
        home, who = voids[0]
        return CONCERNED, "%s stands empty while %s could live there. Rule: no empty home while someone waits." % (home["name"], who["name"])
    for h in waiting:
        if h["need"] == HIGH:
            for home, other in placed:
                if other["need"] == STANDARD and can_take(home, h):
                    return MIXED, "%s has high need and waits while %s got %s, which would have suited. Rule: higher need first." % (
                        h["name"], other["name"], home["name"])
    return PLEASED, "Everyone most in need is looked after, and nobody is squeezed. Rule: need and urgency first."


def _access(round_, placed, waiting, voids):
    for home, h in placed:
        if h["step"] and not home["step"]:
            return CONCERNED, "%s cannot manage stairs, and %s has them. Rule: no one who needs step-free goes up stairs." % (h["name"], home["name"])
    for home, h in placed:
        if home["step"] and not h["step"]:
            other = next((w for w in waiting if w["step"] and can_take(home, w)), None)
            if other:
                return CONCERNED, "%s is step-free and went to %s, while %s waits and needs it. Rule: level homes to those who need them." % (
                    home["name"], h["name"], other["name"])
    for w in waiting:
        if w["step"]:
            return MIXED, "%s needs a step-free home and is still waiting. Rule: level homes to those who need them." % w["name"]
    return PLEASED, "Every household that needs a level doorway has one, or nobody does. Rule: level homes to those who need them."


def spare_rooms(placed):
    return sum(max(0, home["beds"] - h["beds"]) for home, h in placed)


def _finance(round_, placed, waiting, voids):
    for home, h in placed:
        if home["rent"] > h["rent"]:
            return CONCERNED, "%s asks more rent than %s can pay. Rule: nobody is set a rent above their limit." % (home["name"], h["name"])
    strict = round_["chapter"] >= 3
    if strict and voids:
        home, who = voids[0]
        return CONCERNED, "%s earns nothing while %s could take it. Rule: an empty home costs money." % (home["name"], who["name"])
    if strict and spare_rooms(placed) > round_["spare"]:
        return CONCERNED, "The filled homes have %d spare bedrooms and only %d can be paid for. Rule: the spare bedroom limit." % (
            spare_rooms(placed), round_["spare"])
    if voids:
        home, who = voids[0]
        return MIXED, "%s earns nothing while %s could take it. Rule: watch the cost of empty homes." % (home["name"], who["name"])
    for home, h in placed:
        if home["beds"] - h["beds"] >= 2:
            return MIXED, "%s has two or more bedrooms %s will not use. Rule: spare space costs money to run." % (home["name"], h["name"])
    return PLEASED, "Every rent is within reach and nothing is wasted. Rule: rents within reach, costs kept low."


def _landlords(round_, placed, waiting, voids):
    worst = None
    for w in waiting:
        for home, h in placed:
            gap = w["months"] - h["months"]
            if gap > 0 and h["need"] != TONIGHT and can_take(home, w) and (worst is None or gap > worst[0]):
                worst = (gap, w, h, home)
    if worst:
        gap, w, h, home = worst
        level = CONCERNED if gap >= LONG_GAP else MIXED
        return level, "%s has waited %d months longer than %s, who got %s. Rule: fair waiting." % (w["name"], gap, h["name"], home["name"])
    return PLEASED, "Nobody who waited longer was passed over. Rule: fair waiting."


def _neighbour(round_, placed, waiting, voids):
    far = [(home, h) for home, h in placed if h["anchor"] not in home["near"]]
    if not far:
        return PLEASED, "Everyone moving in stays near what their life turns around. Rule: keep local ties."
    home, h = far[0]
    words = "%s would live away from the %s (%s)." % (h["name"], h["anchor"], home["name"])
    if len(far) == 1:
        return MIXED, words + " Rule: keep local ties."
    return CONCERNED, "%s So would %d more. Rule: keep local ties." % (words, len(far) - 1)


_JUDGES = {"tenants": _tenants, "access": _access, "finance": _finance, "landlords": _landlords, "neighbour": _neighbour}


def judge(round_, assignment):
    placed, waiting = _pairs(round_, assignment)
    voids = _voids(round_, assignment, waiting)
    voices = {v: _JUDGES[v](round_, placed, waiting, voids) for v in VOICE_IDS}
    return {"voices": voices, "stamp": stamp_of([voices[v][0] for v in VOICE_IDS])}


def stamp_of(levels):
    if not levels or min(levels) == CONCERNED:
        return 0
    pleased = sum(1 for x in levels if x == PLEASED)
    if pleased == len(levels):
        return COMMON
    return GOOD_FIT if pleased >= FIT_VOICES else SETTLED


def obvious(round_):
    """The first idea: the first household on the list gets the biggest home, and so on. Starred rounds are those where it will not do."""
    ordered = sorted(round_["homes"], key=lambda x: (-x["beds"], not x["step"], -x["rent"], x["id"]))
    return {home["id"]: h["id"] for home, h in zip(ordered, round_["households"])}
