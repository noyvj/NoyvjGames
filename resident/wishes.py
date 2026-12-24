"""One wish at a time (wishes.json).

A wish names what to look for (a new Signal mode, or a game that has no adapter yet), so that code can tell when it has
been built. While one is active no other is made. The owner finishes or dismisses it on resident.html; the answer
arrives in owner.json (written only by the page, fetched by ``wake --sync``). A wish only asks: nothing here changes
code or the site.

Statuses: active -> done | dismissed. A done wish stays ``noticed: false`` until the thing is really there.
"""

import random

from resident import books, catalog, prompts, state as st
from resident.games import registry
from resident.model import Request

FILE = "wishes.json"
OWNER_FILE = "owner.json"
MAX_WHY = 300
MIN_MEMORIES = 3

MODE_WISHES = [
    ("practice_wide", "a wide board mode for Signal", "A wider board has more tiles to rule out. I would use each ping well."),
    ("practice_bigsky", "a big sky mode for Signal", "A bigger board would need a longer plan. I like a longer plan."),
]
# (slug, name, why): the plan's next game first; a few more from the catalogue are offered each time (game_wishes).
GAME_WISHES = [
    ("station-medic", "Station Medic", "It has a small cabinet and no clock. I would not waste a single thing."),
]
CATALOG_CHOICES = 5


def game_wishes(games, rng):
    """The fixed favourites plus a few built games from the catalogue that have no door yet."""
    fixed = set(slug for slug, _n, _w in GAME_WISHES)
    others = [g for g in catalog.doorless(games) if g["slug"] not in fixed]
    picked = rng.sample(others, min(CATALOG_CHOICES, len(others)))
    why = "I have not seen inside it yet. I would like to count what is in there."   # never the pitch: it may trip the voice guard
    return GAME_WISHES + [(g["slug"], g["name"], why) for g in picked]


def owner_answers(folder, section):
    """{id: status} from owner.json for "wishes" or "requests"."""
    data = books.read_json(folder, OWNER_FILE).get(section)
    if not isinstance(data, dict):
        return {}
    return dict((k, v.get("status")) for k, v in data.items() if isinstance(v, dict) and isinstance(v.get("status"), str))


def load(folder):
    return books.read_items(folder, FILE, "wishes")


def save(folder, wishes):
    books.write_items(folder, FILE, "wishes", wishes)


def active(wishes):
    return next((w for w in wishes if w.get("status") == "active"), None)


def candidates(wishes, games=None):
    """What may be wished for now: not already there, and never wished for before (dismissed stays dismissed)."""
    used = set(w.get("key") for w in wishes)
    out = []
    for mode, label, why in MODE_WISHES:
        out.append({"key": "mode:%s" % mode, "label": label, "why": why, "look_for": {"type": "mode", "game": "signal", "mode": mode}})
    for slug, label, why in (GAME_WISHES if games is None else games):
        out.append({"key": "game:%s" % slug, "label": label, "why": why, "look_for": {"type": "game", "game": slug}})
    return [c for c in out if c["key"] not in used and not available(c["look_for"])]


def available(look_for):
    """True once the thing the wish names is really there."""
    if not isinstance(look_for, dict):
        return False
    if look_for.get("type") == "mode":
        return registry.has_mode(look_for.get("game"), look_for.get("mode"))
    return look_for.get("type") == "game" and registry.has_game(look_for.get("game"))


def notice(wishes, answers):
    """Apply the owner's answers and what has appeared (the list is changed in place).
    Returns {"news": [lines], "mode": a Signal mode to play or None, "built": the wish being played or None,
    "closed": True if a wish was closed in this wake}."""
    out = {"news": [], "mode": None, "built": None, "closed": False}
    seen_active = False
    for wish in wishes:
        label = str(wish.get("label") or "something")
        if wish.get("status") == "active":
            if seen_active:
                wish["status"] = "dismissed"   # two machines each made one: only the first stands
                continue
            seen_active = True
            answer = answers.get(wish["id"])
            if answer == "dismissed":
                wish["status"] = "dismissed"
                out["closed"] = True
                out["news"].append("My wish for %s was set aside. That is fine." % label)
                continue
            if answer == "done" or available(wish.get("look_for")):
                wish["status"] = "done"
                out["closed"] = True
                if not available(wish.get("look_for")):
                    out["news"].append("My wish for %s was marked done. I cannot find it in my box yet. I will keep looking." % label)
        if wish.get("status") == "done" and not wish.get("noticed") and available(wish.get("look_for")) and out["built"] is None:
            wish["noticed"] = True
            out["built"] = wish
            out["news"].append("My wish is built: %s. I can see it." % label)
            if wish["look_for"].get("type") == "mode" and wish["look_for"].get("game") == "signal":
                out["mode"] = wish["look_for"]["mode"]
    return out


def reaction(wish, signals, verdict):
    """What Ohm says after playing what it wished for."""
    how = "I solved it in %d pings." % signals["pings_used"] if signals["won"] else "I did not solve it. I will try again."
    feel = {"flow": "It was as good as I hoped.", "no_outlet": "It has less room for careful play than I thought. Thank you anyway."}
    return "I played %s. %s %s" % (wish.get("label"), how, feel.get(verdict, "I liked having something new to measure."))


def _parse(text, choices):
    """(choice, why) from a model's 'WANT: key / WHY: text', or (None, None)."""
    got = prompts.fields(text)
    want = got.get("WANT", "").strip(" .[]`'\"").lower()
    choice = next((c for c in choices if c["key"] == want), None)
    why = prompts.tidy(got.get("WHY", ""), MAX_WHY)
    if choice is None or not prompts.voice_ok(why):
        return None, None
    return choice, why


def make(calls, state, wishes, seed, day, wake_of_day, now, keep=1, games=None):
    """Make a new wish if none is active (appended to ``wishes``). ``games`` is a catalogue list (default: the
    committed one). Returns the wish, or None."""
    memories = state["memories"]
    if active(wishes) or len(memories) < MIN_MEMORIES:
        return None
    rng = random.Random(int(seed) ^ 0x3157)
    choices = candidates(wishes, game_wishes(catalog.load() if games is None else games, rng))
    if not choices:
        return None
    memory = memories[-1]
    system = prompts.persona(state) + (
        "\nYou may make one wish. Choose exactly one key from the list and say why in one or two sentences. "
        "Answer as two lines:\nWANT: <key>\nWHY: <your reason>")
    prompt = "Wishes you may choose:\n" + "\n".join("%s - %s" % (c["key"], c["label"]) for c in choices)
    prompt += "\n\nRecent memories:\n" + "\n".join("- " + m["text"] for m in memories[-5:])

    def fake():
        choice = rng.choice(choices)
        return "WANT: %s\nWHY: %s" % (choice["key"], choice["why"])

    text = calls.ask(Request("wish", system, prompt, {"fake": fake}), keep=keep)
    if text is None:
        return None
    choice, why = _parse(text, choices)
    if choice is None:
        calls.errors.append("wish: the answer did not name an offered wish")
        return None
    wish = {"id": "w-%s-%d" % (day, wake_of_day), "key": choice["key"], "label": choice["label"],
            "text": "I wish for %s. %s" % (choice["label"], why), "look_for": choice["look_for"], "created": now,
            "date": day, "status": "active", "noticed": False, "cites": [memory["id"]]}
    st.pin_memory(state, memory["id"])
    wishes.append(wish)
    return wish
