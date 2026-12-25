"""Fixed numbers and content tables: costs, capacity and policy definitions, strain levels, the Crisis Calendar and Council tables, autopilot choices, star goals, plus the small pure helpers (trend arrows, sparklines, number checks). No state."""

import re

import seed as seed_lib  # shared/seed.py, written next to this file by boot.js

STARTING_FUNDS = 300.0

# A receiving region has some baseline economic activity of its own,
# independent of any arrivals — this is what lets a region build capacity
# ahead of pressure, not just react to it once people are already arriving.
BASE_REGIONAL_INCOME_PER_ROUND = 50.0

CAPACITY_TYPES = ["housing", "services", "infrastructure"]

CAPACITY_LABEL = {
    "housing": "Housing",
    "services": "Integration Services",
    "infrastructure": "Infrastructure",
}

CAPACITY_ICON = {
    "housing": "\U0001F3E0",
    "services": "\U0001F4DA",
    "infrastructure": "\U0001F6E0️",
}

# I7: a one-line effect summary per capacity investment row, since
# previously this was only explained inside the pressure section's info
# toggle -- easy to miss from the investment row itself, where the
# decision actually gets made.
CAPACITY_EFFECT_SUMMARY = {
    "housing": "Reduces strain. Doesn't speed up integration.",
    "services": "Reduces strain, and is the only capacity that moves pending arrivals to integrated.",
    "infrastructure": "Reduces strain. Doesn't speed up integration.",
}

INVEST_COST = {
    "housing": 20.0,
    "services": 20.0,
    "infrastructure": 25.0,
}

# Capacity units gained per investment — infrastructure is the most
# expensive but also the most durable/broadly useful, which M3's strain
# system will lean on.
CAPACITY_PER_INVESTMENT = {
    "housing": 10.0,
    "services": 8.0,
    "infrastructure": 6.0,
}

# I1 (planning/TODO.md "Per-game: Drift"): a second receiving region, a
# neighbouring district with a different starting profile -- plenty of
# housing already but no integration services, little money, and a higher
# background pressure -- that the player runs alongside the main region
# (opens after NEIGHBOR_MIN_ROUND rounds, so the core loop comes first).
# I7 links the two: a well-prepared main region can send funds to the
# neighbour (NEIGHBOR_SUPPORT_AMOUNT each time, only while its own strain is
# below "strained" and it keeps a NEIGHBOR_SUPPORT_RESERVE cushion), and it
# has a reason to: a neighbour left in critical strain pushes
# NEIGHBOR_SPILLOVER_ARRIVALS extra people per round on into the main region.
NEIGHBOR_MIN_ROUND = 3
NEIGHBOR_START_FUNDS = 100.0
NEIGHBOR_START_HOUSING = 30.0
NEIGHBOR_START_ARRIVALS = 20.0
NEIGHBOR_START_SEVERITY = 3.0
NEIGHBOR_SUPPORT_AMOUNT = 40.0
NEIGHBOR_SUPPORT_RESERVE = 60.0
NEIGHBOR_SPILLOVER_ARRIVALS = 4.0

# I3: the policy toolkit -- three named, real-world-grounded institutional
# levers, offered beside (not instead of) the abstract housing/services/
# infrastructure split. Each can be strengthened POLICY_MAX_LEVEL times for a
# growing price; the effects are small, permanent and specific:
#   credentialing   -- streamlined recognition of foreign qualifications puts
#                      arrivals' skills to work sooner: integrated people
#                      contribute more funds back each round.
#   language_access -- funded language classes and interpreters let services
#                      reach people faster: higher integration throughput.
#   sponsorship     -- community and private sponsorship networks absorb part of
#                      the load informally: extra effective capacity against
#                      strain.
POLICIES = {
    "credentialing": {
        "label": "Streamlined Credentialing", "icon": "\U0001F4DC",
        "blurb": "+15% funds contributed back by integrated people, per level.",
        "effect_per_level": 0.15,
    },
    "language_access": {
        "label": "Language-Access Funding", "icon": "\U0001F5E3\uFE0F",
        "blurb": "+15% integration throughput, per level.",
        "effect_per_level": 0.15,
    },
    "sponsorship": {
        "label": "Community Sponsorship", "icon": "\U0001F91D",
        "blurb": "+6 effective capacity against strain, per level.",
        "effect_per_level": 6.0,
    },
}
# I29: cross-region learning. Bringing any region to Thriving once teaches the
# player's institutions something that carries over: every region started after
# that gets LEARNING_INTEGRATION_BONUS faster integration, permanently. Kept per
# browser (like the personal best, deliberately not part of a save code), and
# only for regions that BEGIN after the unlock, so the region that earned it
# doesn't double-dip.
LEARNING_STORAGE_KEY = "drift_cross_region_learning_v1"
LEARNING_INTEGRATION_BONUS = 0.10

# I25: the second wave. Once the first arrivals have largely integrated (and at
# least SECOND_WAVE_MIN_ROUND rounds have passed) a larger wave arrives for
# SECOND_WAVE_ROUNDS rounds at SECOND_WAVE_ARRIVALS_MULTIPLIER times the usual
# arrivals: a test of whether the capacity and services you built actually
# hold, not a punishment. It is announced the round before it lands, happens
# once per region, and ends with a plain verdict. The verdict is "held" if
# strain never left the stable/strained bands during the wave.
SECOND_WAVE_MIN_ROUND = 10
SECOND_WAVE_TRIGGER_INTEGRATION = 0.7
SECOND_WAVE_ROUNDS = 5
SECOND_WAVE_ARRIVALS_MULTIPLIER = 2.0

POLICY_BASE_COST = 60.0
POLICY_MAX_LEVEL = 3

