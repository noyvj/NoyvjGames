"""Query the Archive -- the Archive itself: seven tables of an invented station, built from fixed data every load.

`build(REAL)` makes the archive the player reads; `build(TWIN)` makes the hidden backup copy with the same tables and different rows, which every
answer is also checked against, so a typed-in answer cannot pass for a real question. Nothing here reads a clock or a random source: the rows are a
pure function of the seed constants, through the small generator below. Every name, ship and event is invented.
"""

import hashlib
import sqlite3

REAL = "real"
TWIN = "twin"
SEEDS = {REAL: 0x51AB1E5EED, TWIN: 0x0DDBA11AD5}

# (table, one plain line, ((column, sql type, meaning), ...))
SCHEMA = (
    ("crew", "Everyone who works on the station.",
     (("id", "INTEGER", "crew number"), ("name", "TEXT", "full name"), ("role", "TEXT", "job, in small letters"),
      ("deck", "INTEGER", "deck they live on"), ("shift", "TEXT", "day, night or swing"), ("joined", "INTEGER", "station day they arrived"))),
    ("logs", "Short entries the crew have written.",
     (("id", "INTEGER", "entry number"), ("crew_id", "INTEGER", "who wrote it (crew.id)"), ("day", "INTEGER", "station day"),
      ("kind", "TEXT", "routine, repair, medical, sighting or note"), ("text", "TEXT", "what was written"))),
    ("parts", "Spare parts on the shelves.",
     (("id", "INTEGER", "part number"), ("name", "TEXT", "part name"), ("kind", "TEXT", "valve, seal, cable and so on"),
      ("bay", "INTEGER", "bay it is kept in (bays.bay)"), ("quantity", "INTEGER", "how many are on the shelf"), ("mass_kg", "REAL", "weight of one"))),
    ("bays", "The storage bays.",
     (("bay", "INTEGER", "bay number"), ("deck", "INTEGER", "deck it is on"), ("purpose", "TEXT", "what it holds"),
      ("keeper_id", "INTEGER", "who looks after it (crew.id), or empty"))),
    ("shipments", "Freight that has come or is coming.",
     (("id", "INTEGER", "shipment number"), ("part_id", "INTEGER", "what is in it (parts.id)"), ("ship", "TEXT", "freight ship"),
      ("day", "INTEGER", "station day"), ("quantity", "INTEGER", "how many parts"), ("status", "TEXT", "arrived, delayed or expected"))),
    ("repairs", "Repair jobs and how long they took.",
     (("id", "INTEGER", "job number"), ("system", "TEXT", "air, water, power, heat, hull or comms"),
      ("crew_id", "INTEGER", "who did it (crew.id), or empty"), ("day", "INTEGER", "station day"), ("hours", "INTEGER", "hours it took"),
      ("part_id", "INTEGER", "part used (parts.id), or empty"))),
    ("visitors", "People passing through.",
     (("id", "INTEGER", "visit number"), ("name", "TEXT", "visitor's name"), ("ship", "TEXT", "ship they came on"),
      ("host_id", "INTEGER", "who looked after them (crew.id)"), ("arrived", "INTEGER", "station day they arrived"),
      ("departed", "INTEGER", "station day they left, or empty if still aboard"))),
)
TABLES = tuple(row[0] for row in SCHEMA)
COLUMNS = {row[0]: tuple(c[0] for c in row[2]) for row in SCHEMA}
_MASK = (1 << 64) - 1


class Rng:
    """A tiny fixed generator (splitmix64), so the rows are the same on every machine and every Python version."""

    def __init__(self, seed):
        self.state = seed & _MASK

    def next(self):
        self.state = (self.state + 0x9E3779B97F4A7C15) & _MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK
        return z ^ (z >> 31)

    def below(self, n):
        return self.next() % n

    def between(self, low, high):
        return low + self.below(high - low + 1)

    def choice(self, items):
        return items[self.below(len(items))]

    def shuffled(self, items):
        out = list(items)
        for i in range(len(out) - 1, 0, -1):
            j = self.below(i + 1)
            out[i], out[j] = out[j], out[i]
        return out

    def sample(self, items, count):
        return self.shuffled(items)[:count]


def _spread(counts):
    return [value for value, n in counts for _ in range(n)]


