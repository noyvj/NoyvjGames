"""Optional run variants: starting twists (GE-24), lucky breaks and dark omens (GE-27), critical insights (GE-28), cursed seasons (GE-7), emergency actions (GE-6), insurance and bets (GE-12), place art (E-8). Fixed tables and pure helpers; no browser calls, no state.

Every variant is opt-in, chosen before a run's first event and shown beforehand, and none of them is decided by luck
(a "surprise" is a fixed function of the run number, so the same run number always gets the same one)."""

import math


# GE-24: a starting twist is a quirk a run begins with. `resources` and `resilience` are added once, when the twist is
# set; `growth_lost` is how many growth units never pay out (the income is worked out from max(0, units - lost));
# `growth_locked` means growth cannot be bought at all this run.
TWISTS = {
    "none": {
        "label": "No twist", "blurb": "A plain start: nothing added, nothing taken away.",
        "resources": 0, "resilience": 0, "growth_lost": 0, "growth_locked": False,
    },
    "rich_start": {
        "label": "Rich Start", "blurb": "+60 resources to begin with, but growth cannot be bought this run.",
        "resources": 60, "resilience": 0, "growth_lost": 0, "growth_locked": True,
    },
    "fortified_slum": {
        "label": "Fortified Slum", "blurb": "+2 resilience to begin with, but your first growth unit pays nothing (-1 growth).",
        "resources": 0, "resilience": 2, "growth_lost": 1, "growth_locked": False,
    },
    "steady_hands": {
        "label": "Steady Hands", "blurb": "+1 growth unit to begin with, but -30 resources.",
        "resources": -30, "resilience": 0, "growth_lost": 0, "growth_locked": False, "growth": 1,
    },
}
DEFAULT_TWIST = "none"
SURPRISE_TWIST = "surprise"  # the select's "decided by the run number" choice; a run stores the twist it resolved to


def twist_for_run_number(run_number):
    """The surprise twist for a run number: a fixed pick from the real twists, so it can be looked up beforehand."""
    keys = [key for key in TWISTS if key != DEFAULT_TWIST]
    return keys[(int(run_number) * 7 + 3) % len(keys)]


def clean_twist(value):
    return value if isinstance(value, str) and value in TWISTS else DEFAULT_TWIST


def resolve_twist_choice(choice, run_number):
    """What the select's value means for a run: a twist key, "surprise" (by the run number) or nothing."""
    if choice == SURPRISE_TWIST:
        return twist_for_run_number(run_number)
    return clean_twist(choice)


def twist_text(key):
    twist = TWISTS[clean_twist(key)]
    return f"{twist['label']}: {twist['blurb']}"


# GE-27: lucky breaks and dark omens. Opt-in per run. About 1 event in 20 carries one, and WHICH events is a fixed function
# of the run number and the event's place in the run (never a roll), so the whole run's omens can be read before it starts
# and the banner for the next event is shown before it is faced. A lucky break eases the event (x0.7 severity); a dark omen
# sharpens it (x1.3). Run 1 never has one (its severity is the fixed baseline every comparison is built on).
OMENS = {
    "lucky": {"factor": 0.7, "icon": "\U0001F340", "label": "Lucky break"},
    "dark": {"factor": 1.3, "icon": "\U0001F311", "label": "Dark omen"},
}
OMEN_LUCKY_BELOW = 3  # of 100: seeds 0-2 are lucky (3%), 3-4 are dark (2%): 5% of events in all
OMEN_DARK_BELOW = 5


def omen_for(run_number, event_index):
    """"lucky", "dark" or None for event `event_index` of run `run_number` (run 1 never has one)."""
    if run_number <= 1:
        return None
    seed = (int(run_number) * 41 + int(event_index) * 29 + 11) % 100
    if seed < OMEN_LUCKY_BELOW:
        return "lucky"
    if seed < OMEN_DARK_BELOW:
        return "dark"
    return None


def clean_omen(value):
    return value if isinstance(value, str) and value in OMENS else None