# Displacement pressure: background climate severity rises steadily and
# largely outside the player's control (mirrors Thaw's background
# trajectory), and arrivals each round scale with it. This is the
# pressure the region's capacity gets measured against starting in
# Milestone 3 — not something the player causes or can dial down, only
# something they can prepare for.
BACKGROUND_SEVERITY_RISE_PER_ROUND = 0.5
BASE_ARRIVALS_PER_ROUND = 5.0
ARRIVALS_PER_SEVERITY_POINT = 3.0

# I13 -- opt-in "accelerated background severity" difficulty variant, same
# pattern as Grid's C16/C4 opt-in toggles: off by default, persisted
# across save/load, and it only ever changes how fast background_severity
# itself rises -- never touches arrivals_this_round()/strain math directly
# (those already scale off background_severity, so this one knob is
# enough to make the whole run harder without a second parallel system).
ACCELERATED_SEVERITY_MULTIPLIER = 2.0

# Strain: how much cumulative arrivals outrun cumulative capacity. Soft
# consequence only — strain eats into the region's own income (service
# shortfalls and friction cost money) but never blocks play or zeroes
# funds outright, since strain_fraction is naturally capped at 1.0.
STRAIN_LEVEL_THRESHOLDS = [
    (0.0, "stable"),
    (0.25, "strained"),
    (0.6, "critical"),
]

# Integration payoff: services capacity is the region's throughput for
# moving arrived people from "pending" to "integrated" — language,
# employment, education access. Integrated people contribute back to
# the regional economy every round after that, which is what makes
# integration net-positive rather than a permanent drain: a services
# investment (cost 20, +8 capacity) pays for itself in about 6 rounds
# once integration ramps up (8 * 0.3 = 2.4 people/round * 1.5/person =
# 3.6 funds/round), and keeps paying indefinitely after that.
INTEGRATION_RATE_PER_SERVICES_UNIT = 0.3
INTEGRATION_CONTRIBUTION_PER_PERSON = 1.5

# Composite wellbeing: three separately-tracked sub-scores (0-100 each)
# rather than one blended number, per the plan's explicit instruction —
# keeps the end-state legible ("service quality is fine but cohesion is
# lagging" reads very differently from one number). Wellbeing score is
# their simple average.
WELLBEING_FUNDS_SCALE = 1000.0

# The "thriving" wellbeing band -- shared by wellbeing_message(), the I5
# one-time thriving callout, and the "thriving_region" achievement, so all
# three agree on exactly the same threshold rather than three separately
# hand-copied literals.
THRIVING_WELLBEING_SCORE = 70.0

# Iteration Pass 2 — long-horizon outcomes coda: a player-triggered
# epilogue projecting the current integrated population's descendants
# forward a few generations. Framed institutionally (workforce,
# community roles, regional contribution) per this game's sensitivity
# note in CLAUDE.md's Tech notes section — this is about the region's
# long-run outcome, not any one family's story. Deliberately a rough,
# modest projection
# (not "everything reaches 100"), so it reads as hopeful rather than
# implausible.
GENERATIONS_PROJECTED = 3
GENERATION_GROWTH_MULTIPLIER = 1.4
GENERATIONAL_GAP_CLOSURE = 0.75
GENERATIONAL_FUNDS_ROUNDS_EQUIVALENT = 20

# I11 -- how often a session-milestone snapshot is taken (every N
# completed rounds).
SESSION_MILESTONE_INTERVAL = 20


# Z25 save-payload audit: per-round history logs (arrivals_log/strain_log/
# wellbeing_log/subscore_log) previously grew by one entry per round with
# no cap at all -- unlike every sibling "rolling history" field elsewhere
# in this hub (Canopy's FOREST_LOG_MAX_ENTRIES, Tide's
# TICKER_FULL_HISTORY_LIMIT, Grid's WEATHER_LOG_MAX_ENTRIES, Trade
# Empire's TREND_HISTORY_MAX_POINTS). 200 matches the Canopy/Tide order of
# magnitude for a log meant to back a full-run trend graph rather than
# just a short recent window (Grid/Trade Empire's 30-entry caps back a
# much shorter recent-window display instead). A naive cap alone wasn't
# safe here: strain_log has two real consumers that need the FULL
# history, not a recent window -- average_strain()'s lifetime average
# and the "ever reached critical strain" achievement gate. Both are
# decoupled from the raw list below (see RegionState._strain_sum/
# _strain_count/_ever_critical_strain), so capping strain_log here can't
# silently turn the lifetime average into a rolling-window one or make
# the achievement un-earnable once the critical round rolls off the list.
DRIFT_LOG_MAX_ENTRIES = 200

REGION_NAME_MAX_LENGTH = 30

# I15 -- opt-in "crisis start": an already-strained region (fewer funds,
# people already arrived and waiting, severity already elevated).
CRISIS_START_FUNDS = 150.0
CRISIS_START_ARRIVALS = 60.0
CRISIS_START_SEVERITY = 2.0

# I19 -- mid-run reallocation: move a fixed block of committed capacity
# between types for a small funds fee, losing a fraction in the move.
REALLOCATION_UNITS = 10.0
REALLOCATION_FUNDS_COST = 10.0
REALLOCATION_LOSS_FRACTION = 0.2

# I6/I24 -- trend labelling.
TREND_WINDOW_ROUNDS = 5
TREND_TOLERANCE = 2.0


def trend_indicator(values, window=TREND_WINDOW_ROUNDS, tolerance=TREND_TOLERANCE):
    """improving / plateauing / declining, from the change across the
    last `window` entries. Too little history reads as plateauing."""
    if len(values) < 2:
        return "plateauing"
    delta = values[-1] - values[max(0, len(values) - 1 - window)]
    if delta > tolerance:
        return "improving"
    if delta < -tolerance:
        return "declining"
    return "plateauing"


