"""The collector's pages, all worked out from a ledger of finished puzzles: the pattern album (R4-PU-1).

The ledger is one small entry per finished puzzle ("L:<code>:<seat>" for a two-listener run), `{board id: {"p": [pattern ids], "won": bool, "par": bool,
"mode": preset}}`, saved under "ledger" only when something is in it. Board ids are "D:<date>:<mode>" for a daily
or archive puzzle and "P:<code>" for practice. An older save has no ledger: won days (whose guess IS the answer)
and a won practice puzzle are filed again from what it does hold.
"""

import re

import signal_runstate as runstate
from signal_puzzle import board_for
from signal_records import _parse_day_key
from signal_rules import PRESETS, PRESET_ORDER, fnv1a32, parse_date

MAX_LEDGER = 1500

# The album's pages, in order: (id, name, what the page holds).
PATTERNS = (
    ("row_pair", "Side by side", "Two transmitters in the same row."),
    ("column_pair", "Stacked", "Two transmitters in the same column."),
    ("diagonal_pair", "Diagonal", "Two transmitters on one diagonal."),
    ("knight_pair", "Knight's step", "Two transmitters one step one way and two the other."),
    ("far_pair", "Far apart", "Two transmitters nine or more steps apart (rows plus columns)."),
    ("line", "Straight line", "Three transmitters in one straight line."),
    ("right_triangle", "Square corner", "Three transmitters that make a right angle."),
    ("isosceles", "Matching sides", "A triangle with two sides the same length."),
    ("wide_triangle", "Wide corner", "A triangle with one corner wider than a right angle."),
    ("rectangle", "Four corners", "Four transmitters at the corners of a rectangle."),
    ("slanted_box", "Slanted box", "Four transmitters at the corners of a leaning box."),
    ("line_plus_one", "Line and a stray", "Three in a straight line with a fourth off it."),
)
PATTERN_IDS = tuple(p[0] for p in PATTERNS)

_KEY = re.compile(r"^(D:\d{4}-\d{2}-\d{2}:(easy|hard)|P:P-[EHWB][0-9A-Z]{5}|L:P-[EHWB][0-9A-Z]{5}:[ab])$")