def build_rows(which):
    """Every table's rows as lists of tuples, in column order."""
    from vocab import VOCAB
    v = VOCAB[which]
    rng = Rng(SEEDS[which])
    rows = {}

    firsts = rng.shuffled(v["first"])
    lasts = rng.shuffled(v["last"])
    roles = rng.shuffled(_spread(v["roles"]))
    total = len(roles)
    names = ["%s %s" % (firsts[i], lasts[i % len(lasts)]) for i in range(total)]
    engineers = [i for i, r in enumerate(roles) if r == "engineer"]
    fixed = dict(zip(engineers, rng.shuffled(_spread((("night", v["night_engineers"]), ("day", 3), ("swing", len(engineers) - v["night_engineers"] - 3))))))
    joined = rng.sample(range(40, 1900), total)
    rows["crew"] = [(i + 1, names[i], roles[i], rng.between(1, 5), fixed.get(i) or rng.choice(("day", "day", "night", "swing")), joined[i])
                    for i in range(total)]
    crew_ids = list(range(1, total + 1))

    kinds = rng.shuffled(_spread(v["kinds"]))
    materials = {}
    masses = rng.sample(range(2, 260), len(kinds))
    parts = []
    for i, kind in enumerate(kinds):
        if kind not in materials:
            materials[kind] = rng.shuffled(v["materials"])
        name = "%s %s" % (materials[kind].pop(), kind)
        parts.append([i + 1, name, kind, rng.between(1, 8), rng.between(7, 40), masses[i] / 10.0])
    valves = [p for p in parts if p[2] == "valve"]
    for n, part in enumerate(valves):
        part[3] = 3 if n < v["bay3_valves"] else rng.choice((1, 2, 4, 5, 6))
    others = [p for p in parts if p[2] != "valve"]
    for part, quantity in zip(rng.sample(others, len(v["low"])), v["low"]):
        part[4] = quantity
    others[0][3] = 3
    rows["parts"] = [tuple(p) for p in parts]
    part_ids = [p[0] for p in parts]

    keepers = rng.sample(crew_ids, 8)
    unkept = set(rng.sample(range(1, 9), v["unkept"]))
    purposes = rng.shuffled(v["purposes"])
    rows["bays"] = [(bay, rng.between(1, 5), purposes[bay - 1], None if bay in unkept else keepers[bay - 1]) for bay in range(1, 9)]

    statuses = rng.shuffled(_spread(v["statuses"]))
    rows["shipments"] = [(i + 1, rng.choice(part_ids), rng.choice(v["freighters"]), rng.between(1, 200), rng.between(1, 30), status)
                         for i, status in enumerate(statuses)]

    systems = rng.shuffled(_spread(v["systems"]))
    low, high = v["hour_ends"]
    hours = rng.shuffled([low, high] + rng.sample(range(low + 2, high - 4), len(systems) - 2))
    unassigned = set(rng.sample(range(len(systems)), 5))
    partless = set(rng.sample(range(len(systems)), 11))
    repairs = [[i + 1, system, None if i in unassigned else rng.choice(crew_ids), rng.between(1, 300), hours[i],
                None if i in partless else rng.choice(part_ids)] for i, system in enumerate(systems)]
    hull = [r for r in repairs if r[1] == "hull"]
    shared = rng.choice(part_ids)
    hull[0][5] = shared
    hull[1][5] = shared
    rows["repairs"] = [tuple(r) for r in repairs]

    quiet = set(rng.sample(crew_ids, v["never_logged"]))
    writers = [c for c in crew_ids if c not in quiet]
    keen = rng.choice(writers)
    counts = {keen: 0}
    logs = []
    fixed_texts = list(v["hiss"])
    total_logs = v["log_count"]
    for i in range(total_logs):
        if i < 9:
            author = keen
        else:
            author = rng.choice([c for c in writers if c != keen and counts.get(c, 0) < 3])
        counts[author] = counts.get(author, 0) + 1
        kind = rng.choice(("routine", "routine", "repair", "medical", "sighting", "note"))
        logs.append([author, rng.between(1, 300), kind, rng.choice(v["texts"][kind])])
    for slot, text in zip(rng.sample(range(total_logs), len(fixed_texts)), fixed_texts):
        logs[slot][2] = "note"
        logs[slot][3] = text
    logs = rng.shuffled(logs)
    rows["logs"] = [(i + 1,) + tuple(entry) for i, entry in enumerate(logs)]

    visitors = rng.shuffled(v["visitors"])
    arrived = rng.sample(range(5, 290), len(visitors))
    aboard = set(rng.sample(range(len(visitors)), v["aboard"]))
    rows["visitors"] = [(i + 1, name, rng.choice(v["visit_ships"]), rng.choice(crew_ids), arrived[i],
                         None if i in aboard else arrived[i] + rng.between(1, 9)) for i, name in enumerate(visitors)]
    return rows


def build(which=REAL):
    """A fresh in-memory database, locked for reading (`PRAGMA query_only`); guard.py adds the authorizer on top."""
    conn = sqlite3.connect(":memory:", isolation_level=None)
    rows = build_rows(which)
    for table, _line, columns in SCHEMA:
        conn.execute("CREATE TABLE %s (%s)" % (table, ", ".join("%s %s" % (c[0], c[1]) for c in columns)))
        conn.executemany("INSERT INTO %s VALUES (%s)" % (table, ",".join("?" * len(columns))), rows[table])
    conn.execute("PRAGMA query_only = ON")
    return conn


def fingerprint(conn):
    """A hash of everything in the database, schema included (the safety tests compare it before and after)."""
    return hashlib.sha256("\n".join(conn.iterdump()).encode("utf-8")).hexdigest()
