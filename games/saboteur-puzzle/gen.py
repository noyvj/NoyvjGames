"""Saboteur Puzzle -- making cases: build a world, let each person say true (or, if they may, untrue) things, keep only cases the solver passes.

Used twice: tools/make_cases.py froze the 40 authored cases, and Endless builds one from a seed code (same code, same case). Gates on every case:
exactly one choice of saboteur stands, no single statement settles it, and every statement is used by some deduction."""

import seed
import solver
import statements
from crew import CREW_IDS, FAILURES

GAME = "saboteur-puzzle"
PREFIX = seed.prefix_for(GAME)
CODE_LEN = seed.CODE_LEN
ALPHABET = seed.ALPHABET
MAX_ATTEMPTS = 200
MAX_EACH = 3

PLAIN = (("in_self", 4), ("in", 3), ("notin", 3), ("with", 4), ("apart", 3))
LATER = PLAIN + (("saw", 2), ("count", 3))
TALL = LATER + (("height", 4),)
FORM_SETS = {"plain": PLAIN, "later": LATER, "tall": TALL}


def _draw(rng, case, speaker, forms):
    """One random literal of a weighted kind (truth not yet checked)."""
    n, rooms, shifts = len(case["crew"]), len(case["rooms"]), case["shifts"]
    kind = rng.weighted_choice([k for k, _w in forms], [w for _k, w in forms])
    other = (speaker + 1 + rng.below(n - 1)) % n
    r, s = rng.below(rooms), rng.below(shifts)
    if kind == "in_self":
        return ["in" if rng.chance(0.7) else "notin", speaker, r, s]
    if kind in ("in", "notin"):
        return [kind, other, r, s]
    if kind in ("with", "apart"):
        a = speaker
        if rng.chance(0.35):
            a = (other + 1 + rng.below(n - 1)) % n
        if a == other:
            a = speaker
        pair = sorted((a, other))
        return [kind, pair[0], pair[1], s]
    if kind == "saw":
        return ["saw", speaker, other, r]
    if kind == "count":
        return ["count", r, s, rng.weighted_choice([0, 1, 2, 3], [3, 3, 3, 1])]
    k = rng.below(len(case["scenes"]))
    return [rng.choice(["shorter", "taller"]), k, rng.below(n)]


def _wanted(rng, case, speaker, want, culprits, world, forms, taken, forgot=None):
    """A literal with the wanted truth, or None. `forgot`: the literal must name this room."""
    for _ in range(60):
        form = _draw(rng, case, speaker, forms)
        if tuple(form) in taken or (forgot is not None and statements.room_of(form) != forgot):
            continue
        if statements.truth(case, form, world, culprits) == want:
            return form
    return None


def _sinks(probe, new_id, candidates, culprits):
    """Does this statement belong to a smallest contradiction for some wrong choice (so it is not filler)?"""
    order = [i for i in range(len(probe.statements)) if i != new_id] + [new_id]
    for choice in candidates:
        if choice != culprits:
            found = probe.core(choice, order)
            if found and new_id in found:
                return True
    return False


