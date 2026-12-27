"""Continuum — the sustainability / livability score, there from the first era.

"A tribal settlement can be more sustainable than a poorly planned industrial one": every input is a
RATIO, never a count, so doubling a settlement along with all it needs is score-neutral. The score is a
pure function of a CityState and the research effects (no hidden state), so any snapshot can be scored.

Four components, weighted equally (a judgement call; see COMPONENT_WEIGHTS):
- Livability: fed, housed, part of something (the average of the basic provisions; habitat usability
  joins them from Space Age).
- Equity: bounded by the LEAST-met need and penalised for lopsidedness. Surplus hoarding (Agrarian+),
  sprawl (Digital+) and the core/holdings gap (Relay) cost equity.
- Resource balance: living inside what the land gives (land health, harvest against sustainable yield,
  pollution from Industrial).
- Resilience: food buffer, tools, spread of work; overextended administration (Classical+) and public
  works (Medieval+).
"""

import sim

COMPONENTS = ["livability", "equity", "balance", "resilience"]

# --- K18: opt-in stricter "hard mode" sustainability variant -------------
# planning/TODO.md's K18: "an opt-in toggle that tightens the
# sustainability mechanic's thresholds/penalties", the same "optional
# stricter variant" shape Grid's own difficulty toggles established. Reads
# `state.hard_mode` directly (via `is_hard_mode()` below) rather than
# threading a new parameter through every component function's signature:
# every function in this module already takes `state`, so this is zero new
# plumbing, the same reason era-gating already reads `state.era` directly
# instead of being passed in separately.
HARD_MODE_PENALTY_MULTIPLIER = 1.5


def is_hard_mode(state):
    """True if hard mode is on. `getattr(..., False)` rather than
    `state.hard_mode` directly, so a `CityState` restored from a save
    written before this field existed (or a bare object built by an older
    test/fixture) reads as ordinary difficulty rather than raising."""
    return bool(getattr(state, "hard_mode", False))


def _penalty_multiplier(state):
    """1.0 normally, HARD_MODE_PENALTY_MULTIPLIER once hard mode is on --
    applied to every era-specific score-side PENALTY in this file (surplus
    hoarding, urban sprawl, industrial pollution, administrative
    overextension). Deliberately not applied to the one score-side BONUS
    (Medieval's public-works resilience bonus, see below) -- K18 asks for
    stricter thresholds/penalties, not a worse bonus, and a settlement
    that has actually paid ahead for a shock shouldn't be punished by a
    difficulty toggle for doing the sustainable thing."""
    return HARD_MODE_PENALTY_MULTIPLIER if is_hard_mode(state) else 1.0


COMPONENT_LABEL = {
    "livability": "Livability",
    "equity": "Equity",
    "balance": "Resource balance",
    "resilience": "Resilience",
}

COMPONENT_WEIGHTS = {
    "livability": 0.25,
    "equity": 0.25,
    "balance": 0.25,
    "resilience": 0.25,
}

# How hard lopsided provision is punished in the equity component: at 0.5,
# a settlement whose best-met need is fully met and whose worst is not met
# at all loses half of what its worst-met need earned it.
EQUITY_SPREAD_PENALTY = 0.5


def _clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def _ratio(have, needed):
    """`have / needed`, capped at 1 — surplus beyond a need doesn't score."""
    if needed <= 0:
        return 1.0
    return _clamp(have / needed)


# --- the three basic provisions ---------------------------------------
def food_security(state):
    """The share of the settlement that ate last season."""
    return _clamp(state.fed_fraction)


def shelter_adequacy(state, effects=None):
    return _ratio(state.housing_capacity(effects), state.population)


def social_provision(state, effects=None):
    """Whether the settlement's hearths/gathering places serve everyone."""
    return _ratio(state.culture_capacity(effects), state.population)


