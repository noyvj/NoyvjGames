"""Optional income modifiers: the daily perk (GF-30), disasters (GF-8) and commodity contracts (GF-7).
Pure rules and small readers, no page code. herd_model reads them while it works out income, cost and coupling.
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.

Standing rules for all three: nothing is random (every date, round and price comes from a fixed table), nothing
is timed, nothing is lost for good (a disaster costs part of one round's income and can always be blunted),
and each one is optional.
"""

import datetime
import itertools

import herd_runstate as runstate

# ---- GF-30 daily perk ----------------------------------------------------------------------------
# Each calendar day offers two small boons. The pair comes from a fixed rotation over the date, so it is the
# same for everybody on a given day and tomorrow's pair is known today. Picking one is optional; it works for
# that day only and there is nothing to "keep up" (a day not played costs nothing and is never mentioned).
DAILY_BOONS = {
    "feed_boost": {"label": "Feed boost", "text": "Feed Additives cut 5% more methane per unit."},
    "fair_prices": {"label": "Fair prices", "text": "+5% income every round."},
    "cheap_calves": {"label": "Cheap calves", "text": "Grow Herd costs 5% less."},
    "cool_barns": {"label": "Cool barns", "text": "+5 herd welfare."},
    "steady_levers": {"label": "Steady levers", "text": "Feed, Herd Caps and Capture units cost 5% less."},
}
DAILY_ORDER = ["feed_boost", "fair_prices", "cheap_calves", "cool_barns", "steady_levers"]
DAILY_PAIRS = [list(pair) for pair in itertools.combinations(DAILY_ORDER, 2)]
DAILY_EFFECT = 0.05
DAILY_WELFARE = 5.0


def today():
    """The player's local calendar date. Tests replace this function."""
    try:
        from js import Date  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
        now = Date.new()
        return datetime.date(int(now.getFullYear()), int(now.getMonth()) + 1, int(now.getDate()))
    except (ImportError, AttributeError, TypeError, ValueError):
        return datetime.date.today()


def day_key(day):
    return day.isoformat()


def daily_pair(day):
    """The two boon ids offered on a date (a fixed rotation over 10 pairs)."""
    return list(DAILY_PAIRS[day.toordinal() % len(DAILY_PAIRS)])


def daily_boon_active(boon_id):
    """True when the player picked this boon today (a pick from an earlier day is simply over)."""
    pick = runstate.daily_boon
    return bool(pick) and pick[1] == boon_id and pick[0] == day_key(today())


def boon_income_multiplier():
    return 1 + DAILY_EFFECT if daily_boon_active("fair_prices") else 1.0


def boon_feed_bonus():
    """The extra share of each Feed Additives unit's coupling cut."""
    return DAILY_EFFECT if daily_boon_active("feed_boost") else 0.0


def boon_herd_cost_multiplier():
    return 1 - DAILY_EFFECT if daily_boon_active("cheap_calves") else 1.0


def boon_lever_cost_multiplier():
    return 1 - DAILY_EFFECT if daily_boon_active("steady_levers") else 1.0


def boon_welfare_bonus():
    return DAILY_WELFARE if daily_boon_active("cool_barns") else 0.0


# ---- GF-8 disasters ------------------------------------------------------------------------------
# Opt-in, like seasons. From round 8, and every 6th round after, a disaster hits at the end of the round (when
# you advance it). It is shown 2 rounds ahead. Each kind has one lever that blunts it completely, and one that
# is cheap enough to buy in the warning time. The kinds rotate in a fixed order. The cost is a share of that
# one round's income, never cows, never the funds you hold.
DISASTER_FIRST_ROUND = 8
DISASTER_EVERY = 6
DISASTER_WARNING_ROUNDS = 2
DISASTER_WELFARE_SHIELD = 60.0
DISASTERS = [
    {"id": "heatwave", "label": "Heatwave", "loss": 0.25, "glyph": "\U0001F321",
     "text": "A heatwave stresses the herd: income is cut by a quarter for that round.",
     "shield": "Herd Caps: 2 or more units (space and shade)."},
    {"id": "disease", "label": "Disease outbreak", "loss": 0.25, "glyph": "\U0001F9A0",
     "text": "A disease outbreak means vet bills and lost output: income is cut by a quarter for that round.",
     "shield": "Breeding Program: 1 or more matured, or herd welfare of 60 or more."},
    {"id": "feed_spike", "label": "Feed-price spike", "loss": 0.20, "glyph": "\U0001F4C8",
     "text": "Feed prices spike: income is cut by a fifth for that round.",
     "shield": "Feed Additives: 3 or more units, or an active Feed Hedge."},
    {"id": "flood", "label": "Flood and regulator visit", "loss": 0.20, "glyph": "\U0001F30A",
     "text": "A flood overflows the manure lagoon and the regulator visits: income is cut by a fifth for that round.",
     "shield": "Capture Systems: 2 or more units (covered lagoon)."},
]
DISASTER_BY_ID = {d["id"]: d for d in DISASTERS}


