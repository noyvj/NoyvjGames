#!/usr/bin/env python3
"""Developer tool (never loaded by the page): look for patterns shorter than a tape's reference, so par stays honest and no tape can be cleared by
something that skips its lesson by accident.

    /usr/bin/python3 games/pattern-match/tools/shortest.py [tape-id ...]

It tries (a) every reference with a few characters cut or swapped, and (b) every short string of up to MAX_TOKENS tokens made from the tape's own
characters and the common marks. A hit is printed; the fix is a new drop line or a shorter reference."""

import itertools
import re
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import check      # noqa: E402
import tapes      # noqa: E402

MAX_TOKENS = 4
MAX_TRIES = 600000
MARKS = [".", "^", "$", r"\b", r"\d", r"\w", r"\s", "+", "*", "?", "|", r"\.", r"\["]
SWAPS = [".", r"\d", r"\w", r"\s", "+", "*", ""]


def passes(pattern, tape):
    """A fast check with Python's engine (the matcher agrees with it on the subset), confirmed by the game's own judge."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            compiled = re.compile(pattern)
    except (re.error, OverflowError):
        return False
    for hidden in (False, True):
        for text, keep, want in check.lines_of(tape, hidden):
            found = compiled.search(text)
            if (found is not None) != keep:
                return False
            if keep and tape["labels"] and list(found.groups()[:len(want)]) != list(want):
                return False
    return check.clears(pattern, tape)


def cuts(ref):
    for size in range(1, len(ref)):
        for start in range(len(ref) - size + 1):
            for swap in SWAPS:
                candidate = ref[:start] + swap + ref[start + size:]
                if len(candidate) < len(ref):
                    yield candidate


def tokens(tape):
    seen = []
    for text, keep, _want in check.lines_of(tape):
        if keep:
            seen += [re.escape(c) if c != " " else " " for c in text if c not in seen]
    return sorted(set(seen)) + MARKS


def minimise(pattern, tape):
    """Keep cutting characters while the tape still clears; what is left is stored as the tape's "short" pattern."""
    while True:
        found = [c for c in cuts(pattern) if passes(c, tape)]
        if not found:
            return pattern
        pattern = min(found, key=lambda c: (len(c), c))


def shorter(tape):
    par = tapes.par(tape)
    found = minimise(tapes.short_of(tape), tape)
    if len(found) < par:
        return found
    bag = tokens(tape)
    tried = 0
    best = None
    for count in range(1, MAX_TOKENS + 1):
        if len(bag) ** count > MAX_TRIES:
            break
        for combo in itertools.product(bag, repeat=count):
            candidate = "".join(combo)
            if len(candidate) >= (len(best) if best else par):
                continue
            tried += 1
            if passes(candidate, tape):
                best = candidate
    return best


if __name__ == "__main__":
    for tape_id in sys.argv[1:] or tapes.ORDER:
        tape = tapes.BY_ID[tape_id]
        hit = shorter(tape)
        if not passes(tape["ref"], tape):
            print(tape_id, "REFERENCE FAILS", tape["ref"])
        if hit is not None:
            print(tape_id, "ref", repr(tape["ref"]), "beaten by", repr(hit))
        passing = [w for w in tape["wrong"] if passes(w, tape)]
        if passing:
            print(tape_id, "WRONG PASSES", passing)