# --- Space Age+ : off-world habitat usability ---------------------------
# Whether the layout actually works for the people living in it is a livability question, so it is a
# fourth basic provision (see provisions()), not another penalty or bonus.
def habitat_usability(state, effects=None):
    """0..1 -- how much of the population is well-served by the layout of
    its off-world Habitat Rings, not merely housed by them. 1.0 (a neutral
    "not a problem here") for any era before Space Age, so every
    pre-Milestone-13 provisions()/livability()/equity() result is
    byte-identical to before this function existed."""
    if sim.era_index(state.era) < sim.era_index("space"):
        return 1.0
    effects = sim.effects_or_neutral(effects)
    return _ratio(state.habitat_capacity(effects), state.population)


def provisions(state, effects=None):
    """The settlement's basic needs, each 0..1 — three through Digital,
    a fourth (habitat_usability) from Space Age on. The fourth is only
    ever appended once the era is actually reached, not merely computed
    and left at its neutral 1.0: including a constant 1.0 unconditionally
    would still change livability()'s average denominator for every era
    before Space Age, the same trap Milestone 8's role_diversity() fix
    (CLAUDE.md's Phase 1 build notes) already had to correct for once."""
    values = [
        food_security(state),
        shelter_adequacy(state, effects),
        social_provision(state, effects),
    ]
    if sim.era_index(state.era) >= sim.era_index("space"):
        values.append(habitat_usability(state, effects))
    return values


# --- the four components (each 0..1) -----------------------------------
def livability(state, effects=None):
    """The average of the settlement's basic provisions.

    Takes `effects` because shelter, social provision and (from Space Age
    on) habitat usability are all read through capacities that research
    can raise; it has no bonus key of its own.
    """
    values = provisions(state, effects)
    return _clamp(sum(values) / len(values))


# --- Agrarian+ : surplus hoarding --------------------------------------
# Surplus made the first hierarchies, so banking much of it PER PERSON costs equity, capped against a
# fixed fair share.
SURPLUS_FAIR_SHARE = 20.0  # surplus-per-capita above this reads as "hoarded"
SURPLUS_HOARDING_PENALTY_WEIGHT = 0.3  # max equity knocked off at full pressure


def _surplus_hoarding_penalty(state):
    """0..SURPLUS_HOARDING_PENALTY_WEIGHT — zero for any era before
    Agrarian, so every pre-Milestone-8 Tribal-era equity() result is
    unchanged by this function's mere existence."""
    if sim.era_index(state.era) < sim.era_index("agrarian"):
        return 0.0
    if state.population <= 0:
        return 0.0
    per_capita = state.resources.get("surplus", 0.0) / state.population
    pressure = _clamp(per_capita / SURPLUS_FAIR_SHARE)
    return pressure * SURPLUS_HOARDING_PENALTY_WEIGHT * _penalty_multiplier(state)


# --- Digital+ : urban sprawl's equity cost ------------------------------
# Unplanned growth leaves part of a city badly served. state.sprawl is already a 0..1 stock, so no
# per-capita work is needed.
URBAN_SPRAWL_PENALTY_WEIGHT = 0.25  # max equity knocked off at full (1.0) sprawl


def _urban_sprawl_penalty(state):
    """0..URBAN_SPRAWL_PENALTY_WEIGHT — zero for any era before Digital, so
    every pre-Milestone-12 equity() result is unchanged by this function's
    mere existence."""
    if sim.era_index(state.era) < sim.era_index("digital"):
        return 0.0
    return _clamp(state.sprawl) * URBAN_SPRAWL_PENALTY_WEIGHT * _penalty_multiplier(state)


# --- Relay Age+ : the core/holdings equity gap --------------------------
# Equity measured BETWEEN sites: the holdings' outlying_served against how well the core provides for
# itself (sources in info_content.py's "relay" entry).
REGIONAL_GAP_PENALTY_WEIGHT = 0.5  # share of the core-vs-holdings gap knocked off equity


