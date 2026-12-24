"""Story mode: you pick who you are, and short threads tie the cast together. Which day comes next is fixed by what has been lived, never by
chance. Most days are yours; now and then you spend one as somebody else."""

import achievements
import day as planner
import events
import people
import runs
import world
from threads_1 import THREAD_BIG_NIGHT, THREAD_JACKET
from threads_2 import THREAD_CANCEL, THREAD_SEEDLING
from world import S, number

THREADS = (THREAD_BIG_NIGHT, THREAD_JACKET, THREAD_SEEDLING, THREAD_CANCEL)
BY_ID = {t["id"]: t for t in THREADS}
ORDER = tuple((t["id"], i) for i in range(4) for t in THREADS)      # one beat of each thread in turn
ROLE_CHAR = {"planner": "juno", "homebody": "teddy", "night": "bram", "early": "ines", "neighbour": "mags"}
ANCHOR_ROLE = {"homebody": "homebody", "planner": "planner", "owl": "night"}
OWN_DAYS = 2          # days of your own between two days spent as somebody else


def fresh():
    return {"anchor": "", "done": 0, "chosen": {}, "bonds": {}, "fixed": {}, "gap": OWN_DAYS, "endings": {}, "seen": [], "meanwhile": []}


def anchor():
    return S["story"]["anchor"]


def char_of(role):
    return "you" if anchor() and ANCHOR_ROLE[anchor()] == role else ROLE_CHAR[role]


def key_of(thread, index):
    return "%s:%d" % (thread, index)


def todays_beat():
    """(thread, index) for the day on screen, or None for an ordinary day of your own."""
    story = S["story"]
    if not story["anchor"] or story["done"] >= len(ORDER):
        return None
    thread, index = ORDER[story["done"]]
    if story["gap"] < OWN_DAYS and char_of(BY_ID[thread]["beats"][index]["role"]) != "you":
        return None
    return thread, index


def todays_char(char):
    if S["mode"] != "story":
        return char
    beat = todays_beat()
    return "you" if beat is None else char_of(BY_ID[beat[0]]["beats"][beat[1]]["role"])


def names():
    return {role: runs.name_of(char_of(role)) for role in ROLE_CHAR}


def fill(text):
    return text.format(**names())


def open_question():
    """The beat waiting for an answer, or None."""
    beat = todays_beat()
    return beat if beat and key_of(*beat) not in S["story"]["chosen"] else None


def fixed(char, run):
    if S["mode"] != "story":
        return []
    return [(k, s, n, fill(note)) for k, s, n, note in S["story"]["fixed"].get(char, [])]


def before_run(char, run):
    if S["mode"] != "story":
        return None
    return "story" if open_question() else None


def question(char):
    beat = open_question()
    if not beat:
        return None
    thread = BY_ID[beat[0]]
    data = thread["beats"][beat[1]]
    text = data["text"]
    for (index, choice), variant in data.get("variants", {}).items():
        if S["story"]["chosen"].get(key_of(beat[0], index)) == choice:
            text = variant
    return {"id": key_of(*beat), "title": "%s: %s" % (thread["title"], data["title"]), "text": fill(text),
            "choices": [fill(c["label"]) for c in data["choices"]], "action": "story_choose"}


def bond_key(a, b):
    return "|".join(sorted((char_of(a), char_of(b))))


def choose(req):
    if S["mode"] != "story":
        return False, "That belongs to story mode."
    beat = open_question()
    if not beat:
        return False, "There is nothing to answer."
    choices = BY_ID[beat[0]]["beats"][beat[1]]["choices"]
    index = number(req.get("i"), 0, len(choices) - 1)
    if index is None:
        return False, "Pick one of the answers."
    story = S["story"]
    choice = choices[index]
    story["chosen"][key_of(*beat)] = index
    if "bond" in choice:
        a, b, change = choice["bond"]
        story["bonds"][bond_key(a, b)] = max(-10, min(20, story["bonds"].get(bond_key(a, b), 0) + change))
    if "block" in choice:
        role, kind, start, length, note = choice["block"]
        story["fixed"][char_of(role)] = [[kind, start, length, note]]
    if "ripple" in choice:
        role, energy, mood = choice["ripple"]
        body = runs.current(char_of(role), "story")["body"]
        body["energy"] = max(5, min(100, body["energy"] + energy))
        body["mood"] = max(5, min(100, body["mood"] + mood))
    if choice.get("accept") and BY_ID[beat[0]]["roles"][0] == "planner" and anchor() != "planner":
        achievements.feat("good_neighbour")
    story["meanwhile"] = [fill(choice["after"])] + ([fill(choice["meanwhile"])] if "meanwhile" in choice else [])
    return "Answered. Now plan the day."


