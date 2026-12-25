"""Lexis side room -- the machine world (R4-PX-1): a language that is a tiny machine's instruction set.

Eight signs, eight instructions. The machine keeps two numbers (the store and the spare, both starting at 0)
and can show the store on its strip. Watch the recorded runs, try signs of your own, then write programs that
make the strip read what each job wants. tests/test_room_machine.py proves that only one assignment of the
eight instructions to the eight signs produces all the recorded runs.
"""

from roomkit import clean_done, done_ids, mark_done, merge_done

ID, TITLE, NEEDS = "machine", "Machine world", "pulse"
BLURB = "A world whose words are instructions. Work out what each sign does, then write programs in it."

OPS = ("up", "double", "down", "swap", "add", "show", "copy", "again")
MEANINGS = {"up": "adds 1 to the store", "double": "doubles the store", "down": "takes 1 from the store",
            "swap": "exchanges the store and the spare", "add": "adds the spare to the store",
            "show": "shows the store on the strip", "copy": "copies the store into the spare",
            "again": "if the spare is above 0, takes 1 from it and goes back two signs"}
# Which instruction each of the eight signs stands for (never sent to the page until every job is done).
CODE = ("show", "double", "again", "up", "copy", "swap", "add", "down")
SHAPES = (
    "M5 19 L12 5 L19 19", "M6 6 L18 18 M18 6 L6 18", "M12 4 L12 20 M5 8 L19 8", "M5 12 C5 3 19 3 19 12 L12 20",
    "M4 6 L20 6 L4 18 L20 18", "M7 4 L7 20 M17 4 L17 20 M7 12 L17 12", "M12 4 L20 18 L4 18 Z M12 10 L12 15",
    "M4 12 L20 12 M14 6 L20 12 L14 18",
)
MAX_PROGRAM, MAX_STEPS, TOP = 16, 400, 999


def run(program, code=CODE):
    """(strip, store, spare, stopped_early) after running a list of sign indices."""
    store = spare = at = steps = 0
    strip = []
    while at < len(program):
        steps += 1
        if steps > MAX_STEPS or len(strip) > 20:
            return strip[:20], store, spare, True
        op = code[program[at]]
        at += 1
        if op == "up":
            store = min(store + 1, TOP)
        elif op == "double":
            store = min(store * 2, TOP)
        elif op == "down":
            store = max(store - 1, 0)
        elif op == "swap":
            store, spare = spare, store
        elif op == "add":
            store = min(store + spare, TOP)
        elif op == "show":
            strip.append(store)
        elif op == "copy":
            spare = store
        elif spare > 0:                     # "again": back to the sign two before this one
            spare -= 1
            at = max(at - 3, 0)
    return strip, store, spare, False


def _signs(*names):
    return tuple(CODE.index(n) for n in names)


# Recorded runs, written by meaning here and sent to the page as signs.
EXAMPLES = (
    _signs("up", "show", "up", "show"),
    _signs("up", "up", "double", "show", "down", "show"),
    _signs("up", "up", "up", "copy", "up", "swap", "show", "swap", "show"),
    _signs("up", "up", "copy", "double", "add", "show"),
    _signs("up", "up", "up", "copy", "show", "down", "again"),
)
# (what the job asks, the strip wanted, most signs allowed, a program that does it)
JOBS = (
    ("Show 3.", (3,), 4, _signs("up", "up", "up", "show")),
    ("Show 8 in no more than five signs.", (8,), 5, _signs("up", "double", "double", "double", "show")),
    ("Show 1, then 2, then 4.", (1, 2, 4), 6, _signs("up", "show", "double", "show", "double", "show")),
    ("Show 9 in no more than six signs.", (9,), 6, _signs("up", "double", "double", "double", "up", "show")),
    ("Show 5, then 5 again, then 10.", (5, 5, 10), 10,
     _signs("up", "double", "double", "up", "show", "show", "double", "show")),
    ("Count down on the strip: 5, 4, 3, 2, 1, 0. Eight signs or fewer.", (5, 4, 3, 2, 1, 0), 8,
     _signs("up", "double", "double", "up", "copy", "show", "down", "again")),
)
IDS = tuple("job%d" % (i + 1) for i in range(len(JOBS)))


def clean(raw):
    return clean_done(raw, IDS)


merge = merge_done


def progress(ctx):
    return len(done_ids(ctx, ID)), len(JOBS)


def view(ctx):
    done = done_ids(ctx, ID)
    records = []
    for program in EXAMPLES:
        strip, store, spare, _early = run(program)
        records.append({"program": list(program), "strip": strip, "store": store, "spare": spare})
    out = {"shapes": list(SHAPES), "records": records, "max": MAX_PROGRAM,
           "jobs": [{"id": key, "text": text, "want": list(want), "limit": limit, "done": key in done}
                    for key, (text, want, limit, _ref) in zip(IDS, JOBS)]}
    if len(done) == len(JOBS):
        out["meanings"] = [MEANINGS[op] for op in CODE]
    return out


def act(ctx, op, request):
    """op "run" {program: [sign indices], job?} -> {strip, store, spare, early, job, met}."""
    program = request.get("program")
    if op != "run" or not isinstance(program, list) or len(program) > MAX_PROGRAM:
        return None
    if any(type(i) is not int or not 0 <= i < len(CODE) for i in program):
        return None
    strip, store, spare, early = run(program)
    key, met = str(request.get("job", "")), False
    if key in IDS:
        _text, want, limit, _ref = JOBS[IDS.index(key)]
        met = tuple(strip) == want and len(program) <= limit and not early
        if met:
            mark_done(ctx, ID, key)
    return {"strip": strip, "store": store, "spare": spare, "early": early, "job": key, "met": met,
            "program": list(program)}