def omen_text(omen):
    """'\U0001F340 Lucky break (x0.7 severity)' for a stored or computed omen, '' for none."""
    omen = clean_omen(omen)
    if omen is None:
        return ""
    spec = OMENS[omen]
    return f"{spec['icon']} {spec['label']} (\u00d7{spec['factor']:g} severity)"


def omens_in_run(run_number, event_count):
    """[(1-based event number, omen)] for every event of a run that has one."""
    found = []
    for index in range(event_count):
        omen = omen_for(run_number, index)
        if omen:
            found.append((index + 1, omen))
    return found


# GE-28: critical insights. Opt-in per run. A fixed share of events (INSIGHT_PERCENT in 100, decided by the run number and
# the event's place, so the whole run's insight events are known beforehand) double the knowledge a Flawless Defense earns
# there: +2 instead of +1. It only ever adds, it needs no luck (a flawless defence is the player's own doing) and the next
# event's hint says when it can happen.
INSIGHT_PERCENT = 15
INSIGHT_BONUS_KNOWLEDGE = 1  # the extra points on top of the Flawless Defense bonus
INSIGHT_SPARKLE = "\u2728 Critical insight!"


def insight_for(run_number, event_index):
    """True when event `event_index` of run `run_number` is one where a flawless defence earns double."""
    return (int(run_number) * 53 + int(event_index) * 19 + 5) % 100 < INSIGHT_PERCENT


def insights_in_run(run_number, event_count):
    """The 1-based event numbers of a run where an insight is possible."""
    return [index + 1 for index in range(event_count) if insight_for(run_number, index)]


# GE-7: cursed seasons. Up to three curses can be taken before a run. Each makes the run harder in one stated way and
# every curse taken raises the knowledge the run pays out (never lowers it), so taking none costs nothing and no
# achievement needs a curse. The tier names are the bragging rights shown in Past Runs.
CURSES = {
    "deluge": {"label": "Deluge", "blurb": "every flood is 1.5\u00d7 as severe"},
    "famine": {"label": "Famine", "blurb": "growth pays half as much"},
    "blindfold": {"label": "Blindfold", "blurb": "Early Warning Systems does nothing this run"},
}
CURSE_FLOOD_FACTOR = 1.5
CURSE_GROWTH_FACTOR = 0.5
CURSE_KNOWLEDGE_MULTIPLIER = {0: 1.0, 1: 1.25, 2: 1.5, 3: 2.0}
CURSE_TIERS = {1: "Singed", 2: "Scorched", 3: "Cinderborn"}


def clean_curses(value):
    """The valid, distinct curse keys in the catalogue's order (anything else in `value` is dropped)."""
    chosen = set(value) if isinstance(value, (list, tuple, set)) else set()
    return tuple(key for key in CURSES if key in chosen)


def curse_multiplier(curses):
    return CURSE_KNOWLEDGE_MULTIPLIER[len(clean_curses(curses))]


def curse_tier(curses):
    """'Singed' / 'Scorched' / 'Cinderborn' for 1 / 2 / 3 curses, '' for none."""
    return CURSE_TIERS.get(len(clean_curses(curses)), "")


def curse_text(curses):
    """'Scorched (Deluge, Famine): knowledge x1.5' for the run summary and Past Runs; '' for none."""
    curses = clean_curses(curses)
    if not curses:
        return ""
    names = ", ".join(CURSES[key]["label"] for key in curses)
    return f"{curse_tier(curses)} ({names}): knowledge \u00d7{curse_multiplier(curses):g}"


# GE-6: emergency actions. Each can be used once per run, on one event, and is unlocked by a skill the player owns. It costs
# resources up front (refunded if cancelled before the event) and adds a burst of mitigation to that event only, still
# under the 85% cap. One per event, so each is a decision about which event needs it.
EMERGENCY_ACTIONS = {
    "deploy_crews": {
        "label": "Deploy Crews", "icon": "\U0001F692", "skill": "reinforced_infrastructure", "cost": 40, "bonus": 0.25,
    },
    "open_shelters": {
        "label": "Open Shelters", "icon": "\U0001F3EB", "skill": "community_reserves", "cost": 30, "bonus": 0.20,
    },
    "ration_supplies": {
        "label": "Ration Supplies", "icon": "\U0001F96B", "skill": "adaptive_growth", "cost": 20, "bonus": 0.15,
    },
}


