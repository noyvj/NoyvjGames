"""Continuum's simulation numbers: production, consumption, pollution, sprawl, habitat and relay constants, land health, growth,
NEUTRAL_EFFECTS (the effects seam) and the score-history limits. Ask for this file to tune a rate or a threshold.
Part of the split of the old single-file sim.py: see "File map" in games/continuum/CLAUDE.md.
"""

# --- production and consumption ---------------------------------------
FOOD_PER_FORAGER = 3.0
# Notably higher than foraging -- the real productivity jump settled
# agriculture gave over foraging/gathering (see
# continuum-real-world-sources.md's Agrarian sources, e.g. the National
# Geographic and HISTORY pieces on the Neolithic Revolution's storable
# surplus). Farmers still scale with the same tool_factor/land_health/
# food_yield_mult as foragers -- agriculture is better, not exempt from
# the land's own limits.
FOOD_PER_FARMER = 5.0
MATERIALS_PER_GATHERER = 2.0
TOOLS_PER_CRAFTER = 0.8
# Guild specialisation (Medieval+, see continuum-real-world-sources.md's
# Fiveable source on guild specialisation): a Guildmaster produces tools
# faster than an ordinary Crafter, the same "same job, more productive
# specialist" bump FOOD_PER_FARMER already gave Farmers over Foragers
# (roughly the same ~1.6x ratio). Guildmasters still route through the
# same craft_bonus/tool_yield_mult chain Crafters do -- one tool economy,
# not two, the same discipline Farmers/Farmland were held to.
TOOLS_PER_GUILDMASTER = 1.3
# Mechanization (Industrial+): a Factory Worker is a much bigger jump over a Gatherer than earlier role
# additions were, on purpose. Factory Workers use the same tool/land/yield chain and the same extraction
# total as Gatherers: one materials economy.
MATERIALS_PER_FACTORY_WORKER = 5.0
MATERIALS_PER_TOOL = 1.0
KNOWLEDGE_PER_KEEPER = 0.6

FOOD_PER_PERSON = 2.0
BASE_FOOD_STORAGE = 30.0

# --- surplus and trade (Agrarian+) --------------------------------------
# Per continuum-real-world-sources.md's Agrarian sources (National
# Geographic/HISTORY on storable surplus; EBSCO on surplus enabling
# specialization), once a settlement has reached the Agrarian era, food
# that would otherwise spoil past storage capacity is partly preserved as
# `surplus` instead of pure waste -- an abstraction of early trade/barter
# networks absorbing what a purely subsistence settlement would have lost.
# The rest still spoils; see CityState.advance_season()'s spoilage step.
SURPLUS_CONVERSION_RATE = 0.4

# --- canals and coordinated labor (Classical+) --------------------------
# Per continuum-real-world-sources.md's Classical sources (The Getty and
# TheCollector on Uruk/Sumer): canal-fed irrigation is what let a city scale
# past what unaided farmland could feed, but the same sources are explicit
# that canal management required *centralized planning and coordinated
# labor* -- it wasn't self-running infrastructure. That's modelled directly:
# a canal's yield bonus is scaled by how fully it is staffed by
# Administrators (capped at 1.0), so a canal built with nobody assigned to
# run it contributes nothing yet -- the building alone isn't the lesson,
# the coordinated labor is. See CityState.advance_season()'s harvest step.
CANAL_YIELD_BONUS = 0.5  # additive multiplier on farmer food output per fully-staffed canal
ADMINISTRATORS_PER_CANAL = 2  # administrators needed to fully staff one canal

# --- public works and shock resilience (Medieval+) ----------------------
# Public Works has no production formula: it is about mitigating risk and is read only by
# sustainability.resilience(). This is how many people one building protects.
PUBLIC_WORKS_COVERAGE_PER_BUILDING = 15.0

# --- pollution and the growth-side cost of industry (Industrial+) -------
# The first growth-vs-livability trade-off that is mechanical, not only a score. `pollution` is a lagged
# 0..1 stock like land_health: this season's output affects NEXT season's growth. Factory Workers make it,
# Sanitation Works (built, not staffed) absorb it and a small natural decay always pulls it down.
POLLUTION_PER_FACTORY_WORKER = 0.02  # pollution added per assigned factory worker per season
POLLUTION_NATURAL_DECAY = 0.015  # baseline pollution lost per season regardless of sanitation
SANITATION_ABSORPTION_PER_BUILDING = 0.05  # pollution absorbed per Sanitation Works per season
# How much of GROWTH_RATE is lost at full (1.0) pollution -- the direct
# mechanical read of the Economic Journal source's "measurably reduced
# long-run city growth" finding. Deliberately a SOFT, proportional cost
# (scales the growth rate down) rather than land_health's HARD gate
# (blocks growth outright below GROWTH_MIN_LAND_HEALTH) -- a different
# shape on purpose, since the source describes pollution slowing growth,
# not stopping it dead the way a truly exhausted plot of land would.
POLLUTION_GROWTH_PENALTY_WEIGHT = 0.6