def _regional_gap_penalty(state, core_equity):
    """0..REGIONAL_GAP_PENALTY_WEIGHT -- zero before the Relay Age, zero
    with no holdings, and zero whenever the holdings are served at least as
    well as the core. `outlying_served` is already a 0..1 ratio, so no
    per-capita division is needed to keep it scale-neutral."""
    if sim.era_index(state.era) < sim.era_index("relay"):
        return 0.0
    if state.holdings_residents() <= 0:
        return 0.0
    served = _clamp(getattr(state, "outlying_served", 1.0))
    gap = max(0.0, core_equity - served)
    return gap * REGIONAL_GAP_PENALTY_WEIGHT * _penalty_multiplier(state)


def equity(state, effects=None):
    """Bounded by the least-met need, then penalised for lopsidedness (and,
    from the Agrarian era on, for hoarding surplus per capita; from the
    Digital era on, for letting unmanaged growth outpace planning; from
    Space Age on, `provisions()` itself grows a fourth need — habitat
    usability — so a badly-laid-out ring habitat can become the new
    worst-off need this function bounds against, through the exact same
    plumbing, with no extra code here).

    Using the minimum rather than the mean is the whole point: a need met
    for 40% of people means 60% of people go without, and no amount of
    over-provision elsewhere makes that equitable.
    """
    effects = sim.effects_or_neutral(effects)
    values = provisions(state, effects)
    worst = min(values)
    spread = max(values) - worst
    base = worst * (1.0 - EQUITY_SPREAD_PENALTY * spread)
    base -= _surplus_hoarding_penalty(state)
    base -= _urban_sprawl_penalty(state)
    # The regional gap is applied AFTER the research bonus on purpose: by the
    # Relay Age the tree's accumulated equity_bonus is large enough to
    # saturate the component on its own, and a term applied before it would
    # be washed out -- the core's equity is what the holdings are measured
    # against, bonuses included.
    core = _clamp(base + effects["equity_bonus"])
    return _clamp(core - _regional_gap_penalty(state, core))


def balance(state, effects=None):
    """Land health, and whether the last harvest stayed within its limit
    (and, from the Industrial era on, how much pollution has built up).

    Takes `effects` only to match the shared component signature — the land
    modifiers reach this through `last_sustainable_yield`, which the season
    loop has already computed with them applied.
    """
    extraction = state.last_extraction
    limit = state.last_sustainable_yield
    # `extraction <= 0` is redundant for any sane limit, and deliberately
    # kept: it is what stops a corrupt save with a negative limit from
    # dividing by a zero extraction below.
    if extraction <= limit or extraction <= 0:
        harvest = 1.0
    else:
        harvest = _clamp(limit / extraction)
    base = _clamp((_clamp(state.land_health) + harvest) / 2.0)
    base -= _industrial_pollution_penalty(state)
    return _clamp(base)


# --- Industrial+ : pollution's cost to resource balance -----------------
# Pollution also slows growth (CityState.advance_season()); this is the score side.
INDUSTRIAL_POLLUTION_PENALTY_WEIGHT = 0.3  # max balance knocked off at full (1.0) pollution


def _industrial_pollution_penalty(state):
    """0..INDUSTRIAL_POLLUTION_PENALTY_WEIGHT — zero for any era before
    Industrial, so every pre-Milestone-11 balance() result is unchanged by
    this function's mere existence. `state.pollution` is already a 0..1
    ratio-like stock (see sim.py's own build-up/decay model), not a raw
    count, so — unlike every prior era-specific adjustment in this file —
    no extra per-capita ratio work is needed here to keep it scale-neutral."""
    if sim.era_index(state.era) < sim.era_index("industrial"):
        return 0.0
    return _clamp(state.pollution) * INDUSTRIAL_POLLUTION_PENALTY_WEIGHT * _penalty_multiplier(state)


