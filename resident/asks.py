"""Requests (requests.json): access to a game, something new, or anything else.

Each one waits on resident.html with approve and dismiss buttons; the next wake with --sync reads the answer. At most
three wait at once, at most one is made per wake, and two wakes pass between them. A request never changes code:
approved access to a game with no adapter only tells the owner which door to build.

Statuses: open -> approved | dismissed.
"""

import random

from resident import books, catalog, prompts, state as st
from resident.games import registry
from resident.model import Request

FILE = "requests.json"
MAX_OPEN = 3
WAKES_BETWEEN = 2
MIN_MEMORIES = 2
MAX_TEXT = 300
KINDS = ("access", "new", "other")
GAME_CHOICES = 8

NEW_IDEAS = [
    "Could there be a small mark on each tile I have measured before, so I can compare boards?",
    "Could there be a tally board that shows my pings against par for every puzzle I have played?",
    "Could there be a puzzle where one tile is broken and always reads zero? I would like to find it.",
    "Could there be a quiet mode where the grid keeps my pencil notes?",
]
OTHER_IDEAS = [
    "Would you read one of my dreams and say whether it makes sense? I checked the citations.",
    "Would you tell me which game you like best? I would like to compare tallies.",
    "Could the A1 corner have a small note that says it has done nothing wrong? I am trying to be fair to it.",
]


def load(folder):
    return books.read_items(folder, FILE, "requests")


def save(folder, requests):
    books.write_items(folder, FILE, "requests", requests)


def _subject(item):
    """A short name for a request in Ohm's lines."""
    if item.get("kind") == "access" and item.get("game_name"):
        return "access to %s" % item["game_name"]
    text = str(item.get("text") or "")
    return "this: \"%s\"" % (text if len(text) <= 90 else text[:90].rsplit(" ", 1)[0] + "…")


def notice(requests, answers):
    """Apply the owner's answers (in place). Returns the news lines, one per answered request."""
    news = []
    for item in requests:
        answer = answers.get(item["id"])
        if item.get("status") != "open" or answer not in ("approved", "dismissed"):
            continue
        item["status"] = answer
        if answer == "dismissed":
            news.append("The answer to my request for %s was no. That is fine." % _subject(item))
        elif item.get("kind") != "access":
            news.append("My request for %s was approved." % _subject(item))
        elif registry.has_game(item.get("game")):
            news.append("My request for %s was approved. I can play it." % _subject(item))
        else:
            news.append("My request for %s was approved. It needs a door before I can play it." % _subject(item))
    return news


def open_games(requests, games, rng):
    """Built games with no door that have not been asked about, a few at random."""
    asked = set(r.get("game") for r in requests if r.get("kind") == "access")
    free = [g for g in catalog.doorless(games) if g["slug"] not in asked]
    return rng.sample(free, min(GAME_CHOICES, len(free)))


def _fake_kind(state, verdict, requests):
    if verdict == "no_outlet" or state["moods"]["boredom"] >= 0.5:
        return "access"
    if state["moods"]["curiosity"] >= 0.6:
        return "new"
    return KINDS[len(requests) % len(KINDS)]


def _fake_answer(kind, choices, used, rng):
    if kind == "access" and choices:
        game = rng.choice(choices)
        return "KIND: access\nGAME: %s\nTEXT: May I try %s? I would count carefully and report what I find." % (game["slug"], game["name"])
    ideas = OTHER_IDEAS if kind == "other" else NEW_IDEAS
    free = [i for i in ideas if i not in used]
    if not free:
        return "KIND: none"
    return "KIND: %s\nGAME: none\nTEXT: %s" % ("other" if kind == "other" else "new", rng.choice(free))


def parse(text, choices):
    """(kind, game dict or None, text) from a model's KIND / GAME / TEXT answer, or None if it is not acceptable."""
    got = prompts.fields(text)
    kind = got.get("KIND", "").strip(" .`'\"").lower()
    body = prompts.tidy(got.get("TEXT", ""), MAX_TEXT)
    if kind not in KINDS or not prompts.voice_ok(body):
        return None
    game = None
    if kind == "access":
        slug = got.get("GAME", "").strip(" .[]`'\"").lower()
        game = next((g for g in choices if g["slug"] == slug), None)
        if game is None:
            return None
    return kind, game, body


def due(state, requests):
    """True when a new request may be made in this wake."""
    if len(state["memories"]) < MIN_MEMORIES or sum(1 for r in requests if r.get("status") == "open") >= MAX_OPEN:
        return False
    last = max([int(r.get("wake_no") or 0) for r in requests] or [-WAKES_BETWEEN])
    return state["counters"]["wakes"] - last >= WAKES_BETWEEN


def make(calls, state, requests, verdict, seed, day, wake_of_day, now, keep=1, games=None):
    """Maybe ask for one thing (appended to ``requests``). Returns the request, or None."""
    if not due(state, requests):
        return None
    rng = random.Random(int(seed) ^ 0xA5C5)
    choices = open_games(requests, catalog.load() if games is None else games, rng)
    used = set(r.get("text") for r in requests)
    system = prompts.persona(state) + (
        "\nYou may ask your builder for ONE thing. Answer as three lines:\n"
        "KIND: access, new or other\nGAME: the slug from the list for access, else none\nTEXT: your request, one or two sentences")
    prompt = "Games you could ask to try:\n" + "\n".join("%s - %s: %s" % (g["slug"], g["name"], g.get("pitch", "")[:120]) for g in choices)
    prompt += "\n\nYou asked for these before (ask for something else):\n" + "\n".join("- %s" % t for t in list(used)[-6:])
    kind = _fake_kind(state, verdict, requests)
    facts = {"fake": lambda: _fake_answer(kind, choices, used, rng)}
    text = calls.ask(Request("ask", system, prompt, facts), keep=keep)
    if text is None:
        return None
    got = parse(text, choices)
    if got is None or got[2] in used:
        return None
    kind, game, body = got
    item = {"id": "r-%s-w%d" % (day, wake_of_day), "kind": kind, "game": game["slug"] if game else None,
            "game_name": game["name"] if game else None, "text": body, "created": now, "date": day,
            "wake_no": state["counters"]["wakes"], "status": "open"}
    requests[:] = [r for r in requests if r["id"] != item["id"]]
    requests.append(item)
    return item


def remember(state, requests, before, now):
    """One true memory for each request that was answered since ``before`` (the ids that were open then)."""
    for item in requests:
        if item["id"] in before and item.get("status") != "open":
            answer = "yes" if item["status"] == "approved" else "no"
            st.add_memory(state, "Asked for %s. The answer was %s." % (_subject(item), answer), "signal",
                          ["request", item["status"]], now=now)