# --- sprawl and the growth-side cost of unmanaged density (Digital+) ----
# A second lagged 0..1 stock, on a different lever from pollution: sprawl amplifies the land pressure of
# existing extraction (season loop step 8) instead of cutting GROWTH_RATE. Growth that outpaces density
# makes it; Urban Planners (role) and Transit Hubs (building) bring it down, plus a small natural decay.
SPRAWL_PER_NEW_RESIDENT = 0.05  # sprawl added per person of season growth, left unmanaged
PLANNER_SPRAWL_MITIGATION = 0.03  # sprawl reduced per assigned planner per season
TRANSIT_HUB_ABSORPTION_PER_BUILDING = 0.05  # sprawl absorbed per Transit Hub per season
SPRAWL_NATURAL_DECAY = 0.01  # baseline sprawl lost per season regardless of investment
# How much extra land pressure the same extraction creates at full (1.0)
# sprawl -- a sprawled-out settlement needs more roads, pipes and cleared
# land to support the same production, so the SAME extraction total leaves
# a bigger real footprint. This is genuinely different in shape from
# POLLUTION_GROWTH_PENALTY_WEIGHT: pollution scales GROWTH_RATE directly
# (a new lever), sprawl instead scales `extraction` itself (an existing
# lever, present since Phase 1) before it's compared against the land's
# sustainable yield -- so a heavily-sprawled Digital settlement can trip
# land_health's existing hard GROWTH_MIN_LAND_HEALTH gate for the exact
# same reason an over-harvesting Tribal one always could, not through a
# second, parallel growth formula.
SPRAWL_EXTRACTION_PENALTY_WEIGHT = 0.5

# --- off-world habitat layout and usability (Space Age+) ----------------
# Deliberately not another growth penalty. habitat_capacity() is read only by sustainability.provisions()
# as a fourth basic need. A Habitat Ring counts only as far as Habitat Architects have designed its layout
# (capped at 1.0), the same pairing as canals and Administrators.
RING_CAPACITY_PER_BUILDING = 30.0  # people one FULLY-architected ring can serve well
ARCHITECTS_PER_RING = 3  # architects needed to fully realise one ring's layout

# --- regional relay network (Relay Age+) ------------------------------
# The settlement as a network: a core plus holdings.
#   - Each Relay Station houses HOLDING_RESIDENTS_PER_RELAY people in a holding (they count toward
#     population and housing) and, while it is kept supplied, opens RELAY_LAND_YIELD of extra sustainable
#     land yield.
#   - A holding needs OUTLYING_SUPPLY_PER_RESIDENT of banked `surplus` per person each season, limited by
#     Wayfinders (WAYFINDER_CARRY each), by stations (RELAY_THROUGHPUT each) and by what is in store.
#   - `outlying_served` (0..1, lagged like land_health) is the share of that need last delivery met. It
#     scales the land bonus and drives an equity gap between sites in sustainability.py.
HOLDING_RESIDENTS_PER_RELAY = 6
RELAY_LAND_YIELD = 6.0
OUTLYING_SUPPLY_PER_RESIDENT = 1.0
WAYFINDER_CARRY = 2.0
RELAY_THROUGHPUT = 9.0

# Tools multiply every gathering yield, capped at one tool per person —
# a settlement can't get more out of the land by hoarding axes nobody holds.
TOOL_EFFECT = 0.5
TOOL_DECAY_RATE = 0.08

# --- land ---------------------------------------------------------------
# The heart of the sustainability model, and the reason a small settlement
# can out-score a large one: the land yields a finite amount per season, and
# taking more than that degrades it, which cuts every future yield. Staying
# under the line lets it recover.
LAND_SUSTAINABLE_YIELD = 26.0
LAND_DEGRADE_PER_UNIT = 0.006
LAND_REGEN = 0.03
MIN_LAND_HEALTH = 0.15

# --- population dynamics ------------------------------------------------
# Growth accrues as progress rather than firing on a dice roll, so growth is
# a readable consequence of surplus and housing rather than luck.
GROWTH_RATE = 0.35
STARVATION_SEVERITY = 0.5
GROWTH_MIN_LAND_HEALTH = 0.3

