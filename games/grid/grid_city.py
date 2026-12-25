"""City life features (engine only, no page code): city news of big new demand (R4-GR-2).
Saved fields go through the registry in grid_state_features.py, so old saves load unchanged."""

from grid_rules import PLANT_TYPES
from grid_state_features import (
    after_build_hook, clean_bool, clean_choice, clean_int, feature_field, revenue_multiplier, round_end_hook,
)

NEWS_NOTICE_ROUNDS = 3
NEWS_EVERY = 7
NEWS_PROJECTS = (
    "A data centre opens", "A hospital wing opens", "A steel works restarts", "A new suburb moves in",
    "A bus depot switches to electric", "An ice rink and pool complex opens",
)
NEWS_DEMAND = (30, 35, 40)

# The round city news was switched on (0 = off). Only projects announced from then on happen: never a surprise.
feature_field("news_from", lambda: 0, clean_int(0, 10 ** 6))


def news_active(state):
    return state.news_from > 0 and not state.campaign_level and not state.daily_active()


def news_event(state, round_number):
    """(title, extra demand) for the project that opens as this round starts, or None."""
    if not news_active(state) or round_number % NEWS_EVERY or round_number - NEWS_NOTICE_ROUNDS < state.news_from:
        return None
    rng = state.stream("news", round_number)
    return rng.choice(NEWS_PROJECTS), rng.choice(NEWS_DEMAND)


def news_upcoming(state):
    """[(rounds away, title, demand)] for projects already announced."""
    out = []
    for away in range(1, NEWS_NOTICE_ROUNDS + 1):
        event = news_event(state, state.round_number + away)
        if event:
            out.append((away, event[0], event[1]))
    return out


def toggle_news(state):
    state.news_from = 0 if state.news_from else state.round_number


@round_end_hook
def news_arrives(state, info):
    event = news_event(state, state.round_number)
    if event:
        state.demand += event[1]
        if state.demand_history:
            state.demand_history[-1] = state.demand


# ---- R4-GR-5 community consultation (opt-in): residents speak on the first build of each plant type --------------
SUPPORT_START = 60
SUPPORT_REWARD_AT = 75
SUPPORT_REVENUE_BONUS = 1.03
# id: (label, cost, support change)
COMPENSATION = {
    "jobs": ("Local jobs and training fund", 30, 8),
    "safety": ("Independent safety and air monitoring", 40, 8),
    "design": ("Quieter design, set back and screened", 40, 8),
    "share": ("Yearly community benefit share", 60, 12),
    "none": ("No compensation", 0, -5),
}
CONCERN_BONUS = 6  # extra support when the offer answers this plant's main worry
# plant: (main worry's option, [(resident, what they say)] ) - invented residents
VOICES = {
    "coal": ("safety", (("Rosa, school nurse", "Smoke worries me. Who checks the air near the playground?"),
                        ("Dev, fitter", "Steady work for twenty families. I want that kept local."),
                        ("Mr Okafor, neighbour", "The trucks and the noise start before dawn."))),
    "gas": ("safety", (("Ines, parent", "A pipeline past our street: what if it leaks?"),
                       ("Sam, apprentice", "Train people from here, not from far away."),
                       ("Aunty Lou, gardener", "The stack will be the first thing I see each morning."))),
    "nuclear": ("safety", (("Dr Haas, retired physicist", "Well run, it is very steady. Show us the monitoring."),
                           ("Kim, shop owner", "Construction crews would fill my tables for years."),
                           ("Theo, student", "I want an evacuation plan I can actually read."))),
    "solar": ("jobs", (("Farid, electrician", "Panels need installing and cleaning. Will locals get that work?"),
                       ("June, farmer", "That was grazing land. Can sheep still go under them?"),
                       ("Old Bo, walker", "Glare and fences along my favourite path."))),
    "wind": ("design", (("Mara, night nurse", "I sleep by day. How loud are the blades?"),
                        ("Pell, crane driver", "Big lifts, good pay. Hire here."),
                        ("Yusuf, birdwatcher", "Put them away from the ridge the hawks ride."))),
    "hydro": ("share", (("Nell, fisher", "A dam changes the river. What do we get back?"),
                        ("Ravi, builder", "Years of concrete work. I am for it."),
                        ("The Lin family", "Our lower field floods. That needs paying for, fairly."))),
    "battery": ("safety", (("Ash, volunteer firefighter", "Battery fires are hard to put out. Train our crew."),
                           ("Gil, neighbour", "It hums. Please keep it away from bedroom windows."),
                           ("Priya, engineer", "It stores the midday sun for supper time. Good."))),
}


def _clean_consult_log(raw):
    if not isinstance(raw, dict):
        return {}
    return {t: raw[t] for t in PLANT_TYPES if isinstance(raw.get(t), str) and raw[t] in COMPENSATION}


feature_field("consult_on", lambda: False, clean_bool)
feature_field("community_support", lambda: SUPPORT_START, clean_int(0, 100))
feature_field("consult_log", dict, _clean_consult_log)
feature_field("consult_pending", lambda: "", clean_choice(PLANT_TYPES, ""))


def consult_waiting(state):
    """The plant type residents are waiting to talk about, or "" (an undone build drops it)."""
    plant = state.consult_pending
    return plant if state.consult_on and plant and state.cumulative_built.get(plant, 0) > 0 else ""


@after_build_hook
def ask_residents(state, plant_type):
    if state.consult_on and plant_type not in state.consult_log and not consult_waiting(state):
        state.consult_pending = plant_type


def answer_consultation(state, choice):
    plant = consult_waiting(state)
    if not plant or choice not in COMPENSATION:
        return False
    _label, cost, change = COMPENSATION[choice]
    if state.funds < cost:
        return False
    state.funds -= cost
    state.undo_record = None
    bonus = CONCERN_BONUS if choice == VOICES[plant][0] else 0
    state.community_support = max(0, min(100, state.community_support + change + bonus))
    state.consult_log = {**state.consult_log, plant: choice}
    state.consult_pending = ""
    return True


@revenue_multiplier
def community_tariff(state, capacity, demand):
    if state.consult_on and state.community_support >= SUPPORT_REWARD_AT:
        return SUPPORT_REVENUE_BONUS
    return 1.0


# ---- R4-GR-9 household bill meter: made-up game money, worked out from the grid as it stands (nothing saved) ------
BILL_NETWORK = 35
BILL_FUEL = 45  # an all-fossil grid's fuel cost
BILL_SHORTFALL = 60  # buying power in for unmet demand
BILL_BUILDING = 2  # per (standing plant value / demand): paying off what was built
HOUSEHOLDS = (("A middle-income household", 3000), ("A lower-income household", 1200))
BILL_STRAIN_PERCENT = 6  # this game's own line for "a strain"


def bill_parts(state):
    """[(what, dollars a month)] for one invented household."""
    demand = max(1.0, state.demand)
    unmet = max(0.0, demand - state.total_capacity()) / demand
    value = sum(state.plant_counts[t] * state.plant_cost(t) for t in PLANT_TYPES)
    recap = state.last_round_recap or {}
    harm = recap.get("disruption_loss", 0.0) + recap.get("repair_cost", 0.0)
    return [
        ("Wires and service", BILL_NETWORK),
        ("Fuel for coal and gas", round(BILL_FUEL * state.fossil_share())),
        ("Paying off plants", round(BILL_BUILDING * value / demand)),
        ("Buying power in when short", round(BILL_SHORTFALL * unmet)),
        ("Last round's damage", round(min(30.0, harm * 20 / demand))),
    ]


def household_bill(state):
    return sum(amount for _what, amount in bill_parts(state))