# --- Classical+ : administrative overextension (Milestone 9) ------------
# continuum-real-world-sources.md's Classical sources (The Getty,
# TheCollector) are explicit that canal-fed irrigation only worked because
# it was *centrally planned and coordinated* -- administration was real
# labor, not a free multiplier. That cuts both ways: a settlement that
# pours a large share of its workforce into Administrators, beyond what its
# canals actually need staffed, isn't investing in coordination so much as
# hollowing out its own productive capacity — coordinating labor that has
# nothing left to coordinate is exactly the kind of top-heavy arrangement
# that has nothing to fall back on if a season goes badly. That is a
# resilience question ("could it survive a bad season?"), not an equity one
# the way Agrarian's surplus-hoarding penalty was — nobody is being denied
# anything here, the settlement is just structurally top-heavy. Ratio-based
# like every other input in this file: the *share* of the assigned
# workforce in Administrators, not the raw headcount, so a bigger
# settlement isn't penalised just for having a bigger raw number of them.
ADMIN_SHARE_FAIR_LIMIT = 0.2  # administrator share of the workforce below this is unpenalised
ADMIN_OVEREXTENSION_PENALTY_WEIGHT = 0.25  # max resilience knocked off at full pressure


def _administrative_overextension_penalty(state):
    """0..ADMIN_OVEREXTENSION_PENALTY_WEIGHT — zero for any era before
    Classical, so every pre-Milestone-9 resilience() result is unchanged by
    this function's mere existence."""
    if sim.era_index(state.era) < sim.era_index("classical"):
        return 0.0
    assigned = state.assigned_workers()
    if assigned <= 0:
        return 0.0
    share = state.allocation.get("administrators", 0) / assigned
    pressure = _clamp((share - ADMIN_SHARE_FAIR_LIMIT) / (1.0 - ADMIN_SHARE_FAIR_LIMIT))
    return pressure * ADMIN_OVEREXTENSION_PENALTY_WEIGHT * _penalty_multiplier(state)


# --- Medieval+ : public-works shock resilience (Milestone 10) -----------
# continuum-real-world-sources.md's Medieval sources (SAGE's Coomans &
# Hermenault on Ghent, and JHU Press's Magnusson on medieval England,
# literally titled "Urban Infrastructure in Medieval England: Sustainability
# and Resilience") are explicit that medieval public-works spending was
# specifically *risk mitigation* -- floods, disease, military vulnerability
# -- not output growth. That is a genuinely different shape from both prior
# eras' adjustments: Agrarian's surplus-hoarding penalty punished a
# hoarding *imbalance*, and Classical's administrative-overextension
# penalty punished a labor-allocation *imbalance*; Medieval's sources
# describe no equivalent imbalance to punish -- investing in flood/disease/
# fire mitigation ahead of a bad season is simply, unconditionally a good
# hedge, so this is deliberately the tree's first BONUS rather than another
# penalty (see CLAUDE.md's Milestone 10 build notes for the fuller
# reasoning, including why this doesn't force Classical's staffing-
# dependency shape onto a source that isn't about coordinated labor).
# Ratio-based like every other input in this file: per-capita COVERAGE
# (state.public_works_coverage()), not a raw building count, so a bigger
# settlement isn't credited just for building more in absolute terms.
PUBLIC_WORKS_RESILIENCE_BONUS_WEIGHT = 0.2  # max resilience GAINED at full per-capita coverage


def _public_works_resilience_bonus(state, effects=None):
    """0..PUBLIC_WORKS_RESILIENCE_BONUS_WEIGHT — zero for any era before
    Medieval, so every pre-Milestone-10 resilience() result is unchanged by
    this function's mere existence. Building-based, not allocation-based,
    so — unlike the Classical overextension penalty — it has no interaction
    with role_diversity() to isolate against: it doesn't touch `allocation`
    at all."""
    if sim.era_index(state.era) < sim.era_index("medieval"):
        return 0.0
    if state.population <= 0:
        return 0.0
    effects = sim.effects_or_neutral(effects)
    coverage_ratio = _ratio(state.public_works_coverage(effects), state.population)
    return coverage_ratio * PUBLIC_WORKS_RESILIENCE_BONUS_WEIGHT


def resilience(state, effects=None):
    effects = sim.effects_or_neutral(effects)
    seasons_of_food = state.population * sim.FOOD_PER_PERSON * sim.BUFFER_SEASONS
    food_buffer = _ratio(state.resources["food"], seasons_of_food)
    tool_readiness = _ratio(state.resources["tools"], state.population)
    diversity = _clamp(state.role_diversity())
    base = (food_buffer + tool_readiness + diversity) / 3.0
    base -= _administrative_overextension_penalty(state)
    base += _public_works_resilience_bonus(state, effects)
    return _clamp(base + effects["resilience_bonus"])


