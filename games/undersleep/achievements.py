"""The achievements. Every one can be earned on any difficulty, in any order, with no luck and no deadline. Things that only happen for a
moment (a nap at the right hour) are remembered as they happen in `feats`."""

import curve
import day as planner
import runs
import shop
import world
from world import S

# id, label, description, how many are needed
LIST = (
    ("lights_out", "Lights Out", "Sleep through your first night.", 1),
    ("predictable", "Predictable", "Three days in a row with Rhythm 70 or more.", 3),
    ("metronome", "Metronome", "Ten days in a row with Rhythm 70 or more.", 10),
    ("off_hours", "Wrong Sort of Bird", "Earn two stars while waking at least three hours away from your usual time.", 1),
    ("power_nap", "Power Nap", "Take a short nap right in the early afternoon dip.", 1),
    ("doomscroller", "Just One More", "Doomscroll five days in a row. We will say nothing.", 5),
    ("full_ring", "Full Ring", "Fill all 24 hours of a day.", 1),
    ("rough_day", "Still Kind", "Finish a rough day and still earn some Goodwill.", 1),
    ("jet_lagged", "Home Time", "Finish the jet lag challenge.", 1),
    ("shift_worker", "Night Owl Hours", "Finish the night shift week.", 1),
    ("home_improvement", "Home Improvement", "Buy every home upgrade.", len(shop.UPGRADES)),
    ("legacy", "Legacy", "Retire a character.", 1),
    ("event_collector", "Event Collector", "Meet 25 different small events.", 25),
    ("personal_touch", "Personal Touch", "Add your first personal touch.", 1),
    ("made_it_mine", "Made It Mine", "Name them, change their look and put out three things that matter.", 3),
    ("keepsake", "Keepsake", "Copy a keepsake card of your character.", 1),
    ("good_neighbour", "Good Neighbour", "Say yes to a plan in story mode.", 1),
    ("compromise", "Meet in the Middle", "Finish a story with its compromise ending.", 1),
    ("both_sides", "Both Sides", "Finish a story, seeing it from both people.", 1),
)
IDS = tuple(a[0] for a in LIST)

counters = {}          # id -> f() -> how many so far (for the ones that are counted, not just done)


def feat(name):
    if name not in S["feats"]:
        S["feats"].append(name)


def _best_streak():
    return max([run["body"]["best_streak"] for run in S["runs"].values()] or [0])


def _best_scroll():
    return max([run["body"]["scrolls"] for run in S["runs"].values()] or [0])


counters.update({
    "predictable": _best_streak, "metronome": _best_streak, "doomscroller": _best_scroll,
    "home_improvement": lambda: sum(1 for u in shop.UPGRADES if u in S["owned"]),
    "legacy": lambda: 1 if "legacy" in S["feats"] else 0,
    "event_collector": lambda: len(S["seen"]),
})


def have(ident, need):
    if ident in S["feats"]:
        return need
    counter = counters.get(ident)
    return min(need, counter()) if counter else 0


def earned():
    return [ident for ident, _l, _d, need in LIST if have(ident, need) >= need]


def after_run(char, run, before, day, report):
    body = run["body"]
    if report["slept"]:
        feat("lights_out")
    if body["streak"] >= 3:
        feat("predictable")
    if body["streak"] >= 10:
        feat("metronome")
    if body["scrolls"] >= 5:
        feat("doomscroller")
    if report["power_nap"]:
        feat("power_nap")
    if report["full_ring"]:
        feat("full_ring")
    if report["rough"] and report["goodwill"] > 0:
        feat("rough_day")
    if report["stars"] >= 2 and report.get("wake") is not None and curve.gap(report["wake"], runs.usual_wake(char)) >= 180:
        feat("off_hours")


def view_part(view, char, run):
    rows = []
    for ident, label, description, need in LIST:
        count = have(ident, need)
        rows.append({"id": ident, "label": label, "description": description, "have": count, "need": need, "earned": count >= need})
    done = sum(1 for r in rows if r["earned"])
    view["achievements"] = rows
    view["achievements_summary"] = {"done": done, "total": len(rows), "text": "%d of %d earned." % (done, len(rows))}
    open_rows = [r for r in rows if not r["earned"]]
    open_rows.sort(key=lambda r: (-r["have"] / float(r["need"]), IDS.index(r["id"])))
    view["goals"] = [{"label": r["label"], "text": r["description"], "have": r["have"], "need": r["need"]} for r in open_rows[:3]]


world.keep("feats", list, world.id_list(IDS))
planner.after_run.append(after_run)
shop.retired.append(lambda: feat("legacy"))
