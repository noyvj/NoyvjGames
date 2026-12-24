"""Ways to play: ordinary days, a free sandbox and two challenges. A challenge can always be restarted and never fails."""

import achievements
import curve
import day as planner
import runs
import shop
import world
from world import S

# id, name, what it is
MODES = (
    ("days", "Ordinary days", "The main game: earn, make a home, meet small things."),
    ("story", "Story", "Choose who you are. Four short threads tie the cast together; most days are yours."),
    ("sandbox", "Sandbox", "Every block, no money, no jobs. Try anything."),
    ("shift", "Night shift week", "Seven days of 22:00 to 06:00 work. Find sleep around it."),
    ("jetlag", "Jet lag", "You land six hours out of step. Keep your usual times until the clock comes home."),
)
NAMES = dict((m[0], m[1]) for m in MODES)
SHIFT_DAYS = 7
HOME_WITHIN = 45


def home_shift(char):
    return curve.signed_gap(runs.usual_wake(char), curve.REFERENCE_WAKE)


def fixed(char, run):
    return [("work", 1320, 480, "Night shift")] if S["mode"] == "shift" else []


def after_run(char, run, before, day, report):
    if S["mode"] == "shift" and run["body"]["day"] >= SHIFT_DAYS:
        achievements.feat("shift_worker")
    if S["mode"] == "jetlag" and abs(curve.signed_gap(run["body"]["shift"], home_shift(char))) <= HOME_WITHIN:
        achievements.feat("jet_lagged")


def progress(run, char):
    if S["mode"] == "shift":
        done = min(run["body"]["day"], SHIFT_DAYS)
        return "Night %d of %d done.%s" % (done, SHIFT_DAYS, " The week is complete." if done >= SHIFT_DAYS else "")
    if S["mode"] == "jetlag":
        away = abs(curve.signed_gap(run["body"]["shift"], home_shift(char)))
        if away <= HOME_WITHIN:
            return "The clock is home."
        return "The clock is %d minutes from home. Wake at your usual time each day." % away
    return ""


def set_mode(req):
    name = req.get("id")
    if name not in NAMES:
        return False, "That is not a way to play."
    S["mode"] = name
    planner.active()
    return "%s." % NAMES[name]


def restart(_req):
    if S["mode"] not in ("shift", "jetlag", "sandbox"):
        return False, "Only a challenge or the sandbox can be started again here."
    char, _run = planner.active()
    S["runs"][runs.key_for(S["mode"], char)] = runs.fresh_run(char, S["mode"])
    return "%s started again." % NAMES[S["mode"]]


def view_part(view, char, run):
    view["modes"] = [{"id": i, "name": n, "about": a, "on": S["mode"] == i} for i, n, a in MODES]
    view["challenge"] = progress(run, char)
    view["can_restart"] = S["mode"] in ("shift", "jetlag", "sandbox")


planner.fixed_sources.append(fixed)
planner.after_run.append(after_run)
ACTIONS = {"set_mode": set_mode, "restart": restart}
