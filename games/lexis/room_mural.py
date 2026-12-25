"""Lexis side room -- the postcard mural (R4-PX-23): every different message a world understood sends a
postcard home, and each postcard is one more tile of a growing picture.
"""

import tally
import turning
from bridge import Stock, react as react_bridge
from compound import Tray, react as react_compound
from pulse import PULSE
from world import Station, react as react_pulse

ID, TITLE, NEEDS = "mural", "Postcard mural", None
BLURB = "Each different message a world understands sends a postcard home. The postcards build a picture."

WIDTH, HEIGHT = 6, 5
TILES = WIDTH * HEIGHT
# The order the tiles turn over in, scattered so the picture grows all over at once.
ORDER = tuple((i * 11 + 4) % TILES for i in range(TILES))

WORLDS = (("Planet 1", "spoken", lambda m: react_pulse(m, Station(0, "shut"), PULSE).understood),
          ("Planet 2", "compound_spoken", lambda m: react_compound(m, Tray()).understood),
          ("Planet 3", "bridge_spoken", lambda m: react_bridge(m, Stock()).understood),
          ("Planet 4", "tally_spoken", lambda m: tally.react(m, 0).understood),
          ("Planet 5", "turning_spoken", lambda m: turning.react(m, turning.Store()).understood))


def _understood(ctx):
    """The different messages understood so far, as "planet number:message"."""
    out = []
    for number, (_name, attr, understood) in enumerate(WORLDS, 1):
        for message in getattr(ctx.state, attr):
            key = "%d:%s" % (number, message)
            if key not in out and understood(message):
                out.append(key)
    return out


def _cards(ctx):
    """Postcards already kept, then new ones, up to one per tile."""
    kept = list((ctx.state.rooms.get(ID) or {}).get("cards", ()))
    return (kept + [k for k in _understood(ctx) if k not in kept])[:TILES]


def clean(raw):
    listed = raw.get("cards") if isinstance(raw, dict) else None
    if not isinstance(listed, list):
        return None
    cards = [c for c in listed if isinstance(c, str) and len(c) <= 64 and c[:2] in ("1:", "2:", "3:", "4:", "5:")]
    return {"cards": list(dict.fromkeys(cards))[:TILES]} if cards else None


def merge(mine, theirs):
    return {"cards": list(dict.fromkeys(mine.get("cards", []) + theirs.get("cards", [])))[:TILES]}


def progress(ctx):
    return len(_cards(ctx)), TILES


def view(ctx):
    cards = _cards(ctx)
    if cards:
        ctx.state.rooms[ID] = {"cards": cards}
    return {"width": WIDTH, "height": HEIGHT, "open": sorted(ORDER[:len(cards)]),
            "cards": [{"number": i + 1, "planet": WORLDS[int(c[0]) - 1][0]} for i, c in enumerate(cards)]}


def act(ctx, op, request):
    return None