def build(spec, rng):
    """One attempt at a case, or None if it fails a gate."""
    n, shifts = spec["n"], spec["shifts"]
    crew = list(spec.get("crew") or rng.sample(CREW_IDS, n))
    failures = list(spec["failures"])
    scenes_rooms = [FAILURES[f][0] for f in failures]
    spare = [r for r in ("bridge", "galley", "engine", "cargo", "airlock", "med", "bunks") if r not in scenes_rooms]
    rooms = scenes_rooms + rng.sample(spare, spec["rooms"] - len(scenes_rooms))
    order = ("bridge", "galley", "engine", "cargo", "airlock", "med", "bunks")
    rooms.sort(key=order.index)
    scenes = [[rooms.index(FAILURES[f][0]), rng.below(shifts)] for f in failures]

    people = rng.shuffled(range(n))
    culprits = tuple(people[:len(failures)])
    rest = people[len(failures):]
    roles = {}
    if spec.get("eng"):
        roles["eng"] = rest.pop()
    if spec.get("fainter"):
        roles["fainter"] = rest.pop()
    if spec.get("pair"):
        covering = rng.chance(0.35)
        first = culprits[rng.below(len(culprits))] if covering else rest.pop()
        roles["pair"] = sorted((first, rest.pop()))
    joker = None
    if spec.get("joker"):
        joker = rest.pop()
        roles["joker"] = True

    world = [[rng.below(len(rooms)) for _ in range(shifts)] for _ in range(n)]
    for k, p in enumerate(culprits):
        world[p][scenes[k][1]] = scenes[k][0]
    forgot = None
    if "fainter" in roles:
        forgot = rng.below(len(rooms))

    case = {"crew": crew, "rooms": rooms, "shifts": shifts, "failures": failures, "scenes": scenes, "roles": roles, "log": [], "statements": []}

    # the door log: true badge and sensor lines that do not simply place a culprit at the scene
    seen = set()
    for _ in range(spec.get("log", 0) * 6):
        if len(case["log"]) >= spec.get("log", 0):
            break
        if rng.chance(0.65):
            p, s = rng.below(n), rng.below(shifts)
            if p in culprits or ("badge", p) in seen:
                continue
            seen.add(("badge", p))
            case["log"].append(["in", p, world[p][s], s])
        else:
            r, s = rng.below(len(rooms)), rng.below(shifts)
            if [r, s] in scenes or ("sensor", r, s) in seen:
                continue
            seen.add(("sensor", r, s))
            case["log"].append(["count", r, s, sum(1 for spots in world if spots[s] == r)])

    probe = solver.Case(case)
    candidates = [c for c in probe.candidates() if not probe.barred(c)]
    alive = probe.survivors((), candidates)
    if culprits not in alive or len(alive) < min(3, len(candidates)):
        return None

    forms = FORM_SETS[spec.get("forms", "plain")]
    pair = roles.get("pair") or ()
    covered = any(p in culprits for p in pair)
    said = [0] * n
    taken = set()
    turns = rng.shuffled(range(n))
    for rnd in range(MAX_EACH):
        for speaker in turns:
            if alive == [culprits] and min(said) >= 1:
                break
            if alive == [culprits] and said[speaker]:
                continue
            lies = speaker in culprits or (covered and speaker in pair)
            options = []
            for _ in range(spec.get("tries", 8)):
                if speaker == joker:
                    form = _wanted(rng, case, speaker, False, culprits, world, forms, taken)
                elif lies:
                    form = _wanted(rng, case, speaker, not (rnd == 0 or rng.chance(0.4)), culprits, world, forms, taken)
                elif speaker == roles.get("fainter") and rnd == 0 and rng.chance(0.5):
                    form = _wanted(rng, case, speaker, False, culprits, world, forms, taken, forgot)
                else:
                    form = _wanted(rng, case, speaker, True, culprits, world, forms, taken)
                if form is not None:
                    options.append(form)
            if not options:
                continue
            best, best_alive = None, None
            settled = alive == [culprits]
            for form in options:
                case["statements"].append([speaker] + form)
                probe = solver.Case(case)
                new_id = len(case["statements"]) - 1
                left = probe.survivors(None, alive)
                if culprits in left and len(probe.survivors((new_id,), candidates)) >= 2:       # never settles the case alone
                    gone = len(alive) - len(left)
                    good = gone >= 1 and not (rnd == 0 and len(left) == 1 and min(said) == 0 and len(case["statements"]) < 3)
                    if settled:
                        good = _sinks(probe, new_id, candidates, culprits)
                    score = (good, -gone)
                    if best is None or score > best[0]:
                        best, best_alive = (score, form), left
                case["statements"].pop()
                if settled and best and best[0][0]:
                    break
            if best is None:
                continue
            if said[speaker] and len(best_alive) == len(alive):
                continue
            case["statements"].append([speaker] + best[1])
            taken.add(tuple(best[1]))
            said[speaker] += 1
            alive = best_alive
    if alive != [culprits] or min(said) < 1:
        return None

    case["answer"] = list(culprits)
    case["world"] = world
    if joker is not None:
        case["joker"] = joker
    if forgot is not None:
        case["forgot"] = forgot

    def fresh(speaker):
        if speaker == joker:
            want = False
        elif speaker in culprits or (covered and speaker in pair):
            want = rng.chance(0.4)
        else:
            want = True
        form = _wanted(rng, case, speaker, want, culprits, world, forms, taken)
        if form is not None:
            taken.add(tuple(form))
        return form

    case["statements"].sort(key=lambda st: st[0])          # grouped by speaker first: the gate judges the sheet exactly as it is shown
    return _gate(case, culprits, spec, fresh)


