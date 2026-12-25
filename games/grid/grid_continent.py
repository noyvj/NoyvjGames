"""R4-PG-22 the Continental Grid (engine, no page code): an endgame where five regions run together and the energy
delivered climbs into billions. A season runs when you press the button - nothing is timed, nothing is lost. Progress
lives in the record book, so it lasts across runs. All numbers are this game's own.

The book keeps amounts in thousands of kWh (its values stop at 1e12) and only ever-rising totals: what was delivered and
what was spent. What you can spend is the difference."""

from grid_book import book_get, book_set

OPEN_ROUND = 20
MAX_LEVEL = 25
# (id, name, output of level 1 in kWh a season, price of the first level)
REGIONS = (
    ("coast", "Tidewater Coast", 5.0e4, 6.0e4),
    ("plains", "Wide Plains", 1.5e5, 3.0e5),
    ("mountains", "High Ranges", 5.0e5, 1.5e6),
    ("desert", "Sun Basin", 1.5e6, 8.0e6),
    ("north", "Northern Lakes", 5.0e6, 4.0e7),
)
REGION = {row[0]: row for row in REGIONS}
OUTPUT_GROWTH, PRICE_GROWTH = 1.6, 1.7
LINK_BONUS = 0.25  # each further connected region lifts them all
LIT_LEVEL, LIT_MULTIPLIER = 10, 2.0
UNIT = 1000.0
# (id, text, test on (levels, total delivered in kWh))
BADGES = (
    ("billion", "Deliver a billion kWh", lambda levels, total: total >= 1e9),
    ("connected", "Connect all five regions", lambda levels, total: all(levels.values())),
    ("lit", f"Every region at level {LIT_LEVEL}", lambda levels, total: min(levels.values()) >= LIT_LEVEL),
    ("trillion", "Deliver a trillion kWh", lambda levels, total: total >= 1e12),
    ("summit", f"Every region at level {MAX_LEVEL}", lambda levels, total: min(levels.values()) >= MAX_LEVEL),
)


def levels():
    out = {region: min(MAX_LEVEL, int(book_get(f"cont:lv:{region}"))) for region, *_rest in REGIONS}
    out["coast"] = max(1, out["coast"])  # the first region is already on your grid
    return out


def delivered():
    return book_get("cont:out") * UNIT


def bank():
    return max(0.0, (book_get("cont:out") - book_get("cont:spent")) * UNIT)


def seasons_run():
    return int(book_get("cont:seasons"))


def season_output(current=None):
    """kWh the connected regions deliver in one season."""
    current = current or levels()
    base = sum(REGION[r][2] * OUTPUT_GROWTH ** (lv - 1) for r, lv in current.items() if lv)
    linked = 1 + LINK_BONUS * (sum(1 for lv in current.values() if lv) - 1)
    return base * linked * (LIT_MULTIPLIER if min(current.values()) >= LIT_LEVEL else 1.0)


def price(region, level):
    """What going from this level to the next one costs."""
    return REGION[region][3] * PRICE_GROWTH ** level


def run_seasons(count):
    """Run some seasons. Returns the kWh delivered (0 when nothing can be recorded, as in the sandbox)."""
    made = season_output() * count
    if not book_set("cont:out", book_get("cont:out") + made / UNIT):
        return 0.0
    book_set("cont:seasons", seasons_run() + count)
    return made


def upgrade(region):
    """Connect a region or raise it one level."""
    if region not in REGION:
        return False
    level = levels()[region]
    cost = price(region, level)
    if level >= MAX_LEVEL or bank() < cost:
        return False
    if not book_set(f"cont:lv:{region}", level + 1):
        return False
    book_set("cont:spent", book_get("cont:spent") + cost / UNIT)
    return True


def best_upgrade():
    """The affordable step that adds the most output for its price, or None."""
    current, money = levels(), bank()
    now = season_output(current)
    choices = []
    for region, level in current.items():
        if level < MAX_LEVEL and price(region, level) <= money:
            after = dict(current, **{region: level + 1})
            choices.append(((season_output(after) - now) / price(region, level), region))
    return max(choices)[1] if choices else None


def badges_earned():
    current, total = levels(), delivered()
    return [badge_id for badge_id, _text, test in BADGES if book_get(f"cont:badge:{badge_id}") or test(current, total)]


def keep_badges():
    for badge_id in badges_earned():
        book_set(f"cont:badge:{badge_id}", 1)
