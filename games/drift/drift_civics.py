"""The small engine pieces that sit beside RegionState (R4-DR / R4-PD): the region's `civics` record, arrival shapes
(DR-6), community partners (DR-3), festivals (DR-7) and volunteer hours (DR-9). Pure functions on a region; no DOM.
drift_model_region calls them, so this module imports nothing from it."""

import copy
import re

import seed as seed_lib  # shared/seed.py, written next to this file by boot.js

# DR-6: how arrivals are spread over the first rounds. Chosen before round 1; no luck.
ARRIVAL_SHAPES = {
    "steady": {"label": "Steady rise", "blurb": "The usual pattern: a few more people each round."},
    "surge": {
        "label": "Sudden surge",
        "blurb": "Two and a half times as many people in rounds 1 to 4, then a quieter stretch up to round 12.",
    },
    "trickle": {
        "label": "Slow trickle",
        "blurb": "Fewer people than usual up to round 16, then the usual pattern.",
    },
    "waves": {
        "label": "Two waves",
        "blurb": "Twice as many people in rounds 3 to 6 and again in rounds 13 to 16, with calmer rounds between.",
    },
}


def _round_number(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def shape_multiplier(shape, round_number):
    """What the arrival shape does to one round's arrivals (1 for the steady pattern)."""
    if shape == "surge":
        return 2.5 if round_number <= 4 else (0.7 if round_number <= 12 else 1.0)
    if shape == "trickle":
        return 0.6 if round_number <= 16 else 1.0
    if shape == "waves":
        if 3 <= round_number <= 6 or 13 <= round_number <= 16:
            return 2.0
        return 0.7 if round_number <= 16 else 1.0
    return 1.0


# DR-3: local groups that offer help for a favour. Signing is a choice; a partnership can be ended any time.
PARTNERS = {
    "school": {
        "label": "School board", "offer": "+15% integration throughput",
        "price": "4 funds every round for extra school places", "throughput": 0.15, "upkeep": 4.0,
    },
    "faith": {
        "label": "Faith hall", "offer": "+6 effective capacity against strain (beds and a shared kitchen)",
        "price": "50 funds once, to make the hall safe to use", "coverage": 6.0, "cost": 50.0,
    },
    "workers": {
        "label": "Workers' club", "offer": "+20% funds contributed back by integrated people",
        "price": "your utility crews help them first: 5 less effective capacity",
        "contribution": 0.2, "coverage": -5.0,
    },
}


def partner_effect(region, key):
    return sum(PARTNERS[p].get(key, 0.0) for p in region.civics["partners"])


def sign_partner(region, partner_id):
    partner = PARTNERS.get(partner_id)
    if partner is None or partner_id in region.civics["partners"]:
        return False
    cost = partner.get("cost", 0.0)
    if region.funds < cost:
        return False
    region.funds -= cost
    region.civics["partners"] = [p for p in PARTNERS if p == partner_id or p in region.civics["partners"]]
    region.round_buys += 1
    region._log_decision("partner", f"sign:{partner_id}")
    return True


def end_partner(region, partner_id):
    if partner_id not in region.civics["partners"]:
        return False
    region.civics["partners"] = [p for p in region.civics["partners"] if p != partner_id]
    region.round_buys += 1
    region._log_decision("partner", f"end:{partner_id}")
    return True


# DR-7: an optional cohesion festival every FESTIVAL_EVERY rounds: one theme, or none.
FESTIVAL_EVERY = 6
FESTIVAL_COST = 10.0
FESTIVAL_PEOPLE = 6.0
FESTIVAL_COVERAGE = 8.0
FESTIVAL_FUNDS = 25.0
FESTIVALS = {
    "food": {"label": "Food", "helps": f"newcomers: up to {FESTIVAL_PEOPLE:.0f} waiting people settle in (social cohesion)"},
    "sport": {"label": "Sport", "helps": f"residents: +{FESTIVAL_COVERAGE:.0f} effective capacity this round and next (service quality)"},
    "craft": {"label": "Craft", "helps": f"local businesses: the craft market brings in {FESTIVAL_FUNDS:.0f} funds (economic health)"},
}


def festival_due(region):
    """True when Festivals is on, this is a festival round and no theme has been picked for it."""
    chosen = region.civics["festival"]
    return (region.civics["festivals"] and region.round_number % FESTIVAL_EVERY == 0
            and (chosen is None or chosen["round"] != region.round_number))


def hold_festival(region, theme):
    if theme not in FESTIVALS or not festival_due(region) or region.funds < FESTIVAL_COST:
        return False
    region.funds -= FESTIVAL_COST
    region.civics["festival"] = {"round": region.round_number, "choice": theme}
    if theme == "food":
        region.integrated_population += min(region.pending_population(), FESTIVAL_PEOPLE)
    elif theme == "craft":
        region.funds += FESTIVAL_FUNDS
    region.round_buys += 1
    region._log_decision("festival", theme)
    return True


def _festival_coverage(region):
    held = region.civics["festival"]
    if held is None or held["choice"] != "sport" or not 0 <= region.round_number - held["round"] < 2:
        return 0.0
    return FESTIVAL_COVERAGE


# DR-9: an optional second budget. Hours arrive each round and grow with social cohesion.
VOLUNTEER_STEP = 20.0  # one extra hour a round for every this much social cohesion
VOLUNTEER_MAX_HOURS = 60
BUDDY_PEOPLE = 8.0
CAFE_THROUGHPUT = 0.15
CAFE_ROUNDS = 4
HELPER_COVERAGE = 8.0
HELPER_ROUNDS = 3
PROGRAMMES = {
    "buddy": {"label": "Buddy programme", "hours": 6, "does": f"up to {BUDDY_PEOPLE:.0f} waiting people settle in now"},
    "cafe": {"label": "Language café", "hours": 10, "does": f"+{CAFE_THROUGHPUT * 100:.0f}% integration throughput for {CAFE_ROUNDS} rounds"},
    "helpers": {"label": "Neighbourhood helpers", "hours": 8, "does": f"+{HELPER_COVERAGE:.0f} effective capacity for {HELPER_ROUNDS} rounds"},
}


def hours_per_round(region):
    return 1 + int(region.social_cohesion() // VOLUNTEER_STEP)


def civics_new_round(region):
    """Called once at the end of each round, after the round number has moved on."""
    _finish_homes(region)
    if region.civics["volunteers"]:
        region.civics["hours"] = min(VOLUNTEER_MAX_HOURS, region.civics["hours"] + hours_per_round(region))


def programme_running(region, programme):
    key = {"cafe": "cafe_until", "helpers": "helpers_until"}.get(programme)
    return bool(key) and region.round_number < region.civics[key]


def run_programme(region, programme):
    spec = PROGRAMMES.get(programme)
    if (spec is None or not region.civics["volunteers"] or region.civics["hours"] < spec["hours"]
            or programme_running(region, programme)):
        return False
    if programme == "buddy":
        if region.pending_population() <= 0:
            return False
        region.integrated_population += min(region.pending_population(), BUDDY_PEOPLE)
    elif programme == "cafe":
        region.civics["cafe_until"] = region.round_number + CAFE_ROUNDS
    else:
        region.civics["helpers_until"] = region.round_number + HELPER_ROUNDS
    region.civics["hours"] -= spec["hours"]
    region.round_buys += 1
    region._log_decision("volunteer", programme)
    return True


# PD-2: three goals on show at all times, in no particular order. A met goal stays met and the next one takes its place.
# (id, label, how far along the region is, target)
GOALS = (
    ("services60", "Build Integration Services to 60", lambda r: r.capacity["services"], 60.0),
    ("fit5", "Five Perfect Fit rounds in a row", lambda r: r.best_perfect_fit_streak, 5.0),
    ("stable5", "Stay Stable for five rounds in a row", lambda r: r.best_stable_streak, 5.0),
    ("integrated50", "Integrate 50 people", lambda r: r.integrated_population, 50.0),
    ("wellbeing55", "Reach wellbeing 55", lambda r: r.wellbeing_score(), 55.0),
    ("capacity150", "Build total capacity to 150", lambda r: r.total_capacity(), 150.0),
    ("net_positive", "Turn net positive", lambda r: 1.0 if r.net_positive_round else 0.0, 1.0),
    ("policy3", "Take one policy to level 3", lambda r: max(r.policy_level.values()), 3.0),
    ("thriving", "Reach Thriving", lambda r: 1.0 if r.thriving_round else 0.0, 1.0),
    ("integrated150", "Integrate 150 people", lambda r: r.integrated_population, 150.0),
    ("stable15", "Stay Stable for fifteen rounds in a row", lambda r: r.best_stable_streak, 15.0),
    ("capacity300", "Build total capacity to 300", lambda r: r.total_capacity(), 300.0),
)
GOALS_SHOWN = 3


def check_goals(region):
    """Records any goal the region now meets; returns the labels newly met."""
    newly = []
    for goal_id, label, current, target in GOALS:
        if goal_id not in region.civics["goals_done"] and current(region) >= target:
            met = set(region.civics["goals_done"]) | {goal_id}
            region.civics["goals_done"] = [goal[0] for goal in GOALS if goal[0] in met]  # kept in list order
            newly.append(label)
    return newly


def open_goals(region):
    """[(label, progress so far, target)] for the three goals on show."""
    rows = [(label, min(current(region), target), target)
            for goal_id, label, current, target in GOALS if goal_id not in region.civics["goals_done"]]
    return rows[:GOALS_SHOWN]


# DR-1: who is arriving, as shares of each round's arrivals. Groups only, never a named person or household. The mix
# follows a fixed cycle (no luck) and the shares are invented for the game. The bar is always shown; the settling bonus
# is an optional rule. (key, label, the capacity whose purchase meets that group's need, what the need is)
ARRIVAL_GROUPS = (
    ("families", "Families", "housing", "room to live together"),
    ("singles", "Single adults", "services", "language and work access"),
    ("older", "Older people", "infrastructure", "clinics and transport"),
    ("children", "Children", "services", "school places and language support"),
)
MIX_CYCLE = (  # percent in ARRIVAL_GROUPS order, one row a round
    (45, 25, 10, 20), (20, 50, 15, 15), (30, 15, 40, 15), (30, 20, 10, 40),
    (55, 15, 15, 15), (20, 25, 35, 20), (35, 35, 15, 15), (25, 15, 30, 30),
)
MIX_BONUS = 0.15  # the share of a round's arrivals who settle in at once when every group's need was bought
MIX_MET_PERCENT = 75  # a round counts as well matched from this much of its arrivals


def arrival_mix(round_number):
    """[(key, label, need capacity, need words, percent)] for one round."""
    shares = MIX_CYCLE[(round_number - 1) % len(MIX_CYCLE)]
    return [(*group, share) for group, share in zip(ARRIVAL_GROUPS, shares)]


def mix_met_percent(round_number, spend):
    """The percent of a round's arrivals whose need was bought, from that round's spending by capacity type."""
    return sum(share for _key, _label, need, _words, share in arrival_mix(round_number) if spend.get(need, 0.0) > 0)


def mix_settlers(round_number, spend, arrivals, waiting):
    """People who settle in at once for a matched round (never more than are waiting)."""
    return min(waiting, arrivals * MIX_BONUS * mix_met_percent(round_number, spend) / 100)


def mix_round_end(region, completed_round, spend, arrivals):
    """Called once per round after its arrivals were added. Returns the people settled by the optional bonus."""
    if not region.civics["mix_on"]:
        return 0.0
    if mix_met_percent(completed_round, spend) >= MIX_MET_PERCENT:
        region.civics["mix_met"] += 1
    settled = mix_settlers(completed_round, spend, arrivals, region.pending_population())
    region.integrated_population += settled
    return settled


# DR-5: modular or permanent homes (optional). While it is on, the Housing button builds modular units: cheap and up at
# once, with a running cost. Permanent homes cost more, take rounds to build and cost nothing to keep. A permanent home
# costs 2 funds per unit of capacity; a modular one 1.4 plus 0.1 a round, so it has cost more after about 6 rounds.
MODULE_COST = 14.0
MODULE_UNITS = 10.0
MODULE_UPKEEP = 1.0
PERMANENT_COST = 32.0
PERMANENT_UNITS = 16.0
PERMANENT_ROUNDS = 3
_HOMES_MAX = 100000


def modules_running(region):
    """The modular units still charged for: never more than the Housing actually standing can hold (moving capacity
    away, or losing it, ends the cost)."""
    return min(region.civics["modules"], int(region.capacity["housing"] // MODULE_UNITS))


def module_upkeep(region):
    return modules_running(region) * MODULE_UPKEEP


def _home_refund(region, cost):
    """The council rebate or an advisor's discount on a Housing purchase, as invest() applies it."""
    return cost * max(region.rebate.pop("housing", 0.0), region.round_discount.get("housing", 0.0))


def build_modular(region):
    if region.funds < MODULE_COST:
        return False
    paid = MODULE_COST - _home_refund(region, MODULE_COST)
    region.funds -= paid
    region.capacity["housing"] += MODULE_UNITS
    region.civics["modules"] += 1
    region.civics["home_units"] += MODULE_UNITS
    region.civics["home_spend"] += MODULE_COST
    region._record_spend("housing", paid)
    region._log_decision("modular")
    return True


def build_permanent(region):
    if region.funds < PERMANENT_COST:
        return False
    paid = PERMANENT_COST - _home_refund(region, PERMANENT_COST)
    region.funds -= paid
    region.civics["building"] = region.civics["building"] + [[region.round_number + PERMANENT_ROUNDS, PERMANENT_UNITS]]
    region.civics["home_spend"] += PERMANENT_COST
    region._record_spend("housing", paid)
    region._log_decision("permanent")
    return True


def _finish_homes(region):
    """Permanent homes whose round has come join the Housing capacity."""
    due = [units for ready, units in region.civics["building"] if ready <= region.round_number]
    if not due:
        return
    region.civics["building"] = [b for b in region.civics["building"] if b[0] > region.round_number]
    region.capacity["housing"] += sum(due)
    region.civics["home_units"] += sum(due)


def uses_homes_choice(region):
    return bool(region.civics["homes_mode"] or region.civics["modules"] or region.civics["building"])


def _load_homes(region, raw):
    region.civics["homes_mode"] = raw.get("homes_mode") is True
    if _round_number(raw.get("modules")):
        region.civics["modules"] = min(_HOMES_MAX, raw["modules"])
    for entry in raw.get("building") if isinstance(raw.get("building"), list) else []:
        if (isinstance(entry, list) and len(entry) == 2 and _round_number(entry[0]) and entry[1] == PERMANENT_UNITS
                and len(region.civics["building"]) < 500):
            region.civics["building"].append([entry[0], PERMANENT_UNITS])
    for key in ("home_units", "home_spend"):
        value = raw.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value < 10 ** 9:
            region.civics[key] = float(value)


# PD-5: the region charter. Every CHARTER_EVERY rounds the council sets one goal for the stretch; clearing it adds a
# clause. A missed goal simply comes round again, in the same order, so nothing is lost and nothing depends on luck.
CHARTER_EVERY = 5


def _rounds_with(key, need):
    def progress(region, rows):
        done = sum(1 for row in rows if row.get(key, 0.0) > 0)
        return done >= need, f"{min(done, need)} of {need} round{'s' if need > 1 else ''} with a purchase"
    return progress


def _strain_under(limit):
    def progress(region, rows):
        missed = sum(1 for row in rows if row.get("strain", 0.0) >= limit)
        if missed:
            return False, "missed this time; the goal comes round again"
        return len(rows) > 0, f"{len(rows)} of {CHARTER_EVERY} rounds clear so far"
    return progress


def _at_least(value_of, target, what):
    def progress(region, rows):
        value = value_of(region, rows)
        return value >= target, f"{min(value, target):.0f} of {target:.0f} {what}"
    return progress


def _queue(region, rows):
    arrived = sum(row.get("arrivals", 0.0) for row in rows)
    waiting = region.pending_population()
    return bool(rows) and waiting <= arrived, f"{waiting:.0f} waiting now, {arrived:.0f} arrived in the stretch"


# (id, the council's goal, the clause it writes, progress(region, ledger rows of the stretch) -> (met, words))
CHARTER = (
    ("classes", "Buy Integration Services in two of the five rounds",
     "Language, work and school access are paid for year after year, not once.", _rounds_with("services", 2)),
    ("homes", "Buy Housing in at least one of the five rounds",
     "Homes are built before they are needed.", _rounds_with("housing", 1)),
    ("works", "Buy Infrastructure in at least one of the five rounds",
     "Water, power, transport and clinics grow with the population.", _rounds_with("infrastructure", 1)),
    ("steady", "Keep strain below critical for all five rounds",
     "No part of the region is left to run past breaking point.", _strain_under(0.6)),
    ("welcome", "Integrate 15 people over the five rounds",
     "Everyone who arrives has a path to work and study.",
     _at_least(lambda r, rows: sum(row.get("integrated_new", 0.0) for row in rows), 15, "people")),
    ("reserve", "End the stretch with 100 funds or more",
     "Something is always set aside for a hard season.", _at_least(lambda r, rows: r.funds, 100, "funds")),
    ("lever", "Hold at least one policy level by the end of the stretch",
     "Good practice is written into standing policy.",
     _at_least(lambda r, rows: sum(r.policy_level.values()), 1, "policy level")),
    ("calm", "Stay Stable (strain below 25%) for all five rounds",
     "Services keep pace for long-time and new residents alike.", _strain_under(0.25)),
    ("queue", "End the stretch with no more people waiting than arrived during it",
     "Waiting lists are counted, published and kept short.", _queue),
    ("flourish", "End the stretch with wellbeing of 55 or more",
     "The region judges itself by how everyone is doing.",
     _at_least(lambda r, rows: r.wellbeing_score(), 55, "wellbeing")),
)
CHARTER_BY_ID = {entry[0]: entry for entry in CHARTER}


def charter_next(region):
    """The next clause not yet written, or None once the charter is complete."""
    held = {entry["id"] for entry in region.civics["charter"]}
    return next((entry for entry in CHARTER if entry[0] not in held), None)


def charter_stretch(round_number):
    """(first, last) round of the five-round stretch a round belongs to."""
    first = (round_number - 1) // CHARTER_EVERY * CHARTER_EVERY + 1
    return first, first + CHARTER_EVERY - 1


def charter_rows(region, round_number):
    first, last = charter_stretch(round_number)
    return [row for row in region.ledger if first <= row.get("round", 0) <= last]


def check_charter(region, completed_round):
    """Called after a round's ledger row is written: judges the goal when its stretch has just ended."""
    goal = charter_next(region)
    if goal is None or completed_round % CHARTER_EVERY:
        return False
    rows = charter_rows(region, completed_round)
    if len(rows) < CHARTER_EVERY or not goal[3](region, rows)[0]:
        return False
    region.civics["charter"].append({"id": goal[0], "round": completed_round})
    return True


# PD-6: a finished run's code. A friend pastes it and that region stands beside theirs as a sister. Numbers only, no text.
SISTER_ROUND = 50  # a run counts as finished once this round has been played
SISTER_INCOME = 3.0
_SISTER_CODE = re.compile(r"^SR-([2-9A-HJKMNP-Z]{6})-([2-9A-HJKMNP-Z])$")


def _sister_check(body):
    return seed_lib.ALPHABET[seed_lib.fnv1a64(f"drift-sister|{body}") % len(seed_lib.ALPHABET)]


def _pair(number):
    base = len(seed_lib.ALPHABET)
    number = max(0, min(base * base - 1, int(round(number))))
    return seed_lib.ALPHABET[number // base] + seed_lib.ALPHABET[number % base]


def sister_code(wellbeing, integrated, rounds):
    body = _pair(wellbeing) + _pair(integrated) + _pair(rounds)
    return f"SR-{body}-{_sister_check(body)}"


def read_sister_code(text):
    """{"code", "wellbeing", "integrated", "rounds"} for a good code, else None."""
    code = "".join(text.split()).upper() if isinstance(text, str) else ""
    match = _SISTER_CODE.match(code)
    if not match or _sister_check(match.group(1)) != match.group(2):
        return None
    body, base = match.group(1), len(seed_lib.ALPHABET)
    wellbeing, integrated, rounds = (
        seed_lib.ALPHABET.index(body[i]) * base + seed_lib.ALPHABET.index(body[i + 1]) for i in (0, 2, 4)
    )
    if wellbeing > 100 or rounds < SISTER_ROUND:
        return None
    return {"code": code, "wellbeing": wellbeing, "integrated": integrated, "rounds": rounds}


def own_sister_code(region):
    """This region's code once round SISTER_ROUND has been played, else ""."""
    if region.round_number <= SISTER_ROUND:
        return ""
    return sister_code(region.wellbeing_score(), region.integrated_population, region.round_number - 1)


def link_sister(region, text):
    """Returns "" when the sister was linked, else why not."""
    found = read_sister_code(text)
    if found is None:
        return "That is not a finished-run code. Check it letter by letter (it looks like SR-222222-K)."
    if found["code"] == own_sister_code(region):
        return "That is this region's own code. Ask a friend for theirs."
    region.civics["sister"] = {"code": found["code"], "since": region.round_number}
    return ""


def sister_region(region):
    held = region.civics["sister"]
    return read_sister_code(held["code"]) if held else None


# What a round spends or builds: Reset this round puts these back, and leaves the choices about which systems are on.
ROUND_KEYS = ("partners", "festival", "hours", "cafe_until", "helpers_until", "goals_done", "modules", "building",
              "home_units", "home_spend")


def restore_round_civics(region, saved):
    for key in ROUND_KEYS:
        if key in saved:
            region.civics[key] = copy.deepcopy(saved[key])


# The effects the engine adds in (RegionState calls these).
def civics_coverage(region):
    helpers = HELPER_COVERAGE if programme_running(region, "helpers") else 0.0
    return partner_effect(region, "coverage") + _festival_coverage(region) + helpers


def civics_throughput(region):
    cafe = CAFE_THROUGHPUT if programme_running(region, "cafe") else 0.0
    return partner_effect(region, "throughput") + cafe


def civics_contribution(region):
    return partner_effect(region, "contribution")


def civics_income(region, completed_round):
    held = region.civics["sister"]
    trade = SISTER_INCOME if held and completed_round >= held["since"] else 0.0
    return trade - partner_effect(region, "upkeep") - module_upkeep(region)


def uses_optional_civics(region):
    """True when the region uses something that tags the run (personal and tier bests stay clean)."""
    return bool(region.civics["partners"] or region.civics["festivals"] or region.civics["volunteers"]
                or region.civics["sister"] or uses_homes_choice(region) or region.civics["mix_on"]
                or region.civics["mix_met"])


def new_civics():
    """Everything a region records for these features; only the parts that differ from this are saved."""
    return {"shape": "steady", "partners": [], "festivals": False, "festival": None,
            "volunteers": False, "hours": 0, "cafe_until": 0, "helpers_until": 0, "goals_done": [],
            "sister": None, "charter": [], "homes_mode": False, "modules": 0, "building": [], "home_units": 0.0,
            "home_spend": 0.0, "mix_on": False, "mix_met": 0}


def is_shaped(region):
    """A region on a non-default arrival shape keeps no bests or records, like an Atlas start."""
    return region.civics["shape"] != "steady"


def set_shape(region, shape):
    if shape not in ARRIVAL_SHAPES or not region.can_set_start():
        return False
    region.civics["shape"] = shape
    return True


def civics_state_fields(region):
    default = new_civics()
    saved = {key: value for key, value in region.civics.items() if value != default[key]}
    return {"civics": saved} if saved else {}


def load_civics(region, data):
    """Reads the civics record back; a missing or damaged part is left at its default (old saves have none)."""
    region.civics = new_civics()
    raw = data.get("civics")
    if not isinstance(raw, dict):
        return
    if isinstance(raw.get("shape"), str) and raw["shape"] in ARRIVAL_SHAPES:
        region.civics["shape"] = raw["shape"]
    if isinstance(raw.get("partners"), list):
        region.civics["partners"] = [p for p in PARTNERS if p in raw["partners"]]
    region.civics["festivals"] = raw.get("festivals") is True
    held = raw.get("festival")
    if isinstance(held, dict) and held.get("choice") in FESTIVALS and _round_number(held.get("round")):
        region.civics["festival"] = {"round": held["round"], "choice": held["choice"]}
    region.civics["volunteers"] = raw.get("volunteers") is True
    if _round_number(raw.get("hours")):
        region.civics["hours"] = min(VOLUNTEER_MAX_HOURS, raw["hours"])
    for key in ("cafe_until", "helpers_until"):
        if _round_number(raw.get(key)):
            region.civics[key] = raw[key]
    if isinstance(raw.get("goals_done"), list):
        region.civics["goals_done"] = [goal[0] for goal in GOALS if goal[0] in raw["goals_done"]]
    held = raw.get("sister")
    if isinstance(held, dict) and read_sister_code(held.get("code")) and _round_number(held.get("since")):
        region.civics["sister"] = {"code": read_sister_code(held["code"])["code"], "since": held["since"]}
    _load_homes(region, raw)
    region.civics["mix_on"] = raw.get("mix_on") is True
    if _round_number(raw.get("mix_met")):
        region.civics["mix_met"] = min(_HOMES_MAX, raw["mix_met"])
    seen = set()
    for entry in raw.get("charter") if isinstance(raw.get("charter"), list) else []:
        clause = entry.get("id") if isinstance(entry, dict) else None
        if isinstance(clause, str) and clause in CHARTER_BY_ID and clause not in seen and _round_number(entry.get("round")):
            seen.add(clause)
            region.civics["charter"].append({"id": clause, "round": entry["round"]})
