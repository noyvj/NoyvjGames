"""Saboteur Puzzle -- the fairness solver.

A case is solved by asking, for every possible culprit (or ordered pair of culprits), "is there any arrangement of the crew, with any allowed role
choice, in which everyone who is bound to the truth told it?". Positions are small finite domains, so a propagate-and-branch search settles it at once.

Rules (all shown to the player):
  crew       tells the truth           saboteur   may say anything; was in the room where their failure happened, at that shift
  engineer   named; tells the truth    joker      unnamed; never the saboteur; everything they say is false
  fainter    named; never the saboteur; anything they say that names one particular room (unknown) may be wrong
  pair       named; if one of them is a saboteur the other covers, so both may say anything; otherwise both tell the truth
"""

from itertools import permutations

import statements


class Case:
    """A wrapper that precomputes what the search needs and remembers answers."""

    def __init__(self, data):
        self.data = data
        self.n = len(data["crew"])
        self.shifts = data["shifts"]
        self.full = (1 << len(data["rooms"])) - 1
        self.scenes = [tuple(x) for x in data["scenes"]]
        self.statements = data["statements"]
        roles = data.get("roles") or {}
        self.engineer = roles.get("eng")
        self.fainter = roles.get("fainter")
        self.pair = tuple(roles["pair"]) if roles.get("pair") else ()
        self.has_joker = bool(roles.get("joker"))
        self.cache = {}

    # ---- hypotheses -------------------------------------------------------------------------------------------------
    def candidates(self):
        """Every ordered choice of culprits, one per failure."""
        return list(permutations(range(self.n), len(self.scenes)))

    def barred(self, culprits):
        """Why the sheet itself rules this choice out, or None."""
        for p in culprits:
            if p == self.engineer:
                return "engineer"
            if p == self.fainter:
                return "fainter"
        return None

    def unbound(self, speaker, culprits):
        if speaker in culprits:
            return True
        if speaker in self.pair:
            return any(p in culprits for p in self.pair)
        return False

    def jokers(self, culprits, honest=()):
        if not self.has_joker:
            return (None,)
        out = [p for p in range(self.n) if p not in culprits and p not in self.pair and p != self.engineer and p != self.fainter and p not in honest]
        return out

    def forgotten(self):
        return (None,) if self.fainter is None else range(len(self.data["rooms"]))

    # ---- one search -------------------------------------------------------------------------------------------------
    def satisfiable(self, culprits, ids, literals=(), honest=()):
        """Can these statements (by index) stand under this choice? `literals` are (form, wanted truth) pairs forced whoever said them;
        `honest` are people declared truthful."""
        if self.barred(culprits) or any(p in culprits for p in honest):
            return False
        key = None
        if not literals and not honest:
            key = (culprits, tuple(ids))
            if key in self.cache:
                return self.cache[key]
        found = self._search(culprits, ids, literals, honest)
        if key is not None:
            self.cache[key] = found
        return found

    def _search(self, culprits, ids, literals, honest):
        extra = [i for i, st in enumerate(self.statements) if st[0] in honest and st[0] != self.fainter]
        for joker in self.jokers(culprits, honest):
            for forgot in self.forgotten():
                domains = [self.full] * (self.n * self.shifts)
                constraints = []
                ok = True
                for k, p in enumerate(culprits):
                    r, s = self.scenes[k]
                    ok = ok and self._add(domains, constraints, ["in", p, r, s], True, culprits)
                for fact in self.data.get("log", ()):
                    ok = ok and self._add(domains, constraints, fact, True, culprits)
                for i in list(ids) + extra:
                    if not ok:
                        break
                    speaker, form = self.statements[i][0], self.statements[i][1:]
                    if self.unbound(speaker, culprits):
                        continue
                    if speaker == joker:
                        ok = self._add(domains, constraints, form, False, culprits)
                    elif speaker == self.fainter and statements.room_of(form) == forgot:
                        continue
                    else:
                        ok = self._add(domains, constraints, form, True, culprits)
                for form, wanted in literals:
                    ok = ok and self._add(domains, constraints, form, wanted, culprits)
                if ok and _solve_once(domains, constraints, self.n, self.shifts):
                    return True
        return False

    def marks_fit(self, culprits, marked, honest=(), literals=()):
        """Can the player's marks all be right if `culprits` did it? Only what is marked is assumed: `marked` maps statement index to True or
        False, `honest` people told only the truth, `literals` are scratch-grid facts. Unmarked statements are left open, so the check can never
        be used to fish for the answer."""
        if self.barred(culprits) or any(p in culprits for p in honest):
            return False
        wanted = dict(marked)
        for i, st in enumerate(self.statements):
            if st[0] in honest and st[0] != self.fainter and wanted.setdefault(i, True) is False:
                return False
        for joker in self.jokers(culprits, honest):
            for forgot in self.forgotten():
                if not all(self._may(self.statements[i], truth, culprits, joker, forgot) for i, truth in wanted.items()):
                    continue
                domains = [self.full] * (self.n * self.shifts)
                constraints = []
                ok = True
                forced = [(["in", p, self.scenes[k][0], self.scenes[k][1]], True) for k, p in enumerate(culprits)]
                forced += [(fact, True) for fact in self.data.get("log", ())]
                forced += [(self.statements[i][1:], truth) for i, truth in wanted.items()]
                for form, truth in forced + list(literals):
                    ok = ok and self._add(domains, constraints, form, truth, culprits)
                if ok and _solve_once(domains, constraints, self.n, self.shifts):
                    return True
        return False

    def _may(self, statement, truth, culprits, joker, forgot):
        """May this person have said something of this truth, under this choice?"""
        speaker, form = statement[0], statement[1:]
        if self.unbound(speaker, culprits):
            return True
        if speaker == joker:
            return not truth
        return truth or (speaker == self.fainter and statements.room_of(form) == forgot)

    def _add(self, domains, constraints, form, wanted, culprits):
        kind = form[0]
        S = self.shifts
        if kind in ("in", "notin"):
            v = form[1] * S + form[3]
            bit = 1 << form[2]
            domains[v] &= bit if (kind == "in") == wanted else ~bit
            return bool(domains[v])
        if kind in ("with", "apart"):
            a, b = form[1] * S + form[3], form[2] * S + form[3]
            constraints.append(("eq" if (kind == "with") == wanted else "ne", a, b))
        elif kind == "saw":
            constraints.append(("saw" if wanted else "nosaw", form[1], form[2], 1 << form[3]))
        elif kind == "count":
            constraints.append(("cnt" if wanted else "ncnt", form[2], 1 << form[1], form[3]))
        else:
            return statements.truth(self.data, form, None, culprits) == wanted
        return True

    # ---- the questions the game asks ---------------------------------------------------------------------------------
    def survivors(self, ids=None, among=None):
        ids = range(len(self.statements)) if ids is None else ids
        ids = tuple(sorted(ids))
        return [c for c in (self.candidates() if among is None else among) if self.satisfiable(c, ids)]

    def core(self, culprits, order=None):
        """A smallest-by-deletion set of statements that cannot stand if `culprits` did it. None if the choice can stand."""
        ids = list(range(len(self.statements))) if order is None else list(order)
        if self.satisfiable(culprits, tuple(sorted(ids))):
            return None
        if not self.satisfiable(culprits, ()):
            return []
        keep = list(ids)
        for i in ids:
            trial = [x for x in keep if x != i]
            if not self.satisfiable(culprits, tuple(sorted(trial))):
                keep = trial
        return sorted(keep)

    def best_core(self, culprits):
        """The shortest of a few deletion orders."""
        ids = list(range(len(self.statements)))
        best = None
        for order in (ids, ids[::-1], ids[len(ids) // 2:] + ids[:len(ids) // 2]):
            found = self.core(culprits, order)
            if found is None:
                return None
            if best is None or len(found) < len(best):
                best = found
        return best

    def chain(self, truth):
        """The deduction used by hints: [(statement ids, [culprit choices it rules out])], greedy, shortest cores first. Choices the sheet itself
        rules out are left out."""
        left = [c for c in self.candidates() if c != truth and not self.barred(c)]
        cores = {}
        for c in left:
            found = self.best_core(c)
            if found is not None:
                cores[c] = found
        steps = []
        left = [c for c in left if c in cores]
        while left:
            best = None
            for c in left:
                gone = [d for d in left if not self.satisfiable(d, tuple(cores[c]))]
                score = (len(gone), -len(cores[c]))
                if best is None or score > best[0]:
                    best = (score, cores[c], gone)
            steps.append((best[1], best[2]))
            left = [c for c in left if c not in best[2]]
        return steps

    def used(self, truth):
        """The statements that some deduction uses (belong to a smallest contradiction for a wrong choice)."""
        wrong = [c for c in self.candidates() if c != truth and not self.barred(c)]
        seen = set()
        for c in wrong:
            found = self.core(c)
            if found:
                seen.update(found)
        ids = list(range(len(self.statements)))
        for i in ids:
            if i in seen:
                continue
            order = [x for x in ids if x != i] + [i]
            for c in wrong:
                if self.satisfiable(c, tuple(x for x in ids if x != i)):
                    found = self.core(c, order)          # without i this choice stands, so i is needed to sink it
                    if found:
                        seen.update(found)
                        break
            else:
                for c in wrong:
                    found = self.core(c, order)
                    if found and i in found:
                        seen.update(found)
                        break
        return seen

    def solvable_by_one(self):
        """True if any single statement settles the case on its own."""
        return any(len(self.survivors((i,))) < 2 for i in range(len(self.statements)))


MEMO_LIMIT = 40000
_MEMO = {}


def _solve_once(domains, constraints, n, shifts):
    """_solve with a memory: making and checking cases asks the same question many times."""
    key = (n, shifts, tuple(domains), frozenset(constraints))
    found = _MEMO.get(key)
    if found is None:
        if len(_MEMO) >= MEMO_LIMIT:
            _MEMO.clear()
        found = _MEMO[key] = _solve(domains, constraints, n, shifts)
    return found


def _solve(domains, constraints, n, shifts):
    """Propagate; try the lowest room for everyone; if something is still wrong, split one person's rooms for that broken rule and recurse.
    Splitting only where a rule is broken keeps a hopeless branch from being retried once for every person nobody mentioned."""
    if not _propagate(domains, constraints, n, shifts):
        return False
    weight = [0] * len(domains)
    for c in constraints:
        if c[0] in ("eq", "ne"):
            weight[c[1]] += 1
            weight[c[2]] += 1
    guess = [d & -d for d in domains]
    for c in constraints:
        if _holds(guess, c, n, shifts):
            continue
        kind = c[0]
        if kind in ("eq", "ne"):
            involved = (c[1], c[2])
        elif kind in ("saw", "nosaw"):
            involved = [v for s in range(shifts) for v in (c[1] * shifts + s, c[2] * shifts + s)]
        else:
            involved = range(c[1], n * shifts, shifts)
        best, size = -1, 999
        for v in involved:
            d = domains[v]
            if d & (d - 1):
                k = bin(d).count("1") * 16 - weight[v]        # few rooms left first, then the person the most rules mention
                if k < size:
                    best, size = v, k
        if best < 0:
            return False
        d = domains[best]
        bit = c[2] if kind in ("cnt", "ncnt") else c[3] if kind in ("saw", "nosaw") else d & -d
        if not d & bit or d == bit:
            bit = d & -d
        for part in (bit, d & ~bit):
            trial = domains[:]
            trial[best] = part
            if _solve(trial, constraints, n, shifts):
                return True
        return False
    return True


def _holds(spots, c, n, shifts):
    kind = c[0]
    if kind == "eq":
        return spots[c[1]] == spots[c[2]]
    if kind == "ne":
        return spots[c[1]] != spots[c[2]]
    if kind in ("saw", "nosaw"):
        p, q, bit = c[1] * shifts, c[2] * shifts, c[3]
        met = any(spots[p + s] == bit and spots[q + s] == bit for s in range(shifts))
        return met if kind == "saw" else not met
    s, bit, want = c[1], c[2], c[3]
    there = 0
    for v in range(s, n * shifts, shifts):
        if spots[v] == bit:
            there += 1
    return (there == want) if kind == "cnt" else (there != want)


def _propagate(domains, constraints, n, shifts):
    changed = True
    while changed:
        changed = False
        for c in constraints:
            kind = c[0]
            if kind == "eq":
                a, b = c[1], c[2]
                both = domains[a] & domains[b]
                if not both:
                    return False
                if both != domains[a] or both != domains[b]:
                    domains[a] = domains[b] = both
                    changed = True
            elif kind == "ne":
                a, b = c[1], c[2]
                if a == b:
                    return False
                for x, y in ((a, b), (b, a)):
                    d = domains[x]
                    if not d & (d - 1) and domains[y] & d:
                        domains[y] &= ~d
                        if not domains[y]:
                            return False
                        changed = True
            elif kind in ("saw", "nosaw"):
                p, q, bit = c[1] * shifts, c[2] * shifts, c[3]
                if kind == "saw":
                    open_shifts = [s for s in range(shifts) if domains[p + s] & bit and domains[q + s] & bit]
                    if not open_shifts:
                        return False
                    if len(open_shifts) == 1:
                        s = open_shifts[0]
                        if domains[p + s] != bit or domains[q + s] != bit:
                            domains[p + s] = domains[q + s] = bit
                            changed = True
                else:
                    for s in range(shifts):
                        for x, y in ((p + s, q + s), (q + s, p + s)):
                            if domains[x] == bit and domains[y] & bit:
                                domains[y] &= ~bit
                                if not domains[y]:
                                    return False
                                changed = True
            else:
                s, bit, want = c[1], c[2], c[3]
                must, may, loose = 0, 0, []
                for v in range(s, n * shifts, shifts):
                    d = domains[v]
                    if d & bit:
                        may += 1
                        if d == bit:
                            must += 1
                        else:
                            loose.append(v)
                if kind == "cnt":
                    if must > want or may < want:
                        return False
                    if loose and (must == want or may == want):
                        for v in loose:
                            domains[v] = domains[v] & ~bit if must == want else bit
                        changed = True
                else:
                    if not loose and must == want:
                        return False
                    if len(loose) == 1:
                        v = loose[0]
                        if must == want:
                            domains[v] = bit
                            changed = True
                        elif may == want:
                            domains[v] &= ~bit
                            changed = True
    return True
