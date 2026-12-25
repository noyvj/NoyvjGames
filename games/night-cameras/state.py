"""Night Cameras -- what is saved, and loading it with every field checked. Only what differs from a fresh game is written, so a fresh game saves as {}."""

import achievements
import cases
import notebook
from world import FRAMES

SCHEMA = 1
MAX_NUMBER = 10 ** 9


def blank_work():
    return {"marks": {}, "wrongs": 0, "cams": [], "rungs": 0, "done": False}


def whole(value, low=0, high=MAX_NUMBER, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def to_dict(game):
    data = {}
    if game.current != cases.ORDER[0]:
        data["current"] = game.current
    if game.cam:
        data["cam"] = game.cam
    if game.frame != 1:
        data["frame"] = game.frame
    work = {}
    for case_id, entry in game.work.items():
        kept = {k: v for k, v in entry.items() if v != blank_work()[k]}
        if kept:
            work[case_id] = {k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v) for k, v in kept.items()}
    if work:
        data["work"] = work
    if game.best:
        data["best"] = {k: dict(v) for k, v in game.best.items()}
    if game.looks:
        data["looks"] = game.looks
    if game.opinion:
        data["opinion"] = True
    earned = achievements.earned(achievements.facts(game.best, game.opinion))
    if earned:
        data["achievements_earned"] = earned       # written for the hub's dashboard, never read back
    if data:
        data["schema"] = SCHEMA
    return data


def load_work(case_id, raw):
    case = cases.get(case_id)
    entry = blank_work()
    marks = raw.get("marks")
    if isinstance(marks, dict):
        for text, mark in marks.items():
            if notebook.parse(case, text) and whole(mark, 1, 3):
                entry["marks"][text] = mark
    entry["wrongs"] = whole(raw.get("wrongs"), 0, default=0)
    cams = raw.get("cams")
    if isinstance(cams, (list, tuple)):
        entry["cams"] = sorted({n for n in cams if whole(n, 1, 8)})
    entry["rungs"] = whole(raw.get("rungs"), 0, 3, default=0)
    entry["done"] = raw.get("done") is True
    return entry


def load(game, data):
    """Take a saved dict into a fresh game, checking every field on its own."""
    data = data if isinstance(data, dict) else {}

    def table(key):
        value = data.get(key)
        return value if isinstance(value, dict) else {}

    for case_id, raw in table("best").items():
        if case_id in cases.BY_ID and isinstance(raw, dict) and whole(raw.get("grade"), 0, 2) is not None:
            game.best[case_id] = {"grade": raw["grade"], "few": raw.get("few") is True}
    for case_id, raw in table("work").items():
        if case_id in cases.BY_ID and isinstance(raw, dict):
            entry = load_work(case_id, raw)
            if entry["done"] and case_id not in game.best:
                entry["done"] = False
            if entry != blank_work():
                game.work[case_id] = entry
    current = data.get("current")
    if isinstance(current, str) and current in cases.BY_ID:
        game.current = current
    game.cam = whole(data.get("cam"), 1, 8, default=0)
    game.frame = whole(data.get("frame"), 1, FRAMES, default=1)
    game.looks = whole(data.get("looks"), 0, default=0)
    game.opinion = data.get("opinion") is True
