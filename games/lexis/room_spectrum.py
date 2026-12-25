"""Lexis side room -- the spectrum planet (R4-PX-15): a world that speaks in light lines.

Each signal is a handful of bright lines. The player says which elements are sending it, against a card of
real emission lines. tests/test_room_spectrum.py proves that exactly one choice of elements (and, for the
moving signals, one shift) explains every line, given that each named element shows at least two of its
lines.

The wavelengths are strong lines of the neutral atoms, air wavelengths in nanometres rounded to 0.1, from the
NIST Handbook of Basic Atomic Spectroscopic Data (physics.nist.gov/PhysRefData/Handbook), read 2026-12-25.
"""

from itertools import combinations

from roomkit import clean_done, done_ids, mark_done, merge_done

ID, TITLE, NEEDS = "spectrum", "Spectrum world", "pulse"
BLURB = "A world that speaks in light. Match its bright lines against the lines real elements give off."
SOURCE = "Lines from the NIST Handbook of Basic Atomic Spectroscopic Data, read 2026-12-25."

ELEMENTS = {
    "H": ("hydrogen", (410.2, 434.0, 486.1, 656.3)),
    "He": ("helium", (447.1, 501.6, 587.6, 667.8, 706.5)),
    "Li": ("lithium", (610.4, 670.8)),
    "Ne": ("neon", (585.2, 640.2, 692.9, 703.2)),
    "Na": ("sodium", (589.0, 589.6)),
    "Hg": ("mercury", (404.7, 435.8, 546.1, 577.0, 579.1)),
}
MAX_SHIFT = 60            # tenths of a nanometre either way, for a moving sender

# (lines seen, elements sending, shift in tenths of a nanometre, moving?)
SIGNALS = (
    ((410.2, 486.1, 656.3), ("H",), 0, False),
    ((589.0, 589.6), ("Na",), 0, False),
    ((404.7, 435.8, 546.1, 579.1), ("Hg",), 0, False),
    ((447.1, 587.6, 610.4, 667.8, 670.8), ("He", "Li"), 0, False),
    ((434.0, 486.1, 585.2, 640.2, 703.2), ("H", "Ne"), 0, False),
    ((501.6, 587.6, 589.0, 589.6, 706.5), ("He", "Na"), 0, False),
    ((414.2, 438.0, 490.1, 660.3), ("H",), 40, True),
    ((433.3, 543.6, 574.5, 586.5, 587.1), ("Hg", "Na"), -25, True),
)
IDS = tuple("signal%d" % (i + 1) for i in range(len(SIGNALS)))


def _tenths(value):
    return int(round(value * 10))


def explains(lines, chosen, shift):
    """True when every seen line (less the shift) is a line of a chosen element and each chosen element
    shows at least two."""
    seen = [_tenths(x) - shift for x in lines]
    own = {e: {_tenths(x) for x in ELEMENTS[e][1]} for e in chosen}
    return (all(any(abs(v - w) <= 2 for e in chosen for w in own[e]) for v in seen)
            and all(sum(any(abs(v - w) <= 2 for w in own[e]) for v in seen) >= 2 for e in chosen))


def readings(lines, moving):
    """Every set of elements that explains the lines, at any shift a sender of that kind could have."""
    shifts = range(-MAX_SHIFT, MAX_SHIFT + 1) if moving else (0,)
    return sorted({chosen for size in (1, 2, 3) for chosen in combinations(sorted(ELEMENTS), size)
                   for shift in shifts if explains(lines, chosen, shift)})


def clean(raw):
    return clean_done(raw, IDS)


merge = merge_done


def progress(ctx):
    return len(done_ids(ctx, ID)), len(SIGNALS)


def view(ctx):
    done = done_ids(ctx, ID)
    signals = []
    for key, (lines, sending, shift, moving) in zip(IDS, SIGNALS):
        entry = {"id": key, "lines": list(lines), "moving": moving, "done": key in done}
        if entry["done"]:
            entry["answer"] = [ELEMENTS[e][0] for e in sending]
            entry["shift"] = shift / 10
        signals.append(entry)
    return {"signals": signals, "source": SOURCE,
            "card": [{"id": e, "name": name, "lines": list(lines)} for e, (name, lines) in ELEMENTS.items()]}


def act(ctx, op, request):
    """op "name" {signal, elements: [symbols]} -> {signal, right, wrong, missing}."""
    key, picks = str(request.get("signal", "")), request.get("elements")
    if op != "name" or key not in IDS or not isinstance(picks, list):
        return None
    chosen = {p for p in picks if isinstance(p, str) and p in ELEMENTS}
    sending = set(SIGNALS[IDS.index(key)][1])
    if chosen == sending:
        mark_done(ctx, ID, key)
    return {"signal": key, "right": len(chosen & sending), "wrong": len(chosen - sending),
            "missing": len(sending - chosen)}
