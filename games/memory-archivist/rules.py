"""Memory Archivist -- the rules of a memory, and the two programs that prove every memory fair.

A memory is a list of scraps. Each scrap is (text, tags). The tags are a tiny language:

    @dawn            the time of day (words in TIMES, earliest first)
    kettle=hot       the value of something that changes; the memory declares each one as "cold>hot" (direction
                     known) or "off|on" (it changes once, but which came first is not recorded)
    #fill[the kettle is filled]    a name for this scrap
    >fill            this scrap speaks of that one, so it comes after it
    +fill            this scrap comes immediately after that one

`Memory` turns the tags into constraints. `count_orders` tries every order (a proof that there is exactly one) and
`propagate` reasons without ever guessing (a proof that a player can always deduce it). Nothing here reads a clock or a
random source.
"""

import re

TIMES = ("before light", "dawn", "morning", "noon", "afternoon", "dusk", "evening", "night", "late night")
TIME_CODES = {"pre": 0, "dawn": 1, "morn": 2, "noon": 3, "aft": 4, "dusk": 5, "eve": 6, "night": 7, "late": 8}
PEOPLE = ("ilse", "bram", "noor", "pim")

_TAG = re.compile(r"#(\w+)\[([^\]]*)\]|(\S+)")


def fnv(text):
    """A small fixed hash, so shuffles and corruption never depend on chance."""
    h = 2166136261
    for ch in text.encode("utf-8"):
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h


def pretty(value):
    return value.replace("_", " ")


def subject(key):
    return key.capitalize() if key in PEOPLE else "The " + pretty(key)


class Track:
    """Something that changes during a memory."""

    def __init__(self, key, spec):
        self.key = key
        self.directed = ">" in spec
        self.values = tuple(spec.split(">" if self.directed else "|"))
        self.label = subject(key)

    def describe(self):
        words = [pretty(v) for v in self.values]
        if self.directed:
            return "%s: %s" % (self.label, " then ".join(words))
        return "%s: %s (changes only once; which came first is not recorded)" % (self.label, " or ".join(words))

    def chip(self, value):
        return "%s: %s" % (pretty(self.key) if self.key not in PEOPLE else self.label, pretty(value))


def parse_tags(spec):
    out = {"time": None, "tracks": {}, "mark": None, "mark_label": "", "after": [], "follows": []}
    for m in _TAG.finditer(spec):
        if m.group(1):
            out["mark"], out["mark_label"] = m.group(1), m.group(2)
            continue
        tag = m.group(3)
        if tag.startswith("@"):
            out["time"] = TIME_CODES[tag[1:]]
        elif tag.startswith(">"):
            out["after"].append(tag[1:])
        elif tag.startswith("+"):
            out["follows"].append(tag[1:])
        else:
            key, value = tag.split("=")
            out["tracks"][key] = value
    return out


