"""Lexis side room -- the translator pair (R4-PX-11): two friends, one job code, no server.

One is the watcher and sees what a few signals brought. The other is the scribe, who knows what has to be sent
and holds the signs, but has seen nothing. They talk it over however they like. A job code always makes the
same little language, so both sides work from the same truth without sending anything.
tests/test_room_pair.py proves the watcher's examples settle the language completely.
"""

import random
import re
from itertools import permutations

from roomkit import mark_done

ID, TITLE, NEEDS = "pair", "Translator pair", None
BLURB = "Play with a friend: one watches what arrives, the other writes the reply. Share the job code."

THINGS = ("cube", "ring", "spike")
LOOKS = ("plain", "striped", "dotted")
SHAPES = ("M5 6 L19 6 L12 19 Z M12 2 L12 6", "M4 18 C4 4 20 4 20 18 M12 12 L12 21", "M6 4 L6 20 L18 12 Z M2 12 L6 12",
          "M4 6 L20 18 M4 18 L12 12 M17 4 L20 7", "M5 5 L5 19 L19 19 M10 5 L19 14", "M3 12 L8 5 L16 19 L21 12")
CODE = re.compile(r"^T-[A-Z2-9]{5}$")
GOAL = 10                                     # jobs for a full count; any number can be played


def language(code):
    """(thing signs, look signs, thing first?): signs are indices into SHAPES, in the order of THINGS and LOOKS."""
    rng = random.Random("lexis-pair:" + code)
    signs = rng.sample(range(len(SHAPES)), len(SHAPES))
    return tuple(signs[:3]), tuple(signs[3:]), rng.random() < 0.5


def say(lang, thing, look):
    things, looks, thing_first = lang
    pair = (things[thing], looks[look])
    return list(pair if thing_first else pair[::-1])


def candidates(examples, signs):
    """Every language over these signs that gives all the examples."""
    found = []
    for order in permutations(signs):
        for first in (True, False):
            lang = (order[:3], order[3:], first)
            if all(say(lang, t, q) == word for word, t, q in examples):
                found.append(lang)
    return found


def job(code):
    """(examples, wanted): the watcher's (signs, thing, look) list and the two things the scribe must send."""
    lang = language(code)
    rng = random.Random("lexis-pair-job:" + code)
    everything = [(t, q) for t in range(3) for q in range(3)]
    while True:
        rng.shuffle(everything)
        shown, asked = everything[:5], everything[5:7]
        examples = [(say(lang, t, q), t, q) for t, q in shown]
        if len(candidates(examples, sorted(lang[0] + lang[1]))) == 1:
            return examples, asked


def clean(raw):
    listed = raw.get("done") if isinstance(raw, dict) else None
    done = sorted({c for c in listed if isinstance(c, str) and CODE.match(c)})[:500] if isinstance(listed, list) else []
    return {"done": done} if done else None


def merge(mine, theirs):
    return {"done": sorted(set(mine.get("done", [])) | set(theirs.get("done", [])))[:500]}


def progress(ctx):
    return min(len((ctx.state.rooms.get(ID) or {}).get("done", ())), GOAL), GOAL


def view(ctx):
    return {"solved": len((ctx.state.rooms.get(ID) or {}).get("done", ())), "shapes": list(SHAPES)}


def _name(t, q):
    return {"thing": THINGS[t], "look": LOOKS[q]}


def act(ctx, op, request):
    """op "seat" {code, seat: "w"|"s"} -> what that seat may see. op "send" {code, words} -> {right, total}."""
    code = str(request.get("code", "")).strip().upper()
    if not CODE.match(code):
        return {"error": "A job code looks like T-4K7Q2."}
    examples, asked = job(code)
    if op == "seat":
        seat = "s" if request.get("seat") == "s" else "w"
        out = {"code": code, "seat": seat, "done": code in (ctx.state.rooms.get(ID) or {}).get("done", ())}
        if seat == "w":
            out["examples"] = [dict(_name(t, q), signs=word) for word, t, q in examples]
        else:
            out["wanted"] = [_name(t, q) for t, q in asked]
        return out
    words = request.get("words")
    if op != "send" or not isinstance(words, list):
        return None
    lang = language(code)
    right = sum(1 for word, (t, q) in zip(words, asked) if word == say(lang, t, q))
    if right == len(asked) == len(words):
        mark_done(ctx, ID, code)
    return {"code": code, "sent": True, "right": right, "total": len(asked)}
