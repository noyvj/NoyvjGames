"""Planning a day and living it. `fixed_sources` and `bonus_sources` let later features add blocks (shifts, invitations) and bonuses
without this file knowing about them; `before_run` may set a question that must be answered first; `after_run` hooks see the result."""

import curve
import debrief
import people
import world
import runs
import schedule
import sim
from blocks import BLOCKS, LOCKED_UNTIL_BOUGHT, STEP, clock
from world import S, number

fixed_sources = []          # f(char, run) -> [(kind, start, length, note)]
bonus_sources = []          # f(char, run) -> {name: amount, "likes": tuple}
before_run = []             # f(char, run) -> question id or None
after_run = []              # f(char, run, before_body, day, report)
allowed_sources = []        # f() -> set of kinds the player may place


def active():
    """(character id, run) on screen. Story mode swaps this for the day's character."""
    char = S["char"]
    if S["mode"] in ("shift", "jetlag"):
        char = "you"
    for source in char_sources:
        char = source(char)
    return char, runs.current(char)


char_sources = []
LIVED = []                  # the day finished by the request being answered: (character, report). Never saved.


def _load_plan(data):
    return schedule.clean_plan(data) if isinstance(data, list) else None


world.keep("my_plan", list, _load_plan)


def allowed():
    kinds = set(BLOCKS) - set(LOCKED_UNTIL_BOUGHT)
    for source in allowed_sources:
        kinds |= source()
    return kinds


def fixed(char, run):
    out, taken = [], set()
    for source in fixed_sources:
        for kind, start, length, note in source(char, run):
            block = [kind, start, length]
            if not schedule.cells(block) & taken:
                taken |= schedule.cells(block)
                out.append((kind, start, length, note))
    return out


def lived_day(char, run):
    return schedule.compose(run["plan"], fixed(char, run))


def bonuses(char, run):
    person = runs.person(char)
    total = {"ceiling": person["ceiling"], "likes": tuple(person["likes"]), "dislikes": tuple(person["dislikes"])}
    for source in bonus_sources:
        for key, value in source(char, run).items():
            total[key] = total[key] + value if key in total else value
    return total


def _busy(run):
    return run["pending"] is not None


def _refuse(text):
    return False, text


LOCKED = "That block is locked. Unlock it from its menu first."


def _block_index(run, req):
    return number(req.get("i"), 0, len(run["plan"]) - 1)


def _try(run, block, skip=None):
    if schedule.valid_block(block) is None:
        return "That block cannot be that long."
    other = schedule.clash(run["plan"], block, skip)
    if other:
        return "That would sit on top of %s at %s." % (BLOCKS[other[0]]["label"], clock(other[1]))
    return None


def add(req):
    char, run = active()
    kind = req.get("kind")
    if _busy(run):
        return _refuse("Answer the question first.")
    if kind not in BLOCKS or kind not in allowed():
        return _refuse("That is not something you can plan yet.")
    if len(run["plan"]) >= schedule.MAX_BLOCKS:
        return _refuse("The day is full. Remove a block first.")
    length = number(req.get("length"), STEP, 720, BLOCKS[kind]["default"])
    start = number(req.get("start"), 0, 1439)
    taken = [f[:3] for f in fixed(char, run)]
    if start is None:
        wake = schedule.main_sleep(run["plan"])
        after = (wake[1] + wake[2]) % 1440 if wake else 420
        start = schedule.free_start(run["plan"] + taken, length, after)
        if start is None:
            return _refuse("There is no gap that long today.")
    block = [kind, schedule.snap(start), length]
    problem = _try(run, block) or (schedule.clash(taken, block) and "That time is already taken by a fixed block.")
    if problem:
        return _refuse(problem)
    run["plan"].append(block)
    return "%s added at %s." % (BLOCKS[kind]["label"], clock(block[1]))


def _change(req, start_by=0, length_by=0, start_to=None):
    char, run = active()
    i = _block_index(run, req)
    if _busy(run) or i is None:
        return _refuse("That block is not there to move.")
    kind, start, length = run["plan"][i]
    if runs.pinned(run, run["plan"][i]):
        return _refuse(LOCKED)
    start = schedule.snap(start_to) if start_to is not None else (start + start_by) % 1440
    block = [kind, start, length + length_by]
    problem = _try(run, block, i)
    if not problem and schedule.clash([f[:3] for f in fixed(char, run)], block):
        problem = "That time is already taken by a fixed block."
    if problem:
        return _refuse(problem)
    run["plan"][i] = block
    return "%s: %s to %s." % (BLOCKS[kind]["label"], clock(start), clock(start + block[2]))