class Memory:
    """One memory. Scrap numbers (0..n-1) are the order the page shows loose scraps in; `solution` is the true order."""

    def __init__(self, data):
        self.id = data["id"]
        self.title = data["title"]
        self.day = data["day"]
        self.corrupt = data["corrupt"]
        self.restored_text = data["restored"]
        self.tracks = {k: Track(k, v) for k, v in data["tracks"].items()}
        source = data["scraps"]
        n = len(source)
        self.n = n
        perm = sorted(range(n), key=lambda i: (fnv(self.id + ":" + str(i)), i))
        if sum(1 for pos, i in enumerate(perm) if pos == i) > 1:
            for turn in range(1, n):
                turned = perm[turn:] + perm[:turn]
                if sum(1 for pos, i in enumerate(turned) if pos == i) <= 1:
                    perm = turned
                    break
        self.scraps = []
        for i in perm:
            text, spec = source[i]
            scrap = parse_tags(spec)
            scrap["text"] = text
            self.scraps.append(scrap)
        self.solution = [perm.index(i) for i in range(n)]
        self.marks = {s["mark"]: k for k, s in enumerate(self.scraps) if s["mark"]}
        level = self.corrupt
        count = 0 if not level else -(-n * level // 3)
        ranked = sorted(range(n), key=lambda k: (fnv(self.id + "~" + str(k)), k))
        self.corrupted = frozenset(ranked[:count])

    # ---- the constraints -------------------------------------------------------------------------------------------
    def direct(self, a, b):
        """Words for why scrap a must come before scrap b, from a rule that names them both, or None."""
        x, y = self.scraps[a], self.scraps[b]
        if a in [self.marks[m] for m in y["follows"]]:
            return "one of them happens just after the other, with nothing between"
        if x["time"] is not None and y["time"] is not None and x["time"] < y["time"]:
            return "%s comes before %s" % (TIMES[x["time"]], TIMES[y["time"]])
        for key, value in x["tracks"].items():
            track = self.tracks[key]
            other = y["tracks"].get(key)
            if track.directed and other is not None and track.values.index(value) < track.values.index(other):
                name = track.label if key in PEOPLE else track.label.lower()
                return "%s goes %s, then %s" % (name, pretty(value), pretty(other))
        if a in [self.marks[m] for m in y["after"]]:
            return "the other speaks of \"%s\", so it comes later" % x["mark_label"]
        return None

    def precedence(self):
        return {(a, b) for a in range(self.n) for b in range(self.n) if a != b and self.direct(a, b)}

    def follows(self):
        """(a, b): b comes immediately after a."""
        return [(self.marks[m], k) for k, s in enumerate(self.scraps) for m in s["follows"]]

    def undirected(self):
        """For each undirected track, {value: [scraps]}."""
        out = []
        for key, track in self.tracks.items():
            if not track.directed:
                groups = {v: [k for k, s in enumerate(self.scraps) if s["tracks"].get(key) == v] for v in track.values}
                out.append((key, groups))
        return out

    def valid(self, order):
        """Does this complete order (scrap numbers, first to last) obey every rule?"""
        if sorted(order) != list(range(self.n)):
            return False
        pos = {k: i for i, k in enumerate(order)}
        if any(pos[a] > pos[b] for a, b in self.precedence()):
            return False
        if any(pos[b] != pos[a] + 1 for a, b in self.follows()):
            return False
        for key, track in self.tracks.items():
            if not track.directed and self._returns(order, key):
                return False
        return True

    def _returns(self, order, key):
        seen = []
        for k in order:
            v = self.scraps[k]["tracks"].get(key)
            if v is None or (seen and seen[-1] == v):
                continue
            if v in seen:
                return True
            seen.append(v)
        return False


def count_orders(memory, limit=2):
    """Every order that obeys the rules, up to `limit` of them. Exhaustive: it only skips orders already broken."""
    before = memory.precedence()
    need = {k: {a for a, b in before if b == k} for k in range(memory.n)}
    follow_of = {a: b for a, b in memory.follows()}
    lead_of = {b: a for a, b in memory.follows()}
    free = [t.key for t in memory.tracks.values() if not t.directed]
    found = []

    def walk(order, used):
        if len(found) >= limit:
            return
        if len(order) == memory.n:
            found.append(list(order))
            return
        last = order[-1] if order else None
        forced = follow_of.get(last)
        for k in range(memory.n):
            if k in used or (forced is not None and k != forced) or (k in lead_of and lead_of[k] != last):
                continue
            if not need[k] <= used:
                continue
            order.append(k)
            used.add(k)
            if not any(memory._returns(order, key) for key in free):
                walk(order, used)
            used.discard(k)
            order.pop()

    walk([], set())
    return found


def propagate(memory):
    """The order found by reasoning alone (no search, no guessing), or None if the reasoning gets stuck."""
    n = memory.n
    less = [[False] * n for _ in range(n)]
    for a, b in memory.precedence():
        less[a][b] = True
    follows = memory.follows()
    groups = memory.undirected()
    domain = [set(range(n)) for _ in range(n)]
    changed = True
    while changed:
        changed = False

        def put(a, b):
            nonlocal changed
            if a != b and not less[a][b]:
                less[a][b] = True
                changed = True

        for a, b in follows:
            put(a, b)
            for k in range(n):
                if k not in (a, b):
                    if less[k][b]:
                        put(k, a)
                    if less[a][k]:
                        put(b, k)
        for _key, sides in groups:
            values = [v for v in sides if sides[v]]
            for i, v in enumerate(values):
                for w in values[i + 1:]:
                    for first, second in ((v, w), (w, v)):
                        if any(less[a][b] for a in sides[first] for b in sides[second]):
                            for a in sides[first]:
                                for b in sides[second]:
                                    put(a, b)
        for k in range(n):
            for i in range(n):
                if less[i][k]:
                    for j in range(n):
                        if less[k][j]:
                            put(i, j)

        def narrow(k, allowed):
            nonlocal changed
            new = domain[k] & allowed
            if new != domain[k]:
                domain[k] = new
                changed = True

        for k in range(n):
            narrow(k, set(range(sum(less[i][k] for i in range(n)), n - sum(less[k][j] for j in range(n)))))
        for a, b in follows:
            narrow(b, {p + 1 for p in domain[a]})
            narrow(a, {p - 1 for p in domain[b]})
        for k in range(n):
            if len(domain[k]) == 1:
                for other in range(n):
                    if other != k:
                        narrow(other, set(range(n)) - domain[k])
        for p in range(n):
            takers = [k for k in range(n) if p in domain[k]]
            if len(takers) == 1:
                narrow(takers[0], {p})
        if any(not d for d in domain):
            return None
        for i in range(n):
            for j in range(n):
                if i != j and max(domain[i]) < min(domain[j]):
                    put(i, j)
    if any(len(d) != 1 for d in domain):
        return None
    return sorted(range(n), key=lambda k: min(domain[k]))
