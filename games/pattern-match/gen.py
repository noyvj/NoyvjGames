"""Pattern Match -- Practice Static: a new tape from a seed code.

The same code always gives the same tape (shared/seed.py, no clock, no other randomness). Every tape is built from a family with a known pattern and then
passed through a gate: the pattern must clear it, a family's lazy patterns must not, or the draw is thrown away and the next one tried. So every practice
tape is proved solvable before anyone sees it."""

import check
import seed

GAME = "pattern-match"
CODE_LEN = seed.CODE_LEN
ALPHABET = seed.ALPHABET
MAX_DRAWS = 40

WORDS = ("DOME", "LARK", "TERN", "VAULT", "DISH", "RIDGE", "PUMP", "HATCH", "CARGO", "MAST", "DOCK", "PROBE")
TAILS = ("ok", "now", "seen", "low", "up", "clear", "faint", "steady", "again", "soon", "north", "aft")
LETTERS = "BDFGHJKMNPRSTVXZ"


def normal_code(text):
    """A typed code as PATTERNMATCH-XXXXX, or None. The prefix may be left off and dashes or case do not matter."""
    if not isinstance(text, str) or len(text) > 40:
        return None
    raw = "".join(c for c in text.upper() if c.isalnum())
    prefix = seed.prefix_for(GAME)
    if raw.startswith(prefix) and len(raw) == len(prefix) + CODE_LEN:
        raw = raw[len(prefix):]
    if len(raw) != CODE_LEN or any(c not in ALPHABET for c in raw):
        return None
    return "%s-%s" % (prefix, raw)


def code_number(number):
    """The nth practice code this receiver hands out; a fixed list, so nothing is left to luck."""
    return seed.new_seed(GAME, seed.Rng("pattern-match/practice/%d" % number))


def _digits(rng, n):
    return "".join(str(rng.below(10)) for _ in range(n))


def _pick(rng, pool, k):
    return rng.sample(list(pool), k)


def _part_codes(rng):
    head = "".join(_pick(rng, LETTERS, 2))
    n = rng.randint(2, 4)
    tails = _pick(rng, TAILS, 12)
    keep = ["%s-%s %s" % (head, _digits(rng, n), tails[i]) for i in range(4)]
    drop = ["%s-%s %s" % (head[::-1], _digits(rng, n), tails[4]), "%s-%s %s" % (head, _digits(rng, n - 1), tails[5]),
            "%s-%s %s" % (head, _digits(rng, n + 1), tails[6]), "%s %s %s" % (head, _digits(rng, n), tails[7]),
            "%s-%sO %s" % (head, _digits(rng, n - 1), tails[8]), "A%s-%s %s" % (head, _digits(rng, n), tails[9])]
    hidden_keep = ["%s-%s %s" % (head, _digits(rng, n), tails[10]), "%s-%s" % (head, _digits(rng, n))]
    hidden_drop = ["%s-%s" % (head, _digits(rng, n + 2)), "%s%s %s" % (head, _digits(rng, n), tails[11])]
    return {"keep": keep, "drop": drop, "hidden_keep": hidden_keep, "hidden_drop": hidden_drop,
            "ref": r"^%s-\d{%d}\b" % (head, n), "lazy": [head, r"%s-\d+" % head, r"%s-\d{%d}" % (head, n)],
            "story": "A part code from %s: the right letters, a dash and %d digits, at the start." % (head, n),
            "nudge": "Count the digits, and see what comes before the letters.",
            "hint": "Start with ^, count the digits with {n} and close with \\b so more digits cannot follow."}


def _part_start(rng):
    word, other = _pick(rng, WORDS, 2)
    tails = _pick(rng, TAILS, 9)
    keep = ["%s %s" % (word, tails[i]) for i in range(4)]
    drop = ["at %s %s" % (word, tails[4]), " %s %s" % (word, tails[5]), "%s %s" % (word.lower(), tails[6]),
            "%s %s" % (other, tails[7]), "%s %s %s" % (tails[8], word, tails[0])]
    return {"keep": keep, "drop": drop, "hidden_keep": ["%s %s" % (word, tails[5]), word],
            "hidden_drop": ["re %s" % word, "%s %s" % (other, word)], "ref": "^%s" % word, "lazy": [word, word[:2]],
            "story": "Only lines that begin with %s are from the post." % word,
            "nudge": "The word matters less than where it sits.", "hint": "^ holds a pattern to the start of the line."}


def _part_end(rng):
    word, other = _pick(rng, WORDS, 2)
    tails = _pick(rng, TAILS, 9)
    keep = ["%s %s" % (tails[i], word) for i in range(4)]
    drop = ["%s %s %s" % (tails[4], word, tails[5]), "%s %s" % (word, tails[6]), "%s %s" % (tails[7], word.lower()),
            "%s %s" % (tails[8], other), "%sS" % word, "%s %s." % (tails[0], word)]
    return {"keep": keep, "drop": drop, "hidden_keep": ["all %s" % word, word],
            "hidden_drop": ["%s here" % word, "%s %s" % (word, other)], "ref": "%s$" % word, "lazy": [word, "^%s" % word],
            "story": "Finished messages end with the word %s." % word,
            "nudge": "Look at the very end of each line.", "hint": "$ holds a pattern to the end of the line."}


