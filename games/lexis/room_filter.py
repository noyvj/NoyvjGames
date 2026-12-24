"""Lexis side room -- the grammar filter (R4-PX-13): sort garbled messages into those a world could read and
those it could not. A check says how many of your six verdicts are right, never which.

Nothing is marked by hand: each verdict is whatever that world's own `react` does with the message.
"""

from bridge import Stock, react as react_bridge
from compound import Tray, react as react_compound
from pulse import PULSE, say_door, say_lamps
from roomkit import clean_done, done_ids, drawn, mark_done, merge_done
from world import Station, react as react_pulse

ID, TITLE, NEEDS = "filter", "Grammar filter", "pulse"
BLURB = "Which of these garbled messages keeps a world's rules? Tick the ones it could read."


def _chunks(marks):
    return [marks[i:i + 4] for i in range(0, len(marks), 4)]


_L, _D = say_lamps, say_door
ROUNDS = (
    ("pulse", (_L(3), _L(3)[:-4], _L(6)[4:8] + _L(6)[:4] + _L(6)[8:], _D("open"), _D("shut") + "0010", _L(2)[:-2])),
    ("pulse", (_D("open")[4:] + _D("open")[:4], _L(7), _L(4) + _L(1)[-4:], _L(0), "1100" + _L(5)[4:], _D("shut"))),
    ("pulse", (_L(1), _L(5)[:4] + _D("open")[4:], _D("shut")[:4] + _L(2)[4:], _L(6), _D("open")[:8], _L(4)[:8] + "1110")),
    ("compound", ("ko", "ok", "mu", "mk", "tu", "kou")),
    ("compound", ("t", "to", "uu", "ku", "um", "mo")),
    ("compound", ("tm", "tuo", "mu", "o", "ko", "ot")),
    ("bridge", ("ku p 0011", "ku p", "mo q", "p ku 0010", "to n", "to n 0010")),
    ("bridge", ("mu n", "mu q q", "ko p 0101 q", "ko", "ok q", "tu p 0001")),
    ("bridge", ("ku 0011", "mo p 0110", "t q", "tu q", "n mo", "mu p tu")),
)
IDS = tuple("round%d" % (i + 1) for i in range(len(ROUNDS)))


def truth(planet, message):
    if planet == "pulse":
        return react_pulse(message, Station(0, "shut"), PULSE).understood
    if planet == "compound":
        return react_compound(message, Tray()).understood
    return react_bridge(message, Stock()).understood


def clean(raw):
    return clean_done(raw, IDS)


merge = merge_done


def progress(ctx):
    return len(done_ids(ctx, ID)), len(ROUNDS)


def view(ctx):
    done = done_ids(ctx, ID)
    rounds = []
    for key, (planet, messages) in zip(IDS, ROUNDS):
        if not ctx.state.contact.get(planet):
            continue
        rows = [[drawn(w) for w in (_chunks(m) if planet == "pulse" else m.split())] for m in messages]
        entry = {"id": key, "planet": planet, "done": key in done, "messages": rows}
        if entry["done"]:
            entry["readable"] = [truth(planet, m) for m in messages]
        rounds.append(entry)
    return {"rounds": rounds}


def act(ctx, op, request):
    """op "sort" {round, picks: [indices judged readable]} -> {round, right, total}."""
    key, picks = str(request.get("round", "")), request.get("picks")
    if op != "sort" or key not in IDS or not isinstance(picks, list):
        return None
    planet, messages = ROUNDS[IDS.index(key)]
    if not ctx.state.contact.get(planet):
        return None
    chosen = {i for i in picks if type(i) is int}
    right = sum(1 for i, m in enumerate(messages) if (i in chosen) == truth(planet, m))
    if right == len(messages):
        mark_done(ctx, ID, key)
    return {"round": key, "right": right, "total": len(messages)}