def after_run(char, run, before, day, report):
    if S["mode"] != "story" or not anchor():
        return
    story = S["story"]
    story["fixed"].pop(char, None)
    beat = todays_beat()
    if beat and key_of(*beat) in story["chosen"]:
        thread = BY_ID[beat[0]]
        choice = thread["beats"][beat[1]]["choices"][story["chosen"][key_of(*beat)]]
        report["meanwhile"] = list(story["meanwhile"])
        story["meanwhile"] = []
        if "ending" in choice:
            name = choice["ending"]
            story["endings"][beat[0]] = name
            tag = "%s:%s" % (beat[0], name)
            if tag not in story["seen"]:
                story["seen"].append(tag)
            report["meanwhile"].append("The story of %s ends: %s." % (thread["title"], thread["endings"][name]))
            achievements.feat("both_sides")
            if name == "compromise":
                achievements.feat("compromise")
        story["done"] += 1
    story["gap"] = 0 if char != "you" else min(OWN_DAYS, story["gap"] + 1)


def begin(req):
    preset = req.get("anchor")
    if preset not in ANCHOR_ROLE:
        return False, "Pick who you are first."
    seen = S["story"]["seen"]
    for key in [k for k in S["runs"] if k.startswith("story:")]:
        del S["runs"][key]
    S["story"] = fresh()
    S["story"]["anchor"] = preset
    S["story"]["seen"] = seen
    S["mode"] = "story"
    return "The story begins. You are the %s." % people.PRESETS[preset]["label"].lower()


def view_part(view, char, run):
    story = S["story"]
    if S["mode"] != "story":
        view["story"] = None
        return
    if anchor():
        view["pending"] = question(char) or view["pending"]
    threads = []
    for thread in THREADS:
        done = sum(1 for tid, _i in ORDER[:story["done"]] if tid == thread["id"])
        seen = [{"name": label, "seen": "%s:%s" % (thread["id"], key) in story["seen"]} for key, label in thread["endings"].items()]
        threads.append({"title": thread["title"], "beats": done, "of": len(thread["beats"]), "endings": seen,
                        "now": thread["endings"].get(story["endings"].get(thread["id"], ""), "")})
    bonds = []
    for key, value in sorted(story["bonds"].items()):
        a, b = key.split("|")
        word = "close" if value >= 6 else "friendly" if value >= 2 else "getting acquainted" if value >= 0 else "a bit distant"
        bonds.append("%s and %s: %s (%d)" % (runs.name_of(a), runs.name_of(b), word, value))
    yours = char == "you"
    view["story"] = {
        "anchor": anchor(), "threads": threads, "bonds": bonds, "over": bool(anchor()) and story["done"] >= len(ORDER),
        "whose": ("Your day" if yours else "A day in %s's shoes" % runs.name_of(char)) if anchor() else "",
        "presets": [{"id": k, "label": v["label"], "blurb": v["blurb"]} for k, v in people.PRESETS.items()],
    }


def _load(data):
    if not isinstance(data, dict):
        return None
    story = fresh()
    if data.get("anchor") in ANCHOR_ROLE:
        story["anchor"] = data["anchor"]
    story["done"] = number(data.get("done"), 0, len(ORDER), 0)
    story["gap"] = number(data.get("gap"), 0, OWN_DAYS, OWN_DAYS)
    chosen = data.get("chosen")
    if isinstance(chosen, dict):
        for key, value in chosen.items():
            parts = str(key).split(":")
            if len(parts) == 2 and parts[0] in BY_ID and parts[1] in "0123" and parts[1]:
                choices = BY_ID[parts[0]]["beats"][int(parts[1])]["choices"]
                if number(value, 0, len(choices) - 1) is not None:
                    story["chosen"][key] = value
    if isinstance(data.get("bonds"), dict):
        for key, value in data["bonds"].items():
            pair = str(key).split("|")
            if len(pair) == 2 and all(p in people.CAST for p in pair) and number(value, -10, 20) is not None:
                story["bonds"][key] = value
    if isinstance(data.get("fixed"), dict):
        for char, rows in data["fixed"].items():
            if char in people.CAST and isinstance(rows, list):
                kept = [list(r) for r in rows[:3] if isinstance(r, list) and len(r) == 4 and isinstance(r[3], str) and len(r[3]) < 80
                        and planner.schedule.valid_block(r[:3])]
                if kept:
                    story["fixed"][char] = kept
    endings = data.get("endings")
    if isinstance(endings, dict):
        story["endings"] = {t: e for t, e in endings.items() if t in BY_ID and isinstance(e, str) and e in BY_ID[t]["endings"]}
    tags = ["%s:%s" % (t["id"], e) for t in THREADS for e in t["endings"]]
    story["seen"] = world.id_list(tags)(data.get("seen")) or []
    if isinstance(data.get("meanwhile"), list):
        story["meanwhile"] = [m for m in data["meanwhile"][:4] if isinstance(m, str) and len(m) < 300]
    return story


world.keep("story", fresh, _load)
planner.char_sources.append(todays_char)
planner.fixed_sources.append(fixed)
planner.before_run.insert(0, before_run)
planner.after_run.append(after_run)
events.story_day = lambda: todays_beat() is not None
ACTIONS = {"story_begin": begin, "story_choose": choose}