def _part_either(rng):
    one, two, three = _pick(rng, WORDS, 3)
    d = _pick(rng, "123456789", 8)
    keep = ["%s %s" % (one, d[0]), "%s %s" % (two, d[1]), "%s %s" % (one, d[2]), "%s %s" % (two, d[3])]
    drop = ["%s %s" % (three, d[4]), "%s x" % one, "%s %s%s" % (two, d[5], d[6]), "%s%s %s" % (three, one, d[0]),
            "%s%s" % (one, d[1]), "old %s %s" % (two, d[2])]
    return {"keep": keep, "drop": drop, "hidden_keep": ["%s %s" % (one, d[7]), "%s %s" % (two, d[7])],
            "hidden_drop": ["%s %s" % (three, d[7]), "no %s %s" % (one, d[3]), "%s two" % two],
            "ref": r"^(%s|%s) \d$" % (one, two), "lazy": ["%s|%s" % (one, two), r"\d", r"(%s|%s) \d" % (one, two)],
            "story": "A call is %s or %s, a space and one digit, and nothing else." % (one, two),
            "nudge": "Two names, one shape.", "hint": "Put the two words in ( ) with | between, and anchor both ends."}


def _part_set(rng):
    letters = _pick(rng, LETTERS, 2)
    inside = "".join(sorted(_pick(rng, "AEIOU", 3)))
    outside = [c for c in "AEIOU" if c not in inside] + _pick(rng, "XQW", 2)
    a, b = letters
    tails = _pick(rng, TAILS, 9)
    keep = ["%s%s%s %s" % (a, inside[i % 3], b, tails[i]) for i in range(4)]
    drop = ["%s%s%s %s" % (a, outside[i], b, tails[4 + i]) for i in range(4)] + ["%s%s %s" % (a, b, tails[8]), "%s%s%s%s %s" % (a, inside[0], inside[1], b, tails[0])]
    return {"keep": keep, "drop": drop, "hidden_keep": ["%s%s%s" % (a, inside[1], b), "%s%s%s here" % (a, inside[2], b)],
            "hidden_drop": ["%s%s%s" % (a, outside[0], b), "%s9%s" % (a, b)], "ref": "%s[%s]%s" % (a, inside, b),
            "lazy": ["%s.%s" % (a, b), a, b], "story": "Call signs are %s, one of a few vowels, then %s." % (a, b),
            "nudge": "Only some middle letters are allowed.", "hint": "List the allowed letters inside [ ]."}


def _part_repeat(rng):
    letter = rng.choice("ahmnoqz")
    other = rng.choice([c for c in "bdfgk" if c != letter])
    keep = ["<%s>" % (letter * n) for n in (1, 2, 3)] + ["rx <%s>" % (letter * 5)]
    drop = ["<>", "<%s>" % other, "<%s%s>" % (letter, other), "%s> torn" % (letter * 2), "<%s torn" % (letter * 2), "< %s >" % letter]
    return {"keep": keep, "drop": drop, "hidden_keep": ["<%s>" % (letter * 7), "<%s> ok" % (letter * 4)],
            "hidden_drop": ["<%s%s%s>" % (letter, other, letter), "(%s)" % letter], "ref": "<%s+>" % letter,
            "lazy": ["<%s" % letter, "%s+>" % letter, "<%s*>" % letter],
            "story": "A steady tone: <, one or more %s, >." % letter,
            "nudge": "The length changes; the shape does not.", "hint": "Use + after the letter that repeats."}


def _part_extract(rng):
    key = rng.choice(("fuel", "air", "power", "heat", "water", "speed"))
    values = []
    while len(values) < 6:
        value = str(rng.randint(2, 999))
        if value not in values:
            values.append(value)
    tails = _pick(rng, TAILS, 6)
    keep = [["%s=%s %s" % (key, values[0], tails[0]), values[0]], ["%s=%s" % (key, values[1]), values[1]],
            ["set %s=%s %s" % (key, values[2], tails[1]), values[2]], ["%s=%s." % (key, values[3]), values[3]]]
    drop = ["%s=none %s" % (key, tails[2]), "%s %s %s" % (key, values[4], tails[3]), "%s= %s" % (key, values[4]),
            "%sx=%s" % (key, values[5]), "%s:%s" % (key, values[5]), "=%s" % values[0]]
    return {"keep": [tuple(row) for row in keep], "drop": drop, "labels": [key],
            "hidden_keep": [("new %s=%s" % (key, values[5]), values[5]), ("%s=%s %s" % (key, values[4], tails[4]), values[4])],
            "hidden_drop": ["%s=x%s" % (key, values[0]), "%s==%s" % (key, values[1])], "ref": r"%s=(\d+)" % key,
            "lazy": [r"%s=\d+" % key, r"(\d+)", r"%s=(\d)" % key],
            "story": "Pull the number that follows %s= out of each line." % key,
            "nudge": "Match the label, then take the number.", "hint": "Brackets around \\d+ pull the number out."}


FAMILIES = (_part_codes, _part_start, _part_end, _part_either, _part_set, _part_repeat, _part_extract)


def solvable(tape):
    """The family's pattern clears the tape and none of its lazy patterns does."""
    rows = [r[0] for r in check.lines_of(tape)] + [r[0] for r in check.lines_of(tape, True)]
    if len(rows) != len(set(rows)):
        return False
    return check.clears(tape["ref"], tape) and not any(check.clears(p, tape) for p in tape["lazy"])


_CACHE = {}


def make(code):
    """The practice tape for a normal code. Deterministic."""
    if code in _CACHE:
        return _CACHE[code]
    for draw in range(MAX_DRAWS):
        rng = seed.Rng("%s/%d" % (code, draw))
        tape = rng.choice(FAMILIES)(rng)
        tape.setdefault("labels", [])
        if not solvable(tape):
            continue
        tape.update(id="p:" + code, code=code, title="Practice " + code[-CODE_LEN:], chapter=None, number=0,
                    log="Practice tape %s cleared." % code[-CODE_LEN:])
        if len(_CACHE) > 300:
            _CACHE.clear()
        _CACHE[code] = tape
        return tape
    raise ValueError("no tape for " + code)      # tests/test_gen.py shows this does not happen