def _sq(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def _collinear(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) == (b[1] - a[1]) * (c[0] - a[0])


def _pair_patterns(a, b):
    dr, dc = abs(a[0] - b[0]), abs(a[1] - b[1])
    found = set()
    if dr == 0:
        found.add("row_pair")
    if dc == 0:
        found.add("column_pair")
    if dr == dc:
        found.add("diagonal_pair")
    if {dr, dc} == {1, 2}:
        found.add("knight_pair")
    if dr + dc >= 9:
        found.add("far_pair")
    return found


def _triple_patterns(a, b, c):
    if _collinear(a, b, c):
        return {"line"}
    found = set()
    sides = sorted((_sq(a, b), _sq(b, c), _sq(a, c)))
    if sides[0] + sides[1] == sides[2]:
        found.add("right_triangle")
    if sides[0] + sides[1] < sides[2]:
        found.add("wide_triangle")
    if len(set(sides)) < 3:
        found.add("isosceles")
    return found


def _quad_patterns(points):
    found = set()
    lines = [t for t in _choose(points, 3) if _collinear(*t)]
    if len(lines) == 1:
        found.add("line_plus_one")
    a, b, c, d = points
    for (p, q), (r, s) in (((a, b), (c, d)), ((a, c), (b, d)), ((a, d), (b, c))):
        # Diagonals that cross at their shared middle make a parallelogram; equal ones make a rectangle.
        if p[0] + q[0] == r[0] + s[0] and p[1] + q[1] == r[1] + s[1] and not _collinear(p, q, r):
            found.add("rectangle" if _sq(p, q) == _sq(r, s) else "slanted_box")
    return found


def _choose(items, size, start=0):
    if size == 0:
        yield ()
        return
    for i in range(start, len(items) - size + 1):
        for rest in _choose(items, size - 1, i + 1):
            yield (items[i],) + rest


def patterns_of(points):
    """The album pages a set of transmitters (row, column) belongs on, in album order."""
    pts = [tuple(p) for p in points]
    found = set()
    for a, b in _choose(pts, 2):
        found |= _pair_patterns(a, b)
    for triple in _choose(pts, 3):
        found |= _triple_patterns(*triple)
    for quad in _choose(pts, 4):
        found |= _quad_patterns(quad)
    return [p for p in PATTERN_IDS if p in found]


# ---- the ledger ----------------------------------------------------------


def ledger():
    return runstate.S.setdefault("ledger", {})


def _merge_entry(old, new):
    if old is None:
        return dict(new, p=[p for p in PATTERN_IDS if p in new["p"]])
    return {
        "p": [p for p in PATTERN_IDS if p in old["p"] or p in new["p"]],
        "won": old["won"] or new["won"], "par": old["par"] or new["par"], "mode": old["mode"],
    }


def file_entry(key, entry):
    book = ledger()
    book[key] = _merge_entry(book.get(key), entry)
    while len(book) > MAX_LEDGER:
        del book[next(iter(book))]


def key_for(rec, date_text=None):
    if rec.get("seat"):
        return "L:%s:%s" % (rec["code"], rec["seat"])
    if rec["kind"] == "practice":
        return "P:" + rec["code"]
    return "D:%s:%s" % (date_text, rec["mode"])


def _entry_for(rec, points):
    won = rec["result"] == "won"
    par = rec.get("par")
    return {
        "p": patterns_of(points), "won": won, "mode": rec["mode"],
        "par": bool(won and par is not None and rec["pings_used"] <= par and not rec.get("seat")),
    }


def file_finished(rec, date_text, transmitters):
    """File a puzzle that just ended. `transmitters` are board cells (the truth, known once it is over)."""
    n = board_for(rec["mode"]).n
    file_entry(key_for(rec, date_text), _entry_for(rec, [(t // n, t % n) for t in transmitters]))


def backfill():
    """Older saves: a won record's guess is exactly where the transmitters were, so it can be filed again."""
    records = []
    for key, rec in runstate.S["days"].items():
        parsed = _parse_day_key(key)
        if parsed:
            records.append((parsed[0], rec))
    if runstate.S["practice"] is not None:
        records.append((None, runstate.S["practice"]))
    for date_text, rec in records:
        if rec["result"] == "won" and rec["guess"]:
            file_entry(key_for(rec, date_text), _entry_for(rec, rec["guess"]))


def clean_ledger(raw):
    out = {}
    if not isinstance(raw, dict):
        return out
    for key, entry in list(raw.items())[-MAX_LEDGER:]:
        if not isinstance(key, str) or not _KEY.match(key) or not isinstance(entry, dict):
            continue
        if key.startswith("D:") and parse_date(key.split(":")[1]) is None:
            continue
        mode, found = entry.get("mode"), entry.get("p")
        if not isinstance(mode, str) or mode not in PRESETS or not isinstance(found, list):
            continue
        out[key] = {
            "p": [p for p in PATTERN_IDS if p in found], "won": entry.get("won") is True,
            "par": entry.get("par") is True, "mode": mode,
        }
    return out


# ---- the three standing goals (R4-PU-3) ------------------------------------

HARD_PAR_GOAL = 10
PAGES_GOAL = 6
WEEKS_GOAL = 3
WEEK_WINS = 3          # archive wins in one calendar week (Monday to Sunday) make that week count


def _archive_weeks():
    """{(year, week): archive wins} for the broadcast days won from the archive."""
    weeks = {}
    for key, rec in runstate.S["days"].items():
        parsed = _parse_day_key(key)
        if parsed and rec["kind"] == "archive" and rec["result"] == "won":
            week = tuple(parse_date(parsed[0]).isocalendar()[:2])
            weeks[week] = weeks.get(week, 0) + 1
    return weeks


def goals():
    """Three goals, in any order: {id, name, how, have, need, done}."""
    hard = sum(1 for e in ledger().values() if e["mode"] == "hard" and e["par"])
    pages = album()["found"]
    weeks = _archive_weeks()
    full = sum(1 for wins in weeks.values() if wins >= WEEK_WINS)
    best_open = max([w for w in weeks.values() if w < WEEK_WINS], default=0)
    rows = [
        ("hard_par", "Ten Hard solves at par", "Solve Hard using no more pings than par. Daily, archive and practice all count.",
         hard, HARD_PAR_GOAL, ""),
        ("album_pages", "Fill six album pages", "Finish puzzles to meet new shapes in the pattern album.", pages, PAGES_GOAL, ""),
        ("archive_weeks", "Three archive weeks",
         "A week counts once you win three of its puzzles from the archive (any mix of days and modes).",
         full, WEEKS_GOAL, "Closest unfinished week: %d of %d wins." % (best_open, WEEK_WINS) if best_open else ""),
    ]
    return [{"id": i, "name": name, "how": how, "have": min(have, need), "need": need, "done": have >= need, "note": note}
            for i, name, how, have, need, note in rows]


# ---- distress calls (R4-PU-4) ----------------------------------------------
# Every solve finds the next lost probe. Five probes clear a sector and open the next one.

SECTOR_SIZE = 5
SECTORS = (
    ("Harbour Shallows", ("Wren", "Sorrel", "Pipit", "Tansy", "Bramble")),
    ("The Long Sands", ("Curlew", "Marram", "Dunlin", "Samphire", "Plover")),
    ("Cold Shelf", ("Petrel", "Lichen", "Skua", "Campion", "Fulmar")),
    ("Iron Drift", ("Magpie", "Yarrow", "Jackdaw", "Teasel", "Rook")),
    ("The Quiet Belt", ("Nightjar", "Heather", "Dormouse", "Vetch", "Shrew")),
    ("Glass Reef", ("Tern", "Thrift", "Gannet", "Kelpie", "Shearwater")),
    ("Far Ridge", ("Merlin", "Juniper", "Raven", "Gorse", "Ousel")),
    ("Last Light", ("Lantern", "Ember", "Compass", "Anchor", "Homecoming")),
)
PROBE_LINES = (
    "Still here. Battery low, spirits fair.", "I counted the stars while I waited.", "My aerial is bent. My mood is not.",
    "Thank you. I had started talking to a rock.", "Logs intact. Snacks were never on board.",
    "I kept your frequency open the whole time.", "Drifted a little. Nothing broken that matters.",
    "Heard three echoes before yours. Glad yours was real.", "Send my regards to the radio room.",
    "I saved the last reading for whoever came.",
)


def solves():
    """Wins of every kind. It never goes down."""
    won = sum(1 for rec in runstate.S["days"].values() if rec["result"] == "won")
    together = sum(1 for key, entry in ledger().items() if key.startswith("L:") and entry["won"])
    return won + sum(runstate.S["practice_stats"][m]["won"] for m in PRESET_ORDER) + together


def _probe(sector, index, found):
    name = SECTORS[sector][1][index]
    seed = fnv1a32("probe:%d:%d" % (sector, index))
    # One column of the map each, so no two marks sit on top of each other.
    probe = {"x": 10 + index * 20 + seed % 7 - 3, "y": 12 + (seed >> 8) % 70, "found": found}
    if found:
        probe["name"] = name
        probe["line"] = PROBE_LINES[seed % len(PROBE_LINES)]
    return probe


def distress():
    """The sector map. A probe's name and message are only sent once it is found; a shut sector sends neither."""
    total = SECTOR_SIZE * len(SECTORS)
    found = min(solves(), total)
    sectors = []
    for s, (name, _probes) in enumerate(SECTORS):
        here = max(0, min(SECTOR_SIZE, found - s * SECTOR_SIZE))
        opened = found >= s * SECTOR_SIZE
        sectors.append({
            "name": name, "open": opened, "found": here, "size": SECTOR_SIZE,
            "probes": [_probe(s, i, i < here) for i in range(SECTOR_SIZE)] if opened else [],
        })
    latest = None
    if found:
        s, i = divmod(found - 1, SECTOR_SIZE)
        latest = {"name": SECTORS[s][1][i], "sector": SECTORS[s][0]}
    return {"found": found, "total": total, "sectors": sectors, "latest": latest}


# ---- the album -----------------------------------------------------------


def album():
    counts = {p: 0 for p in PATTERN_IDS}
    for entry in ledger().values():
        for p in entry["p"]:
            counts[p] += 1
    return {
        "pages": [{"id": p, "name": name, "about": about, "count": counts[p]} for p, name, about in PATTERNS],
        "found": sum(1 for p in PATTERN_IDS if counts[p]),
        "total": len(PATTERN_IDS),
    }
