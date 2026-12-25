"""Chronicle -- the progress figures around the puzzles: the practice ledger (every side exercise counts), the one
"things I understand" total, and (below) what is still missing and what to aim for next.

The ledger only ever grows: a solve is recorded under its own id, a repeat adds nothing, and a merge unions."""

from core import S, SETS, SET_ORDER, _counts

KINDS = ("logic", "drill", "chain", "case", "class", "pair", "dig")
KIND_WORDS = {"logic": "logic grid", "drill": "glitch hunt", "chain": "chain", "case": "case file",
              "class": "class review", "pair": "shared timeline", "dig": "dug artefact"}
NOT_UNDERSTANDING = ("dig",)          # digging collects things; it is counted, but not as something understood
MAX_LEDGER = 5000

ACTIONS = {}          # action name -> fn(req) returning whether the state changed
READERS = {}          # action name -> fn(req) returning a value put in the response under that name


def record(kind, ident):
    """Count one solve; returns True when it is new."""
    held = S["practice"].setdefault(kind, set())
    if ident in held or len(held) >= MAX_LEDGER:
        return False
    held.add(ident)
    return True


def count(kind):
    return len(S["practice"].get(kind, ()))


def understood():
    """Everything found in every set, plus every exercise solved. It never goes down (only Reset clears it)."""
    found = sum(_counts(set_id)[0] for set_id in SET_ORDER)
    for set_id, raw in S["unknown"].items():          # sets this build lacks are still understood
        if set_id not in SETS:
            found += sum(len(raw.get(k, ())) for k in ("learned", "threads", "sorted", "judged", "decided"))
    solved = sum(count(k) for k in KINDS if k not in NOT_UNDERSTANDING)
    return {"total": found + solved, "found": found, "practice": solved}


def view(cset):
    counts = {k: count(k) for k in KINDS if count(k)}
    words = ["%d %s%s" % (n, KIND_WORDS[k], "" if n == 1 else "s") for k, n in counts.items()]
    return {"understood": dict(understood(), counts=counts, words=", ".join(words))}


def saved():
    held = {k: sorted(v) for k, v in sorted(S["practice"].items()) if v}
    return {"practice": held} if held else {}


def merge(data):
    raw = data.get("practice") if isinstance(data.get("practice"), dict) else {}
    for kind in KINDS:
        ids = raw.get(kind) if isinstance(raw.get(kind), list) else []
        for ident in ids[:MAX_LEDGER]:
            if isinstance(ident, str) and 0 < len(ident) <= 80:
                record(kind, ident)
