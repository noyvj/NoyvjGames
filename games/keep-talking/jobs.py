"""Tern Locker -- the 36 jobs (six chapters of six) and the Endless jobs. A job is a list of modules; every module is a pure function of its seed, so two people
on two devices who open the same job code see the two halves of the same puzzle. No clock, no random source, no network."""

import seed

import kind_cross
import kind_dials
import kind_keys
import kind_lamps
import kind_lines

KINDS = {k.KIND: k for k in (kind_lines, kind_keys, kind_dials, kind_lamps, kind_cross)}
VERSION = "keep-talking-v1"
CHAPTERS = (
    ("The Quay Gate", "Tie Lines: the sealed hatch at the quay is held shut by a tangle of mooring lines.", ("lines", "lines")),
    ("The Stamp Room", "Stamp Keys join in: the old clerk locked the next door with stamps.", ("lines", "keys", "keys")),
    ("The Pressure Hall", "Pressure Dials: the hall beyond is still holding its air.", ("keys", "lines", "dials")),
    ("The Lamp Gallery", "Signal Lamps blink a code over the gallery door.", ("lamps", "dials", "keys", "lines")),
    ("The Flooded Floor", "Plate Crossing: the floor is under water and not every plate will hold.", ("cross", "lamps", "lines", "keys")),
    ("The Tern Locker", "Everything together, the last six doors.", ("lines", "keys", "dials", "lamps", "cross")),
)
TITLES = (
    ("First Knot", "Loose End", "Harbour Hitch", "Two Bowlines", "Slack Water", "The Gatepost"),
    ("Clerk's Desk", "Inked Thumb", "Lost Ledger", "Wax and Brass", "Return to Sender", "Closing Stamp"),
    ("Low Hiss", "Riveted Door", "Quarter Turn", "Needle Work", "Held Breath", "The Relief Valve"),
    ("Night Watch", "Shuttered Eye", "Long Short Long", "The Keeper's Book", "Dim Corner", "Last Lantern"),
    ("Wet Boots", "Third Plate", "Ripples", "The Long Way Round", "Ankle Deep", "Dry Sill"),
    ("Outer Seal", "Inner Seal", "The Keeper's Lock", "Cold Iron", "Almost There", "The Tern's Door"),
)
ORDER = tuple("c%dj%d" % (c + 1, j + 1) for c in range(6) for j in range(6))
TOTAL = len(ORDER)
ENDLESS_MODULES = 3
_CACHE = {}


def normal_code(text):
    """A five-character Endless code in canonical form, or ""."""
    if not isinstance(text, str):
        return ""
    code = text.strip().upper()
    return code if len(code) == seed.CODE_LEN and all(ch in seed.ALPHABET for ch in code) else ""


def code_number(n):
    """The n-th Endless code this device deals (deterministic, no clock or random source)."""
    r = seed.Rng("%s|deal|%d" % (VERSION, n))
    return "".join(seed.ALPHABET[r.below(len(seed.ALPHABET))] for _ in range(seed.CODE_LEN))


def valid_id(job_id):
    if not isinstance(job_id, str):
        return False
    if job_id.startswith("e:"):
        return normal_code(job_id[2:]) == job_id[2:]
    return job_id in ORDER


def chapter_of(job_id):
    return int(job_id[1]) - 1


def title(job_id):
    if job_id.startswith("e:"):
        return "Endless job %s" % job_id[2:]
    return TITLES[chapter_of(job_id)][int(job_id[3]) - 1]


def kinds_of(job_id):
    if job_id.startswith("e:"):
        r = seed.Rng("%s|kinds|%s" % (VERSION, job_id[2:]))
        return tuple(r.sample(sorted(KINDS), ENDLESS_MODULES))
    kinds = CHAPTERS[chapter_of(job_id)][2]
    turn = (int(job_id[3]) - 1) % len(kinds)          # the same kinds in a different order from job to job
    return kinds[turn:] + kinds[:turn]


def modules(job_id):
    """The job's modules (generator output, answers included); remembered."""
    found = _CACHE.get(job_id)
    if found is None:
        if len(_CACHE) > 60:
            _CACHE.clear()
        found = _CACHE[job_id] = [KINDS[k].generate(seed.Rng("%s|%s|%d" % (VERSION, job_id, i))) for i, k in enumerate(kinds_of(job_id))]
    return found


def code_of(job_id):
    """The short code a player can read aloud: "C3J2", or the five Endless characters."""
    return job_id[2:] if job_id.startswith("e:") else job_id.upper()