def move(req):
    start = number(req.get("start"), 0, 1439)
    return _change(req, start_to=start) if start is not None else _refuse("No time was given.")


def nudge(req):
    return _change(req, start_by=STEP * (number(req.get("by"), -96, 96, 0)))


def resize(req):
    return _change(req, length_by=STEP * (number(req.get("by"), -48, 48, 0)))


def remove(req):
    _char, run = active()
    i = _block_index(run, req)
    if _busy(run) or i is None:
        return _refuse("That block is not there to remove.")
    if runs.pinned(run, run["plan"][i]):
        return _refuse(LOCKED)
    kind = run["plan"].pop(i)[0]
    return "%s removed." % BLOCKS[kind]["label"]


def clear_plan(_req):
    _char, run = active()
    if _busy(run):
        return _refuse("Answer the question first.")
    run["plan"] = [b for b in run["plan"] if runs.pinned(run, b)]
    return "Cleared, except the locked blocks." if run["plan"] else "The ring is empty. Plenty of room."


def _keep_locked(run, plan):
    """A starting day replaces everything except the locked blocks, and only adds what fits around them."""
    kept = [b for b in run["plan"] if runs.pinned(run, b)]
    for block in plan:
        if len(kept) < schedule.MAX_BLOCKS and not schedule.clash(kept, block):
            kept.append(block)
    return kept


def template(req):
    char, run = active()
    name = req.get("id")
    if _busy(run):
        return _refuse("Answer the question first.")
    if name == "mine":
        if not S["my_plan"]:
            return _refuse("You have not saved a day of your own yet.")
        run["plan"] = _keep_locked(run, [list(b) for b in S["my_plan"] if b[0] in allowed()])
        return "Your saved day is on the ring."
    if name not in people.TEMPLATES:
        return _refuse("That starting day does not exist.")
    wake = (curve.REFERENCE_WAKE + run["body"]["shift"]) % 1440 // STEP * STEP
    run["plan"] = _keep_locked(run, people.template_plan(name, wake, allowed()))
    return "%s, fitted around your clock." % people.TEMPLATES[name][0]


def save_template(_req):
    _char, run = active()
    if not run["plan"]:
        return _refuse("There is nothing on the ring to save.")
    S["my_plan"] = [list(b) for b in run["plan"]]
    return "Saved as your own day."


def run_day(_req):
    char, run = active()
    if _busy(run):
        return _refuse("Answer the question first.")
    if S["mode"] == "story" and not S["story"]["anchor"]:
        return _refuse("Choose who you are to begin the story.")
    if not lived_day(char, run)[0]:
        return _refuse("Put at least one block on the ring first.")
    for hook in before_run:
        question = hook(char, run)
        if question == "story":
            return _refuse("The story is waiting for your answer first.")
        if question:
            run["pending"] = question
            return "Something came up."
    return finish(char, run)


def finish(char, run, nudge_by=None, extra_lines=()):
    day = lived_day(char, run)[0]
    before = run["body"]
    level = S.get("level_now", "normal")
    body, report = sim.simulate(before, day, bonuses(char, run), level, nudge_by)
    run["body"] = body
    report["lines"] = list(extra_lines) + debrief.lines(runs.name_of(char), report)
    for hook in after_run:
        hook(char, run, before, day, report)
    run["pending"] = None
    LIVED[:] = [(char, report)]
    run["history"] = (run["history"] + [{k: report[k] for k in runs.REPORT_KEYS}])[-runs.HISTORY:]
    return "Day %d done: %d of 3 stars." % (report["day"], report["stars"])


def preset(req):
    name = req.get("id")
    if name not in people.PRESETS:
        return _refuse("That is not one of the starting presets.")
    S["preset"] = name
    wake = runs.usual_wake("you")
    for key, run in S["runs"].items():
        if key.endswith(":you") and run["body"]["day"] == 0:
            S["runs"][key] = runs.fresh_run("you", key.split(":")[0])
    return "%s it is. The clock starts near %s." % (people.PRESETS[name]["label"], clock(wake))


def set_character(req):
    name = req.get("id")
    if name not in people.CAST:
        return _refuse("There is nobody by that name.")
    if S["mode"] not in ("days", "sandbox"):
        return _refuse("Characters are switched from ordinary days or the sandbox.")
    S["char"] = name
    return "Now spending the day with %s." % runs.name_of(name)


ACTIONS = {"set_character": set_character, "preset": preset, "add": add, "move": move, "nudge": nudge, "resize": resize, "remove": remove, "clear_plan": clear_plan,
           "template": template, "save_template": save_template, "run": run_day}