def _gate(case, culprits, spec, fresh):
    """Unique, no one-statement case, nothing idle. An idle statement is dropped, or swapped for one that does some work."""
    for _ in range(10):
        probe = solver.Case(case)
        if probe.survivors() != [culprits] or probe.solvable_by_one():
            return None
        used = probe.used(culprits)
        idle = [i for i in range(len(case["statements"])) if i not in used]
        if not idle:
            break
        spare = [i for i in idle if sum(1 for st in case["statements"] if st[0] == case["statements"][i][0]) > 1]
        if spare:
            del case["statements"][spare[-1]]
            continue
        if not _swap(case, culprits, idle[0], fresh):
            return None
    else:
        return None
    limit = spec.get("steps")
    if limit and len(probe.chain(culprits)) + 1 > limit:
        return None
    return case


def _swap(case, culprits, at, fresh):
    """Replace statement `at` with another thing the same person could say that takes part in a deduction."""
    old = case["statements"][at]
    speaker = old[0]
    candidates = solver.Case(case).candidates()
    for _ in range(14):
        form = fresh(speaker)
        if form is None:
            continue
        case["statements"][at] = [speaker] + form
        probe = solver.Case(case)
        wrong = [c for c in candidates if not probe.barred(c)]
        if probe.survivors() == [culprits] and len(probe.survivors((at,), wrong)) >= 2 and _sinks(probe, at, wrong, culprits):
            return True
    case["statements"][at] = old
    return False


def make(spec, label):
    """The first attempt of `label` that passes. Deterministic."""
    base = seed.Rng(label)
    for attempt in range(MAX_ATTEMPTS):
        case = build(spec, base.fork(str(attempt)))
        if case:
            case["attempt"] = attempt
            return case
    return None


# ---- Endless -----------------------------------------------------------------------------------------------------------
def normal_code(text):
    """A typed seed code as SABOTEURPUZZ-XXXXX, or None. The prefix (long or short) may be left off; dashes and case do not matter."""
    if not isinstance(text, str) or len(text) > 48:
        return None
    raw = "".join(c for c in text.upper() if c.isalnum())
    for prefix in ("SABOTEURPUZZLE", PREFIX):
        if raw.startswith(prefix) and len(raw) == len(prefix) + CODE_LEN:
            raw = raw[len(prefix):]
    if len(raw) != CODE_LEN or any(c not in ALPHABET for c in raw):
        return None
    return "%s-%s" % (PREFIX, raw)


def code_number(number):
    """The nth Endless code this ship hands out; a fixed list, so nothing is left to luck."""
    return seed.new_seed(GAME, seed.Rng("%s/endless/%d" % (GAME, number)))


def endless_spec(rng):
    n = rng.weighted_choice([4, 5, 6], [2, 4, 2])
    shifts = 1 if n == 4 else rng.weighted_choice([1, 2], [2, 3])
    spec = {"n": n, "shifts": shifts, "rooms": 4 if n == 4 else 5, "failures": [rng.choice(list(FAILURES))], "tries": 5,
            "forms": "plain" if shifts == 1 else "later", "log": 0 if shifts == 1 else 2}
    if n >= 5:
        extra = rng.choice(["", "joker", "eng", "fainter", "pair"])
        if extra:
            spec[extra] = True
        if extra == "joker" and n == 6:                        # the one slow shape; keep it to a single shift
            spec.update({"shifts": 1, "forms": "plain", "log": 0})
    return spec


def endless(code):
    """The case for a canonical code."""
    spec = endless_spec(seed.Rng(code + "#shape"))
    case = make(spec, code)
    if case is None:                                           # not reached in 2,000 tested seeds; a plain shape always passes
        case = make({"n": 4, "shifts": 1, "rooms": 4, "failures": ["alarm"], "tries": 6}, code + "#plain")
    return case