def clean_emergency_key(value):
    return value if isinstance(value, str) and value in EMERGENCY_ACTIONS else None


def clean_emergency_used(value):
    """The distinct valid emergency keys in the catalogue's order."""
    chosen = set(value) if isinstance(value, (list, tuple, set)) else set()
    return [key for key in EMERGENCY_ACTIONS if key in chosen]


# GE-12: insurance and bets between events. Both are priced from the preview range (low, high) the player can see, both
# are opt-in, only one of the two can be held for an event, and either is refunded in full if cancelled before the event.
#  - Insurance: pay half of the range's midpoint now; recover 60% of the damage the event really does.
#  - Bet: stake BET_STAKE now; get BET_RETURN_SHARE x the stake back if the damage comes in at or under 85% of the range's
#    midpoint as it was when the bet was placed (the player can still invest to get there). Otherwise the stake is spent.
INSURANCE_PREMIUM_SHARE = 0.5
INSURANCE_RECOVER_SHARE = 0.6
BET_STAKE = 20
BET_RETURN_SHARE = 1.5
BET_LIMIT_SHARE = 0.85
COVER_KINDS = ("insurance", "bet")


def insurance_premium(low, high):
    return int(math.ceil(INSURANCE_PREMIUM_SHARE * (low + high) / 2))


def bet_limit(low, high):
    """The damage the bet must come in at or under, from the range shown when it is placed (one decimal)."""
    return round(BET_LIMIT_SHARE * (low + high) / 2, 1)


def clean_cover(value):
    """A saved cover ({"kind", "paid", "limit"}) checked field by field, or None."""
    if not isinstance(value, dict) or value.get("kind") not in COVER_KINDS:
        return None
    paid, limit = value.get("paid"), value.get("limit", 0.0)
    for number in (paid, limit):
        if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number) or number < 0:
            return None
    return {"kind": value["kind"], "paid": int(paid), "limit": float(limit)}


def cover_text(cover):
    """'insured (paid 20, got back 24)' / 'bet won (stake 20, got back 30)' / 'bet lost (stake 20)' for an event_log entry's cover."""
    if not isinstance(cover, dict) or cover.get("kind") not in COVER_KINDS:
        return ""
    paid, back = cover.get("paid", 0), cover.get("back", 0)
    if cover["kind"] == "insurance":
        return f"insured (paid {paid:.0f}, got back {back:.0f})"
    return f"bet won (stake {paid:.0f}, got back {back:.0f})" if back else f"bet lost (stake {paid:.0f})"


# E-8: place art. The settlement picture takes the look of the scenario's place (a class on the art plus a small glyph),
# and each event that resolves lays a short weather overlay over it. The art is decorative (the scenario is also written
# out in the scenario line); the overlay is an effect, so Settings' Reduce motion and Effects off both remove it.
PLACE_ART = {
    "classic": ("Mixed settlement", "\U0001F3D8\ufe0f"),
    "coastal": ("Coastal harbor", "\u2693"),
    "inland": ("Inland farm town", "\U0001F33E"),
    "urban": ("Dense city", "\U0001F3D9\ufe0f"),
    "san_francisco": ("San Francisco", "\U0001F309"),
    "houston": ("Houston", "\U0001F680"),
    "phoenix": ("Phoenix", "\U0001F335"),
    "chicago": ("Chicago", "\U0001F306"),
    "heat_season": ("Heat season town", "\u2600\ufe0f"),
}
WEATHER_OVERLAY = {
    "flood": "rain", "storm": "storm", "heatwave": "heat", "heat_mortality": "heat",
    "supply_chain": "haze", "infrastructure_failure": "haze", "civil_unrest": "haze",
}
WEATHER_OVERLAY_MS = 2400


def place_art_for(scenario, custom=False):
    """(key, label, glyph) for a run's scenario; a hand-built schedule or an unknown name gets the mixed settlement."""
    key = scenario if scenario in PLACE_ART and not custom else "classic"
    return (key, *PLACE_ART[key])