TREND_ARROW = {"improving": "▲", "plateauing": "▶", "declining": "▼"}


def subscore_arrow(subscore_log, key):
    """I24: arrow for one sub-score, or '' before two rounds exist."""
    if len(subscore_log) < 2:
        return ""
    values = [entry.get(key, 0.0) for entry in subscore_log if isinstance(entry, dict)]
    return TREND_ARROW[trend_indicator(values, tolerance=1.0)]


SPARKLINE_ROUNDS = 20
SPARKLINE_WIDTH = 56
SPARKLINE_HEIGHT = 14


def sparkline_svg(values, rounds=SPARKLINE_ROUNDS, width=SPARKLINE_WIDTH, height=SPARKLINE_HEIGHT):
    """I-26: a tiny inline line chart of the last `rounds` values of a 0-100 score, on the fixed 0-100
    scale (so its shape reads the same round to round). Empty until two rounds exist."""
    recent = [float(v) for v in values[-rounds:]]
    if len(recent) < 2:
        return ""
    step = width / (len(recent) - 1)
    points = " ".join(
        f"{i * step:.1f},{height - max(0.0, min(100.0, v)) / 100.0 * (height - 2) - 1:.1f}"
        for i, v in enumerate(recent)
    )
    return (
        f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" class="sparkline-svg" focusable="false">'
        f'<polyline points="{points}" class="sparkline-line" /></svg>'
    )


def subscore_sparkline(subscore_log, key):
    return sparkline_svg([entry.get(key, 0.0) for entry in subscore_log if isinstance(entry, dict)])


def pending_age_bands(region_state):
    """I-23: how long the people still pending have waited, as if the longest-waiting are integrated
    first (integration here takes people from the backlog, never the newest). The arrivals log gives
    each round's batch: 'new' is the latest round's arrivals, 'recent' the two before it, 'old' the rest
    (including any backlog the region started with). The three always sum to the pending population."""
    pending = region_state.pending_population()
    log = list(region_state.arrivals_log)
    bands = {}
    for key, rounds_back in (("new", 1), ("recent", 2)):
        batch = sum(log[-rounds_back:]) if log else 0.0
        del log[-rounds_back:]
        bands[key] = min(pending, batch)
        pending -= bands[key]
    bands["old"] = max(0.0, pending)
    return bands


def pending_pipeline_text(bands):
    total = sum(bands.values())
    if total < 0.5:
        return "Nobody is waiting for integration."
    return (
        f"Waiting for integration: {bands['new']:.0f} from the latest round, {bands['recent']:.0f} who have waited "
        f"2 to 3 rounds, {bands['old']:.0f} who have waited 4 or more (as if the longest-waiting are integrated first)."
    )


# I-8: spend categories (the lifetime split feeds the region-personality
# titles) and the capped per-round ledger.
SPEND_KEYS = ["housing", "services", "infrastructure", "policy", "realloc", "community"]
LEDGER_MAX_ENTRIES = 120
LEDGER_FIELDS = [
    "round", "income", "spent", "housing", "services", "infrastructure", "policy", "realloc",
    "arrivals", "integrated_new", "integrated", "pending", "shortfall", "strain",
    "service", "economy", "cohesion", "wellbeing", "funds", "auto",
]

# ---------------------------------------------------------------------------
# Round-3 batch 2 (2026-10-08): Perfect Fit streak (GI-13), the Crisis Calendar
# with named Surge Tests (GI-2, GI-11) and the Mayor's Council upgrade tree
# (GI-1). Everything below is fixed and visible: no cards, no randomness.
# ---------------------------------------------------------------------------

# GI-13: capacity (plus sponsorship and council coverage) covers the people who
# have arrived, with at most this many units to spare. Each round in the streak
# adds PERFECT_FIT_FUNDS_PER_STREAK funds of income (streak counted up to
# PERFECT_FIT_STREAK_CAP), which lifts economic health, so precise building
# pays a little.
PERFECT_FIT_MARGIN = 12.0
PERFECT_FIT_FUNDS_PER_STREAK = 3.0
PERFECT_FIT_STREAK_CAP = 5

# GI-2 / GI-11: the Crisis Calendar. Opt-in (a toggle, off by default, like
# Accelerated Severity) so the baseline game and every record stay as they were.
# Events are on a fixed schedule: every CALENDAR_SPACING rounds from
# CALENDAR_FIRST_ROUND through round 100 the kind cycles through
# CALENDAR_CYCLE, and rounds 25, 50 and 75 are named Surge Tests. An event hits
# while the round of that number resolves; it is previewed from the round before.
# Paying the brace cost (in the preview round or the event round) softens it.
# Nothing here can end a run.
CALENDAR_FIRST_ROUND = 8
CALENDAR_SPACING = 4
CALENDAR_LAST_ROUND = 100
CALENDAR_CYCLE = ["bumper_harvest", "surge", "budget_cut", "flood"]
CALENDAR_LOG_MAX = 40
BOSS_ROUNDS = {25: "The Long Queue", 50: "The Winter Crossing", 75: "The Great Intake"}
CALENDAR_KINDS = {
    "bumper_harvest": {
        "label": "Bumper harvest", "icon": "🌾", "braceable": False, "brace_cost": 0.0,
        "income_bonus": 40.0,
        "text": "a bumper harvest adds 40 funds to the round's income",
    },
    "surge": {
        "label": "Arrivals surge", "icon": "🌊", "braceable": True, "brace_cost": 25.0,
        "arrivals_mult": 1.4, "braced_arrivals_mult": 1.2,
        "text": "40% more people arrive (20% more if you brace)",
    },
    "budget_cut": {
        "label": "Budget cut", "icon": "✂️", "braceable": True, "brace_cost": 20.0,
        "income_mult": 0.7, "braced_income_mult": 0.9,
        "text": "the round's income is cut by 30% (10% if you brace)",
    },
    "flood": {
        "label": "Flood damage", "icon": "🌧️", "braceable": True, "brace_cost": 25.0,
        "infrastructure_loss": 12.0, "braced_infrastructure_loss": 4.0,
        "text": "a flood damages 12 infrastructure capacity (4 if you brace)",
    },
    "boss": {
        "label": "Surge Test", "icon": "🏛️", "braceable": True, "brace_cost": 40.0,
        "arrivals_mult": 1.8, "braced_arrivals_mult": 1.5,
        "text": "80% more people arrive (50% more if you brace)",
    },
}