def disaster_kind_for_round(round_number):
    """The disaster id that hits at the end of this round, or None."""
    if round_number < DISASTER_FIRST_ROUND or (round_number - DISASTER_FIRST_ROUND) % DISASTER_EVERY:
        return None
    return DISASTERS[((round_number - DISASTER_FIRST_ROUND) // DISASTER_EVERY) % len(DISASTERS)]["id"]


def next_disaster(round_number):
    """(kind id, round it hits) for the next disaster at or after this round."""
    r = max(round_number, DISASTER_FIRST_ROUND)
    r += (-(r - DISASTER_FIRST_ROUND)) % DISASTER_EVERY
    return disaster_kind_for_round(r), r


def disaster_forecast(round_number):
    """(kind id, rounds away) when a disaster is within the warning window (0 = hits when this round is
    advanced), else None."""
    kind, hit_round = next_disaster(round_number)
    away = hit_round - round_number
    return (kind, away) if away <= DISASTER_WARNING_ROUNDS else None


def disaster_blunted(kind, farm):
    if kind == "heatwave":
        return farm.decoupling_investment["caps"] >= 2
    if kind == "disease":
        return farm.genetics_active >= 1 or farm.welfare() >= DISASTER_WELFARE_SHIELD
    if kind == "feed_spike":
        return farm.decoupling_investment["feed"] >= 3 or farm.hedge_rounds_left > 0
    if kind == "flood":
        return farm.decoupling_investment["capture"] >= 2
    return True


def disaster_multiplier(farm):
    """The income factor for the round being played: 1.0 unless an unblunted disaster hits it."""
    if not farm.disasters_enabled:
        return 1.0
    kind = disaster_kind_for_round(farm.round_number)
    if kind is None or disaster_blunted(kind, farm):
        return 1.0
    return 1 - DISASTER_BY_ID[kind]["loss"]


def note_disaster(farm):
    """Called as a round is advanced: counts a disaster that hit (or was blunted) this round. Returns
    (kind, blunted) or None."""
    if not farm.disasters_enabled:
        return None
    kind = disaster_kind_for_round(farm.round_number)
    if kind is None:
        return None
    blunted = disaster_blunted(kind, farm)
    if blunted:
        farm.disaster_blunts += 1
    else:
        farm.disaster_hits += 1
    return kind, blunted


# ---- GF-7 commodity contracts --------------------------------------------------------------------
# Opt-in. Meat and dairy come from the herd (half each) and eggs from the flock. Each has a fixed price cycle
# (a multiplier on that part of the income, always visible for the coming rounds). Bad seasons raise prices a
# little (scarcity) and a plant-demand surge lowers meat and dairy and lifts eggs. A contract locks today's
# price for this round and the next two; one per commodity at a time, no fee, nothing to lose but the upside.
COMMODITIES = {
    "meat": {"label": "Meat", "glyph": "\U0001F969", "cycle": [1.00, 1.04, 1.10, 1.14, 1.08, 1.00, 0.94, 0.90, 0.92, 0.96]},
    "dairy": {"label": "Dairy", "glyph": "\U0001F95B", "cycle": [1.06, 1.02, 0.98, 0.94, 0.96, 1.00, 1.04, 1.08]},
    "eggs": {"label": "Eggs", "glyph": "\U0001F95A", "cycle": [1.00, 1.05, 1.10, 1.00, 0.92, 0.93]},
}
COMMODITY_ORDER = ["meat", "dairy", "eggs"]
CONTRACT_ROUNDS = 3
MEAT_SHARE_OF_HERD = 0.5
SEASON_SCARCITY = 0.5
SURGE_DAIRY_MEAT = 0.92
SURGE_EGGS = 1.04


def market_price(kind, round_number, farm):
    """The market multiplier for a commodity in a round (seasons and surges only count when the farm has them on)."""
    cycle = COMMODITIES[kind]["cycle"]
    price = cycle[round_number % len(cycle)]
    if farm.variation_enabled:
        price *= 1 - SEASON_SCARCITY * farm.season_modifier(round_number)
        if farm.demand_surge_on(round_number):
            price *= SURGE_EGGS if kind == "eggs" else SURGE_DAIRY_MEAT
    return round(price, 3)


def effective_price(kind, farm):
    """What the farm is paid this round: the locked price when a contract is running, else the market's."""
    contract = farm.contracts.get(kind)
    if contract:
        return contract[0]
    return market_price(kind, farm.round_number, farm)


def commodity_multiplier(farm, herd_income, poultry, satellite):
    """The income factor from commodity prices: 1.0 unless the optional mode is on."""
    if not farm.commodities_enabled:
        return 1.0
    base = herd_income + poultry + satellite
    if base <= 0:
        return 1.0
    meat, dairy, eggs = (effective_price(kind, farm) for kind in COMMODITY_ORDER)
    herd_part = herd_income * (MEAT_SHARE_OF_HERD * meat + (1 - MEAT_SHARE_OF_HERD) * dairy)
    return (herd_part + poultry * eggs + satellite) / base


def can_sign_contract(farm, kind):
    return farm.commodities_enabled and kind in COMMODITIES and kind not in farm.contracts


def sign_contract(farm, kind):
    """Locks this round's market price for this round and the next two. True when signed."""
    if not can_sign_contract(farm, kind):
        return False
    farm.contracts[kind] = [market_price(kind, farm.round_number, farm), CONTRACT_ROUNDS]
    return True


def tick_contracts(farm):
    """Called as a round is advanced: every contract has been paid once more."""
    for kind in list(farm.contracts):
        farm.contracts[kind][1] -= 1
        if farm.contracts[kind][1] <= 0:
            del farm.contracts[kind]