# Seasons of stored food that counts as a full buffer (used by the
# resilience half of the sustainability score, and as the growth threshold).
BUFFER_SEASONS = 3.0


# --- research effects seam ---------------------------------------------
# Milestone 3's research tree aggregates its researched nodes into a dict
# of exactly these keys. Milestone 1 runs on the neutral version, so the
# simulation never needs to know whether a tree exists.
NEUTRAL_EFFECTS = {
    "food_yield_mult": 1.0,
    "materials_yield_mult": 1.0,
    "tool_yield_mult": 1.0,
    "knowledge_mult": 1.0,
    "regen_mult": 1.0,  # raises the land's sustainable yield and recovery rate
    "extraction_efficiency": 1.0,  # <1 = less land pressure per unit harvested
    "food_storage_bonus": 0.0,
    "housing_bonus": 0.0,
    "culture_bonus": 0.0,
    "equity_bonus": 0.0,  # consumed by sustainability.py, not by the sim
    "resilience_bonus": 0.0,  # ditto
    # Additive on top of SURPLUS_CONVERSION_RATE (Milestone 8) -- still the
    # one research seam, just one more key in the same dict.
    "surplus_conversion_bonus": 0.0,
    # Additive on top of CANAL_YIELD_BONUS (Milestone 9) -- same seam again.
    "canal_yield_bonus": 0.0,
    # Additive multiplier on Public Works' per-building coverage (Milestone
    # 10) -- same shape as housing_bonus/culture_bonus above (a capacity
    # multiplier), not a yield key, since Public Works has no production
    # formula for a yield key to modify in the first place.
    "public_works_bonus": 0.0,
    # Industrial (Milestone 11) -- a multiplicative key at a 1.0 base, same
    # as food_yield_mult/materials_yield_mult above: reduces how much
    # pollution a Factory Worker generates per season (smoke-abatement
    # research, not sanitation infrastructure -- see sanitation_bonus below
    # for the building-side lever).
    "pollution_output_mult": 1.0,
    # Additive multiplier on Sanitation Works' per-building absorption --
    # same capacity-multiplier shape as public_works_bonus above.
    "sanitation_bonus": 0.0,
    # Digital (Milestone 12) -- a multiplicative key at a 1.0 base, same
    # shape as pollution_output_mult above: reduces how much sprawl a
    # season of unmanaged population growth produces (data-driven zoning
    # research, not Transit Hubs' own building-side lever -- see
    # transit_bonus below for that).
    "sprawl_output_mult": 1.0,
    # Additive multiplier on Transit Hubs' per-building absorption -- same
    # capacity-multiplier shape as public_works_bonus/sanitation_bonus.
    "transit_bonus": 0.0,
    # Space Age (Milestone 13) -- additive on top of how far Architects'
    # staffing already stretches a Habitat Ring's layout quality (see
    # habitat_capacity() below), the same capacity-multiplier shape as
    # public_works_bonus/sanitation_bonus/transit_bonus above.
    "habitat_layout_bonus": 0.0,
    # Relay Age (R2-K26) -- additive multiplier on each Relay Station's
    # throughput ceiling (see relay_throughput() below), the same capacity-
    # multiplier shape as the *_bonus keys above.
    "relay_bonus": 0.0,
}


def effects_or_neutral(effects):
    """Fills in any missing keys, so a partial effects dict is always safe."""
    if not effects:
        return dict(NEUTRAL_EFFECTS)
    merged = dict(NEUTRAL_EFFECTS)
    merged.update(effects)
    return merged


# Z25 (planning/TODO.md): score_history was append-only and uncapped, and
# every one of the seven possible era_snapshots embeds a full copy of it at
# time-of-snapshot -- so the save grew faster than linearly as more eras
# completed, the same shape log.Chronicle's own MAX_ENTRIES cap already
# guards against elsewhere in this game. Capped here, the same 60-entry
# size as Chronicle, for consistency rather than a separately-tuned number.
SCORE_HISTORY_MAX_ENTRIES = 60
# The two thresholds `_ever_recovered_from_collapse`-shaped logic has always
# used (see game.py's achievement check) -- named here now that the
# "lowest ever seen, then later recovered" tracking moved onto CityState
# itself so the cap above can't quietly break that achievement.
SCORE_COLLAPSE_THRESHOLD = 30
SCORE_RECOVERY_THRESHOLD = 70