def calendar_event_for_round(round_number):
    """The fixed event for a round as a dict {round, kind, name}, or None."""
    if round_number in BOSS_ROUNDS:
        return {"round": round_number, "kind": "boss", "name": BOSS_ROUNDS[round_number]}
    if (
        CALENDAR_FIRST_ROUND <= round_number <= CALENDAR_LAST_ROUND
        and (round_number - CALENDAR_FIRST_ROUND) % CALENDAR_SPACING == 0
    ):
        index = ((round_number - CALENDAR_FIRST_ROUND) // CALENDAR_SPACING) % len(CALENDAR_CYCLE)
        kind = CALENDAR_CYCLE[index]
        return {"round": round_number, "kind": kind, "name": CALENDAR_KINDS[kind]["label"]}
    return None


# GI-1: the Mayor's Council. After every COUNCIL_INTERVAL completed rounds the
# council offers a pick; the player chooses which of three branches to deepen
# (the next tier of that branch). All nine programs are listed up front. Each is
# permanent for the run and has a trade-off. Effect keys: throughput (added to
# integration throughput), contribution (added to what integrated people pay
# back), coverage (flat units counted against arrivals, like sponsorship),
# income (flat funds per round).
COUNCIL_INTERVAL = 10
COUNCIL_BRANCHES = {
    "education": "Learning",
    "housing": "Housing",
    "transit": "Transit",
}
COUNCIL_PROGRAMS = [
    {"id": "night_school", "branch": "education", "tier": 1, "name": "Night-School Network",
     "effect": {"throughput": 0.15}, "tradeoff": {"income": -3.0},
     "text": "+15% integration throughput; -3 funds per round for teachers' wages"},
    {"id": "language_cafes", "branch": "education", "tier": 2, "name": "Language Cafes",
     "effect": {"throughput": 0.20}, "tradeoff": {"coverage": -8.0},
     "text": "+20% integration throughput; the cafes take over rooms, so -8 coverage"},
    {"id": "credential_bridge", "branch": "education", "tier": 3, "name": "Credential Bridge",
     "effect": {"contribution": 0.20}, "tradeoff": {"throughput": -0.05},
     "text": "integrated people pay back 20% more; -5% integration throughput"},
    {"id": "rapid_housing", "branch": "housing", "tier": 1, "name": "Rapid Housing Modules",
     "effect": {"coverage": 12.0}, "tradeoff": {"income": -3.0},
     "text": "+12 coverage; -3 funds per round maintenance"},
    {"id": "modular_retrofit", "branch": "housing", "tier": 2, "name": "Modular Retrofit",
     "effect": {"coverage": 18.0}, "tradeoff": {"contribution": -0.05},
     "text": "+18 coverage; integrated people pay back 5% less while neighbourhoods adjust"},
    {"id": "pattern_book", "branch": "housing", "tier": 3, "name": "Pattern Book Zoning",
     "effect": {"coverage": 25.0}, "tradeoff": {"income": -5.0},
     "text": "+25 coverage; -5 funds per round in permitting costs"},
    {"id": "transit_expansion", "branch": "transit", "tier": 1, "name": "Transit Expansion",
     "effect": {"contribution": 0.10}, "tradeoff": {"coverage": -5.0},
     "text": "integrated people pay back 10% more; -5 coverage for corridor land"},
    {"id": "commuter_corridors", "branch": "transit", "tier": 2, "name": "Commuter Corridors",
     "effect": {"contribution": 0.15}, "tradeoff": {"throughput": -0.05},
     "text": "integrated people pay back 15% more; -5% integration throughput"},
    {"id": "regional_hub", "branch": "transit", "tier": 3, "name": "Regional Hub",
     "effect": {"income": 8.0}, "tradeoff": {"coverage": -10.0},
     "text": "+8 funds per round; -10 coverage"},
]
COUNCIL_BY_ID = {p["id"]: p for p in COUNCIL_PROGRAMS}


def council_next_program(branch, picks):
    """The next unpicked tier of a branch, or None once it is complete."""
    taken = [COUNCIL_BY_ID[pid]["tier"] for pid in picks if COUNCIL_BY_ID[pid]["branch"] == branch]
    tier = (max(taken) if taken else 0) + 1
    for program in COUNCIL_PROGRAMS:
        if program["branch"] == branch and program["tier"] == tier:
            return program
    return None


# GI-5: the Budget Autopilot. Standing rules the player sets, then runs for a
# stretch of rounds. services_share: keep Integration Services at least this
# share of total capacity (None = off); surplus: where money above the reserve
# goes (None = hold it); reserve: funds always left unspent; rounds: how many
# rounds one run covers. A run stops early if strain rises a level or a
# braceable calendar event is due. Autopilot rounds are ordinary rounds (flagged
# auto in the ledger); the mode never gates an achievement.
AUTOPILOT_SERVICES_SHARES = [None, 0.4, 0.5, 0.6]
AUTOPILOT_SURPLUS_CHOICES = [None, "housing", "services", "infrastructure"]
AUTOPILOT_RESERVES = [0, 40, 100]
AUTOPILOT_ROUND_CHOICES = [5, 10, 25]
AUTOPILOT_DEFAULT_RULES = {"services_share": 0.5, "surplus": "housing", "reserve": 40, "rounds": 10}
AUTOPILOT_LOG_MAX = 40
AUTOPILOT_MAX_BUYS_PER_ROUND = 25

# GI-21: star ratings. Three independent goals, 0 to 3 stars each, judged on the
# live region; the run is banked into the run history when round
# RUN_STARS_ROUND finishes.
RUN_STARS_ROUND = 50
RUN_STARS_WELLBEING = [50.0, 70.0, 90.0]
RUN_STARS_NET_POSITIVE_ROUND = [16, 10, 7]  # first round at or under each bound
RUN_STARS_ROI = [2.0, 4.0, 8.0]  # integration paid back per fund invested
RUN_HISTORY_STORAGE_KEY = "drift_run_stars_v1"
RUN_HISTORY_MAX = 12


SERVICES_BACKBONE_TARGET = 5
BUILT_TO_SCALE_TARGET = 200.0
CENTURY_ARRIVALS_TARGET = 100.0
CRISIS_AVERTED_MIN_ROUND = 21
CENTURY_INTEGRATED_TARGET = 100.0
BACKLOG_CLEARED_MIN_ARRIVALS = 50.0
MODEL_REGION_WELLBEING_SCORE = 90.0
AHEAD_OF_SCHEDULE_MAX_ROUND = 15
STEADY_GROUND_STREAK_TARGET = 15
SUSTAINED_TRANSITION_MIN_ROUND = 40
SUSTAINED_TRANSITION_MIN_SCORE = 60.0
BALANCED_REGION_MIN_SCORE = 50.0


def _to_float(value, default):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _to_int(value, default):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


# Ceilings for numbers read from a save: far above anything play can reach, far below the point where sums overflow
# or a loop over rounds or decisions freezes the page.
MAX_SAVED_NUMBER = 1e15
MAX_SAVED_ROUND = 5_000


def _finite_number(value, default, low=0.0):
    """A finite non-bool number from low to MAX_SAVED_NUMBER (raised to low), else default."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    if value != value or not -MAX_SAVED_NUMBER <= value <= MAX_SAVED_NUMBER:
        return default
    return max(low, float(value))


def _small_int(value, low=0):
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= MAX_SAVED_NUMBER


def _is_number(value, low=0.0):
    return (
        isinstance(value, (int, float)) and not isinstance(value, bool)
        and value == value and low <= value <= MAX_SAVED_NUMBER
    )


def _number_list(value):
    """A list whose every entry is a finite number (no junk to silently drop)."""
    return isinstance(value, list) and all(
        isinstance(v, (int, float)) and not isinstance(v, bool) and -MAX_SAVED_NUMBER <= v <= MAX_SAVED_NUMBER
        for v in value
    )


# GI-24: Seasons (opt-in). The rounds cycle spring, summer, autumn, winter, SEASON_LENGTH rounds each, starting with
# spring in round 1. Each season nudges the round's income and arrivals a little; nothing is random and every season
# is shown ahead of time. Multipliers apply to the round being completed, like the Crisis Calendar's.
SEASON_LENGTH = 3
SEASONS = [
    {"id": "spring", "label": "Spring", "icon": "🌱", "income_mult": 1.0, "arrivals_mult": 1.05,
     "text": "roads reopen, so about 5% more people arrive"},
    {"id": "summer", "label": "Summer", "icon": "☀️", "income_mult": 1.05, "arrivals_mult": 1.0,
     "text": "busy markets add about 5% to income"},
    {"id": "autumn", "label": "Harvest", "icon": "🌾", "income_mult": 1.15, "arrivals_mult": 1.0,
     "text": "the harvest adds about 15% to income"},
    {"id": "winter", "label": "Winter", "icon": "❄️", "income_mult": 0.95, "arrivals_mult": 1.10,
     "text": "winter housing pressure: about 10% more people arrive and income is 5% lower"},
]


def season_for_round(round_number):
    """The season a round falls in (a dict from SEASONS)."""
    index = ((max(1, int(round_number)) - 1) // SEASON_LENGTH) % len(SEASONS)
    return SEASONS[index]


# GI-7: Grant Applications (opt-in). A grant asks for a capacity mix (so many units of capacity added since the offer)
# within GRANT_ROUNDS rounds and pays its reward the round the goal is met. A grant that is not met just lapses: no
# penalty, and the next offer comes GRANT_GAP rounds later. Offers follow GRANT_TEMPLATES in order, so the schedule is
# fixed and shown, never random. Nothing is checked until the end of a round.
GRANT_FIRST_ROUND = 4
GRANT_ROUNDS = 5
GRANT_GAP = 2
GRANT_TEMPLATES = [
    {"id": "language_hub", "name": "Language Hub Grant", "need": {"services": 16.0}, "reward": 70.0},
    {"id": "shelter_fund", "name": "Shelter Fund", "need": {"housing": 30.0}, "reward": 70.0},
    {"id": "lifelines", "name": "Lifelines Grant", "need": {"infrastructure": 12.0}, "reward": 60.0},
    {"id": "balanced_growth", "name": "Balanced Growth Grant", "need": {"housing": 20.0, "services": 16.0}, "reward": 110.0},
]
GRANT_BY_ID = {t["id"]: t for t in GRANT_TEMPLATES}


# GI-23: Council votes (opt-in). When funds can pay for a Housing or an Integration Services purchase but not both, the
# council offers a two-button vote for the round: the path it backs refunds VOTE_REBATE_FRACTION of the cost of the next
# purchase of that kind this round. One vote a round, nothing is random, and either path is fine (it is a small nudge,
# not a test). The flavour line depends only on the round number.
VOTE_REBATE_FRACTION = 0.15
VOTE_CHOICES = ("housing", "services")
VOTE_FLAVOUR = [
    ("A councillor points to the waiting list for places to live.", "A councillor points to the queue for language classes."),
    ("The housing office asks for the next block to be started now.", "The learning office asks for another classroom to be opened now."),
    ("Residents' groups ask that new homes come before new programs.", "Residents' groups ask that programs come before new homes."),
    ("The budget chair notes that homes can be started quickly.", "The budget chair notes that classes pay back soonest."),
]


# GI-26: Emergency Response (opt-in, needs the Crisis Calendar). In a round whose scheduled event is a surge (an Arrivals
# surge or a Surge Test) the player may pick ONE of three responses before advancing; each has a different price and
# effect and lasts this round and the next (when the surge shows up in the strain). Advancing without a response is always
# allowed. Nothing is random and nothing ends a run.
EMERGENCY_ROUNDS = 2
EMERGENCY_OPTIONS = {
    "shelter": {
        "label": "Open temporary shelter", "cost": 30.0, "coverage": 16.0, "throughput_mult": 1.0,
        "text": "30 funds: +16 coverage against strain for 2 rounds",
    },
    "mutual_aid": {
        "label": "Request mutual aid", "cost": 10.0, "coverage": 8.0, "throughput_mult": 1.0,
        "text": "10 funds: +8 coverage against strain for 2 rounds",
    },
    "ration": {
        "label": "Ration services", "cost": 0.0, "coverage": 10.0, "throughput_mult": 0.5,
        "text": "free: +10 coverage for 2 rounds, but integration runs at half speed meanwhile",
    },
}


# GI-3: Advisors. The player may hire up to ADVISOR_MAX specialists (all three exist, so nothing is drawn or random). Each
# has a one-off hire price, a small salary every round, a small passive bonus while hired and a special move on a
# cooldown counted in rounds. Firing refunds half the hire price and the cooldown stays put, so hiring and firing can
# never be used to dodge it. Nothing here is timed.
ADVISOR_MAX = 3
ADVISOR_SALARY = 2.0
ADVISORS = [
    {"id": "housing_planner", "name": "Housing Planner", "hire": 40.0, "refund": 20.0, "cooldown": 4,
     "passive": {"coverage": 3.0}, "passive_text": "+3 coverage against strain",
     "special": "Surge Build", "special_text": "every Housing purchase for the rest of this round costs half"},
    {"id": "language_teacher", "name": "Language Teacher", "hire": 40.0, "refund": 20.0, "cooldown": 5,
     "passive": {"throughput": 0.08}, "passive_text": "+8% integration throughput",
     "special": "Crash Course", "special_text": "up to 10 waiting people are integrated at once"},
    {"id": "logistics_chief", "name": "Logistics Chief", "hire": 40.0, "refund": 20.0, "cooldown": 6,
     "passive": {"income": 4.0}, "passive_text": "+4 funds of income a round",
     "special": "Supply Run", "special_text": "+25 funds right now"},
]
ADVISOR_BY_ID = {a["id"]: a for a in ADVISORS}
ADVISOR_SURGE_BUILD_REBATE = 0.5
ADVISOR_CRASH_COURSE_PEOPLE = 10.0
ADVISOR_SUPPLY_RUN_FUNDS = 25.0


# GI-9: Legacy Points and the permanent perk tree (rules mirrored by shared/skill_tree.py). A region that has finished
# round LEGACY_RUN_ROUND and stands at Model Region banks points once; perks apply only to a region that asks for them
# before round 1.
LEGACY_STORAGE_KEY = "drift-legacy-v1"
LEGACY_RUN_ROUND = 50
LEGACY_BASE_POINTS = 2
LEGACY_TIER_BONUS = {"standard": 1, "rigorous": 2, "demanding": 3}
LEGACY_MAX_RUNS = 100
LEGACY_FUNDS_BONUS = 20.0
LEGACY_HARD_ARRIVALS = {0: 1.0, 1: 1.2, 2: 1.4, 3: 1.6}
# Arrivals alone made Hard Mode no harder (more integrated people pay more back), so integration also slows: only this
# share of those who could integrate in a round do. A balanced plan still finishes a Model Region at every level; a slow
# one loses about 9, 16 and 22 wellbeing and cannot reach Thriving on III.
LEGACY_HARD_THROUGHPUT = {0: 1.0, 1: 0.8, 2: 0.65, 3: 0.5}
COMMUNITY_COST = 20.0
COMMUNITY_CAPACITY = 6.0
COMMUNITY_THROUGHPUT = 0.1  # people integrated a round per unit (Integration Services: 0.3)
COMMUNITY_THROUGHPUT_OPEN = 0.15
LEGACY_TREE = {
    "id": "drift_legacy", "title": "Legacy tree", "currency": "points",
    "branches": [
        {"id": "start", "title": "Head start"}, {"id": "commons", "title": "Community Spaces"},
        {"id": "hard", "title": "Hard Mode"},
    ],
    "nodes": [
        {"id": "seed_fund", "branch": "start", "cost": 2, "label": "Seed Fund",
         "description": "A new region starts with 20 extra funds."},
        {"id": "welcome_reserve", "branch": "start", "cost": 3, "label": "Welcome Reserve", "requires": ["seed_fund"],
         "description": "Another 20 extra funds at the start (40 in all)."},
        {"id": "community_spaces", "branch": "commons", "cost": 3, "label": "Community Spaces",
         "description": "A fourth capacity type: 6 capacity for 20 funds, and a little integration speed."},
        {"id": "open_commons", "branch": "commons", "cost": 3, "label": "Open Commons", "requires": ["community_spaces"],
         "description": "Community Spaces integrate people half again as fast."},
        {"id": "hard_1", "branch": "hard", "cost": 2, "label": "Hard Mode I",
         "description": "Unlocks: 20% more arrivals and 20% slower integration. A finished run banks 1 extra point."},
        {"id": "hard_2", "branch": "hard", "cost": 3, "label": "Hard Mode II", "requires": ["hard_1"],
         "description": "Unlocks: 40% more arrivals and 35% slower integration. A finished run banks 2 extra points."},
        {"id": "hard_3", "branch": "hard", "cost": 4, "label": "Hard Mode III", "requires": ["hard_2"],
         "description": "Unlocks: 60% more arrivals and integration at half speed. A finished run banks 3 extra points."},
    ],
}
LEGACY_PERK_IDS = ("seed_fund", "welcome_reserve", "community_spaces", "open_commons")
LEGACY_FUND_PERKS = ("seed_fund", "welcome_reserve")
HARD_NODES = ("hard_1", "hard_2", "hard_3")
HARD_NAMES = {0: "off", 1: "I", 2: "II", 3: "III"}


# GI-4: the Region Atlas. Four starting regions; each opens when the one before it is cleared (the ordinary home
# region opens the first). Cleared = the region reached Thriving by ATLAS_CLEAR_ROUND. Checked against the real
# engine: the default Budget Autopilot clears every region (rounds 7 to 13), a region without integration services
# never does, and hoarding funds clears the calm regions fast but not the pressured ones.
ATLAS_CLEAR_ROUND = 15
ATLAS_REGIONS = [
    {"id": "coastal_port", "name": "Coastal Port", "funds": 300.0, "income": 65.0,
     "capacity": {"infrastructure": 12.0}, "arrivals": 0.0, "severity": 2.0,
     "blurb": "A busy harbour: more trade income and docks already built, but more people arrive from the start."},
    {"id": "mountain_valley", "name": "Mountain Valley", "funds": 360.0, "income": 40.0,
     "capacity": {"housing": 20.0}, "arrivals": 0.0, "severity": 0.0,
     "blurb": "A small, steady economy with savings and spare housing, but less income each round."},
    {"id": "border_junction", "name": "Border Junction", "funds": 250.0, "income": 50.0,
     "capacity": {}, "arrivals": 30.0, "severity": 3.0,
     "blurb": "A crossing point: people are already arriving and pressure is high from round 1."},
    {"id": "post_industrial", "name": "Post-Industrial Town", "funds": CRISIS_START_FUNDS, "income": 45.0,
     "capacity": {"infrastructure": 18.0}, "arrivals": CRISIS_START_ARRIVALS, "severity": CRISIS_START_SEVERITY,
     "blurb": "The Crisis Start numbers in an old mill town: little money and a backlog, but sturdy old infrastructure."},
]
ATLAS_BY_ID = {a["id"]: a for a in ATLAS_REGIONS}


# GI-10: the decision log behind the What-if replay.
DECISION_VERBS = ("invest", "policy", "realloc", "brace", "council", "community", "partner", "festival", "volunteer",
                  "modular", "permanent")
DECISION_LOG_MAX = 2000
SCRUBBER_MIN_ROUND = 3

MENTOR_BONUS_POINTS = 1  # GI-28: for reaching Thriving no later than the mentor run did

# GI-12: Region of the Week. Everything below comes from the ISO week's number through shared/seed.py, so it is the
# same for everyone and needs no server. Tested over two years of weeks: a simple balanced plan is Thriving in every one.
WEEK_PREFIX = "week:"
WEEK_ROUNDS = 30
WEEK_FUNDS = (260.0, 300.0, 340.0, 380.0)
WEEK_INCOME = (45.0, 50.0, 55.0, 60.0)
WEEK_CAPACITY = (0.0, 10.0, 20.0)
WEEK_SEVERITY = (0.0, 1.0, 2.0, 3.0)
WEEK_ARRIVALS = (0.0, 10.0, 20.0, 30.0)
WEEK_EVENT_ROUNDS = (4, 8, 12, 16, 20, 24)
WEEK_EVENT_POOL = ("bumper_harvest", "bumper_harvest", "surge", "surge", "budget_cut", "flood")
WEEK_BOSS_ROUND = 28
WEEK_BOSS_NAME = "The Week's Test"
WEEK_BESTS_MAX = 60
_WEEK_ID = re.compile(r"^week:(\d{4})-W(\d{2})$")
_week_profiles = {}


def week_key(day):
    year, week, _weekday = day.isocalendar()
    return f"{year}-W{week:02d}"


def is_week_id(value):
    match = _WEEK_ID.match(value) if isinstance(value, str) else None
    return bool(match) and 1 <= int(match.group(2)) <= 53


def week_profile(start_id):
    if start_id not in _week_profiles:
        key = start_id[len(WEEK_PREFIX):]
        rng = seed_lib.Rng(f"noyvj-drift-region-week|{key}")
        kinds = rng.shuffled(WEEK_EVENT_POOL)
        _week_profiles[start_id] = {
            "id": start_id, "name": f"Region of the Week {key}",
            "funds": rng.choice(WEEK_FUNDS), "income": rng.choice(WEEK_INCOME),
            "capacity": {t: rng.choice(WEEK_CAPACITY) for t in CAPACITY_TYPES},
            "arrivals": rng.choice(WEEK_ARRIVALS), "severity": rng.choice(WEEK_SEVERITY),
            "events": dict(zip(WEEK_EVENT_ROUNDS, kinds)),
        }
    return _week_profiles[start_id]


def start_profile(start_id):
    """The starting numbers of an Atlas or Region-of-the-Week start, or None for the home region."""
    if is_custom_id(start_id):  # I-2
        return _scenario_profile(start_id)
    return week_profile(start_id) if is_week_id(start_id) else ATLAS_BY_ID.get(start_id)


def scheduled_event(start_id, round_number):
    """calendar_event_for_round, except that a week region has its own fixed schedule."""
    if not is_week_id(start_id):
        return calendar_event_for_round(round_number)
    if round_number == WEEK_BOSS_ROUND:
        return {"round": round_number, "kind": "boss", "name": WEEK_BOSS_NAME}
    kind = week_profile(start_id)["events"].get(round_number)
    return {"round": round_number, "kind": kind, "name": CALENDAR_KINDS[kind]["label"]} if kind else None


# GI-16: Lucky Break (opt-in). One windfall in each block of LUCKY_SPACING rounds, on a round and of a kind taken from
# a seeded schedule (the same for every region with the same start), so nothing is random while you play.
LUCKY_SPACING = 10
LUCKY_FUNDS = 15.0
LUCKY_KINDS = ("donation", "volunteers")
LUCKY_TEXT = {
    "donation": f"a community donation added {LUCKY_FUNDS:.0f} funds",
    "volunteers": "a volunteer wave built one Housing for free",
}


def lucky_break_for(start_id, round_number):
    """"donation", "volunteers" or None for the round about to be played (never round 1)."""
    if round_number < 2:
        return None
    block = (round_number - 1) // LUCKY_SPACING
    rng = seed_lib.Rng(f"noyvj-drift-lucky|{start_id or 'home'}|{block}")
    if round_number != block * LUCKY_SPACING + 2 + rng.below(LUCKY_SPACING - 1):
        return None
    return rng.choice(LUCKY_KINDS)


# I-2: Scenario Builder. A code is "SC-" plus one seed-alphabet character per field (its choice number) and a check
# character. Fields: key, label, values, label format, starting choice.
CUSTOM_PREFIX = "custom:"
SCENARIO_FIELDS = (
    ("housing", "Starting Housing", (0.0, 10.0, 20.0, 30.0, 40.0), "{:.0f}", 0),
    ("services", "Starting Integration Services", (0.0, 10.0, 20.0, 30.0, 40.0), "{:.0f}", 0),
    ("infrastructure", "Starting Infrastructure", (0.0, 10.0, 20.0, 30.0, 40.0), "{:.0f}", 0),
    ("income", "Income a round", (30.0, 40.0, 50.0, 60.0, 70.0, 80.0), "{:.0f}", 2),
    ("severity_rate", "Pressure growth", (0.5, 1.0, 1.5, 2.0, 3.0), "{:g}x", 1),
    ("horizon", "Horizon (rounds)", (50, 100, 150), "{}", 0),
)
_SCENARIO_CODE = re.compile(r"^SC-([2-9A-HJKMNP-Z]{6})-([2-9A-HJKMNP-Z])$")


def _scenario_check(body):
    return seed_lib.ALPHABET[seed_lib.fnv1a64(f"drift-scenario|{body}") % len(seed_lib.ALPHABET)]


def encode_scenario(indexes):
    """The code for a list of choice numbers, or None when one is out of range."""
    if not isinstance(indexes, list) or len(indexes) != len(SCENARIO_FIELDS):
        return None
    if not all(_small_int(i, 0) and i < len(field[2]) for i, field in zip(indexes, SCENARIO_FIELDS)):
        return None
    body = "".join(seed_lib.ALPHABET[i] for i in indexes)
    return f"SC-{body}-{_scenario_check(body)}"


def decode_scenario(code):
    """{field key: value} for a good code, else None."""
    match = _SCENARIO_CODE.match(code) if isinstance(code, str) else None
    if not match or _scenario_check(match.group(1)) != match.group(2):
        return None
    indexes = [seed_lib.ALPHABET.index(c) for c in match.group(1)]
    if any(i >= len(field[2]) for i, field in zip(indexes, SCENARIO_FIELDS)):
        return None
    return {field[0]: field[2][i] for i, field in zip(indexes, SCENARIO_FIELDS)}


def scenario_code(text):
    """A typed code in its standard form, or None."""
    code = "".join(text.split()).upper() if isinstance(text, str) else ""
    return code if decode_scenario(code) else None


def is_custom_id(value):
    return isinstance(value, str) and value.startswith(CUSTOM_PREFIX) and decode_scenario(value[len(CUSTOM_PREFIX):]) is not None


def _scenario_profile(start_id):
    fields = decode_scenario(start_id[len(CUSTOM_PREFIX):])
    return {
        "id": start_id, "name": f"Custom scenario {start_id[len(CUSTOM_PREFIX):]}", "funds": STARTING_FUNDS,
        "income": fields["income"], "capacity": {t: fields[t] for t in CAPACITY_TYPES}, "arrivals": 0.0, "severity": 0.0,
        "severity_rate": fields["severity_rate"], "horizon": fields["horizon"],
    }

# R4-PD-1: the service book's page ids, in order (drift_servicebook.py holds the pages).
SERVICE_PAGE_IDS = ("homes", "language_class", "school", "clinic", "bus_line", "interpreters", "credentials", "sponsors")
