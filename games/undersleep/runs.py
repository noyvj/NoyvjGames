"""A run is one character's days in one mode: their body, their editable plan and what happened lately."""

import people
import schedule
from blocks import BLOCKS, LOCKED_UNTIL_BOUGHT
import sim
import world
from world import S, number

MODES = ("days", "story", "shift", "jetlag", "sandbox")
HISTORY = 7
REPORT_KEYS = ("day", "stars", "score", "output", "goodwill", "energy", "mood", "rhythm", "sleep", "shift")


def person(char):
    """The cast entry for a character, with "you" shaped by the chosen preset and personal touches."""
    found = dict(people.CAST[char])
    if char == "you":
        story = S.get("story") or {}
        preset = people.PRESETS[story["anchor"] if S["mode"] == "story" and story.get("anchor") else S["preset"]]
        found.update({k: preset[k] for k in ("chronotype", "ceiling", "likes", "dislikes", "day")})
        touches = S.get("touches") or {}
        if touches.get("name"):
            found["name"] = touches["name"]
        if touches.get("look"):
            found["look"] = dict(found["look"], **touches["look"])
    return found


def name_of(char):
    return person(char)["name"]


def usual_wake(char):
    own = (S.get("touches") or {}).get("wake") if char == "you" else None
    return own if own is not None else people.wake_of(person(char)["chronotype"])


def fresh_run(char, mode):
    wake = usual_wake(char)
    body = sim.new_body(person(char)["chronotype"], wake)
    plan = people.template_plan(person(char)["day"], wake, set(BLOCKS) - set(LOCKED_UNTIL_BOUGHT))
    if mode == "jetlag":
        body["shift"] = max(-720, min(719, body["shift"] + 360))
    if mode == "shift":
        plan = [["sleep", 420, 480], ["meal", 915, 45], ["walk", 975, 30], ["hobby", 1050, 90], ["meal", 1200, 45]]
    return {"body": body, "plan": plan, "pending": None, "last": None, "history": [], "follow": []}


def key_for(mode, char):
    if mode in ("shift", "jetlag"):
        return mode
    return "%s:%s" % (mode, char)


def current(char, mode=None):
    """The run on screen, made the first time it is needed."""
    key = key_for(mode or S["mode"], char)
    found = S["runs"].get(key)
    if found is None:
        found = S["runs"][key] = fresh_run(char, mode or S["mode"])
    return found


def peek(char, mode):
    return S["runs"].get(key_for(mode, char))


BODY_RANGES = {"day": (0, 100000), "energy": (0, 100), "mood": (0, 100), "focus": (0, 100), "rhythm": (0, 100),
               "shift": (-720, 719), "streak": (0, 100000), "best_streak": (0, 100000), "scrolls": (0, 100000)}


def _load_body(data, body):
    if not isinstance(data, dict):
        return body
    for key, (low, high) in BODY_RANGES.items():
        value = number(data.get(key), low, high)
        if value is not None:
            body[key] = value
    debt = data.get("debt")
    if isinstance(debt, (int, float)) and not isinstance(debt, bool) and 0 <= debt <= sim.DEBT_CAP:
        body["debt"] = round(float(debt), 2)
    recent = data.get("recent")
    if isinstance(recent, list):
        kept = []
        for row in recent[-5:]:
            if isinstance(row, list) and len(row) == 3 and all(v is None or number(v, 0, 1439) is not None for v in row):
                kept.append(list(row))
        body["recent"] = kept
    return body


def _load_report(data):
    if not isinstance(data, dict):
        return None
    out = {}
    for key, value in data.items():
        if value is None or isinstance(value, bool) or (isinstance(value, (int, float)) and -MAX_REPORT <= value <= MAX_REPORT):
            out[key] = value
        elif key in ("lines", "meanwhile") and isinstance(value, list):
            out[key] = [v for v in value if isinstance(v, str)][:12]
        elif key in ("best", "worst") and isinstance(value, list) and len(value) == 3 and isinstance(value[0], str):
            out[key] = list(value)
    return out if "day" in out and "stars" in out else None


MAX_REPORT = 10 ** 6


def load_runs(data):
    if not isinstance(data, dict):
        return None
    runs = {}
    for key, raw in list(data.items())[:40]:
        parts = key.split(":") if isinstance(key, str) else []
        mode = parts[0] if parts else None
        if mode not in MODES or not isinstance(raw, dict):
            continue
        if mode in ("shift", "jetlag"):
            if len(parts) != 1:
                continue
            char = "you"
        else:
            if len(parts) != 2 or parts[1] not in people.CAST:
                continue
            char = parts[1]
        run = fresh_run(char, mode)
        run["body"] = _load_body(raw.get("body"), run["body"])
        if isinstance(raw.get("plan"), list):
            run["plan"] = schedule.clean_plan(raw["plan"])
        pending = raw.get("pending")
        if isinstance(pending, str) and len(pending) < 40:
            run["pending"] = pending
        run["last"] = _load_report(raw.get("last"))
        if isinstance(raw.get("history"), list):
            run["history"] = [r for r in (_load_report(x) for x in raw["history"][-HISTORY:]) if r]
        if isinstance(raw.get("follow"), list):
            run["follow"] = [list(f) for f in raw["follow"][:40]
                             if isinstance(f, list) and len(f) == 2 and number(f[0], 0, 10 ** 6) is not None and isinstance(f[1], str) and len(f[1]) < 40]
        runs[key] = run
    return runs


world.keep("mode", lambda: "days", world.one_of(MODES))
world.keep("char", lambda: "you", world.one_of(tuple(people.CAST)))
world.keep("preset", lambda: "homebody", world.one_of(tuple(people.PRESETS)))
world.keep("runs", dict, load_runs)