COMPONENT_FUNCTIONS = {
    "livability": livability,
    "equity": equity,
    "balance": balance,
    "resilience": resilience,
}


def components(state, effects=None):
    """All four components as 0..1 values, keyed by component id."""
    return {name: COMPONENT_FUNCTIONS[name](state, effects) for name in COMPONENTS}


def _weighted(values):
    """The 0..100 headline number for an already-computed component dict."""
    total = sum(values[name] * COMPONENT_WEIGHTS[name] for name in COMPONENTS)
    weight = sum(COMPONENT_WEIGHTS[name] for name in COMPONENTS)
    return _clamp(total / weight, 0.0, 1.0) * 100.0


def score(state, effects=None):
    """The headline sustainability/livability score, 0..100."""
    return _weighted(components(state, effects))


def evaluate(state, effects=None):
    """Score plus components, all on the 0..100 scale the UI displays.

    Both halves come out of one `components()` call: the render path asks
    for the score and the breakdown together every frame, so recomputing
    the four components for the score would be doing the same work twice.
    """
    values = components(state, effects)
    return {
        "score": _weighted(values),
        "components": {name: values[name] * 100.0 for name in COMPONENTS},
    }


# --- narration ----------------------------------------------------------
# The five score bands, ascending. Exposed as a constant (rather than only
# implicit in score_label()'s if/elif chain below) so other modules that
# need to compare "did this get better or worse" -- log.py's
# livability-shift trigger, transition.py's transition-readiness check
# (Milestone 6/7) -- share one source of truth for the ordering instead of
# each keeping its own copy in sync by hand.
SCORE_LABELS = ["Collapsing", "Failing", "Strained", "Steady", "Thriving"]

# Ordinary thresholds, ascending, paired 1:1 with SCORE_LABELS[1:].
SCORE_LABEL_THRESHOLDS = [30, 50, 70, 85]

# K18: the same five bands, raised -- a settlement needs to be doing
# genuinely better to earn the same label, which is what "tightens the
# sustainability mechanic's thresholds" means for the *narration* half of
# the mechanic (the *penalty* half is `_penalty_multiplier()` above). This
# also raises the bar `transition.py`'s own TRANSITION_REQUIREMENTS reads
# through `score_label()`, since a era-transition's "at least Strained"
# style requirement is stated in label terms, not a raw number.
HARD_SCORE_LABEL_THRESHOLDS = [38, 58, 78, 92]


def score_label(value, hard_mode=False):
    thresholds = HARD_SCORE_LABEL_THRESHOLDS if hard_mode else SCORE_LABEL_THRESHOLDS
    if value >= thresholds[3]:
        return SCORE_LABELS[4]
    if value >= thresholds[2]:
        return SCORE_LABELS[3]
    if value >= thresholds[1]:
        return SCORE_LABELS[2]
    if value >= thresholds[0]:
        return SCORE_LABELS[1]
    return SCORE_LABELS[0]


def _weakest(values):
    return min(COMPONENTS, key=lambda name: values[name])


def weakest_component(state, effects=None):
    """The component the UI highlights — one definition of "worst", shared
    with `score_note()` so the highlighted line and the note can't disagree."""
    return _weakest(components(state, effects))


def score_note(state, effects=None):
    """One line naming what is dragging the settlement down."""
    values = components(state, effects)
    weakest = _weakest(values)
    if values[weakest] >= 0.85:
        return "Nothing here is going badly. This is a good place to live."
    return {
        "livability": "People are going without — food, shelter, or somewhere to gather.",
        "equity": "The settlement provides well for some and poorly for others.",
        "balance": "The settlement is taking more from the land than it gives back.",
        "resilience": "Nothing is held in reserve. One bad season would be very bad.",
    }[weakest]
