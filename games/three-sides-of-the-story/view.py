"""Turns a Game (game.py) into the plain dictionary the page draws. Nothing here changes the game."""

import achievements
import events
import info
import notebook
import render
from cards import CARDS, TOPICS
from events_week import EVENTS
from graph import open_choices, said
from sources_read import DATE_READ, SOURCES
from story import PEOPLE, STORIES, THREADS, VIEWS

LEVEL_WORDS = {"high": "Holding", "middle": "Falling", "low": "Low"}
WHY = {
    "night-water": "only if you watered at night", "shared-well": "only if you offered to share the well",
    "sent-reports": "only if you sent the old leak reports", "muted-sensor": "only if you silenced the alarm",
    "logged-sensor": "only if you wrote the sensor gap into the log", "corrected": "only if you owned up to the guess",
    "turns": "only if you chose fixed turns",
}
CHANGE_WORDS = (("reservoir", "Reservoir"), ("trust", "Trust"), ("fairness", "Fairness"))


def changes(choice):
    return ", ".join("%s %+d" % (word, choice["do"][key]) for key, word in CHANGE_WORDS if choice["do"].get(key))


def why_closed(needs):
    if needs[0] == "flag":
        return WHY.get(needs[1], "not open on this path")
    return "needs %s %d or more" % (needs[1], needs[2])


def _lines(game, scene, thread, level):
    """The lines of one scene as they are said now: the fixed event first, then whatever applies."""
    out = []
    if scene["event"]:
        out.append(["News", events.news(scene["event"], level)])
        out.append(events.telling(scene["event"], thread))
    carried = game.carried()
    out.extend([line[0], line[1]] for line in scene["lines"] if said(line, carried))
    return out


def _card_of(card_id, game):
    return None if not card_id else {"id": card_id, "topic": TOPICS[CARDS[card_id][0]][0], "read": card_id in game.cards}


def _thread_view(game):
    thread = game.current
    story = STORIES[thread]
    path = game.paths[thread]
    states = game.states(thread)
    log = []
    for index, state in enumerate(states):
        if state["ending"]:
            break
        scene = story["scenes"][state["scene"]]
        level = events.bucket(game.world_reservoir(thread, scene["day"], state))
        entry = {"index": index, "scene": scene["id"], "day": scene["day"], "lines": _lines(game, scene, thread, level),
                 "card": _card_of(scene["card"], game), "said": None, "changes": ""}
        if index < len(path):
            choice = scene["choices"][path[index]]
            entry["said"] = choice["say"]
            entry["changes"] = "" if game.difficulty == "hard" else changes(choice)
        log.append(entry)
    state = states[-1]
    choices, ending = [], None
    if state["ending"]:
        end = story["endings"][state["ending"]]
        ending = {"id": state["ending"], "title": end["title"], "text": list(end["text"])}
    else:
        opened = open_choices(story, state)
        for i, choice in enumerate(story["scenes"][state["scene"]]["choices"]):
            is_open = i in opened
            if not is_open and game.difficulty == "hard":
                continue
            easy = game.difficulty == "easy"
            choices.append({"i": i, "say": choice["say"], "open": is_open, "why": "" if is_open else why_closed(choice["needs"]),
                            "effect": changes(choice) if easy else "",
                            "harms": "Harder for %s" % PEOPLE[choice["harms"]]["short"] if easy and choice["harms"] else ""})
    day = 7 if state["ending"] else story["scenes"][state["scene"]]["day"]
    person = PEOPLE[thread]
    return {"id": thread, "name": person["name"], "role": person["role"], "mark": render.mark(person["mark"]), "day": day,
            "scene": None if state["ending"] else state["scene"], "log": log, "choices": choices, "ending": ending,
            "answered": len(path), "length": len(story["scenes"]) if thread == "council" else 14}


def _tabs(game):
    out = []
    for thread in THREADS:
        person = PEOPLE[thread]
        state = game.states(thread)[-1]
        found = sum(1 for e in STORIES[thread]["endings"] if e in game.endings)
        day = 7 if state["ending"] else STORIES[thread]["scenes"][state["scene"]]["day"]
        out.append({"id": thread, "name": person["short"], "role": person["role"], "mark": render.mark(person["mark"]),
                    "current": thread == game.current, "day": day, "over": bool(state["ending"]), "endings": found, "of": 3})
    return out


def _map(game):
    lanes = []
    for thread in VIEWS:
        state = game.states(thread)[-1]
        here_day = 7 if state["ending"] else STORIES[thread]["scenes"][state["scene"]]["day"]
        days = []
        for day in range(1, 8):
            seen = any("%s-%d%s" % (thread, day, part) in game.seen for part in "ab")
            days.append({"day": day, "seen": seen, "here": thread == game.current and day == here_day,
                         "reached": (day - 1) * 2 <= len(game.paths[thread])})
        lanes.append({"id": thread, "name": PEOPLE[thread]["short"], "days": days})
    council_seen = sum(1 for s in STORIES["council"]["scenes"] if s in game.seen)
    return {"lanes": lanes, "council": {"seen": council_seen, "of": len(STORIES["council"]["scenes"]), "here": game.current == "council"}}


def _compare(game):
    out = []
    for event_id in events.ORDER:
        sides = []
        for thread in VIEWS:
            level = game.versions.get(thread, {}).get(event_id)
            sides.append({"thread": thread, "name": PEOPLE[thread]["short"], "seen": bool(level),
                          "news": events.news(event_id, level) if level else "",
                          "told": events.telling(event_id, thread) if level else []})
        count = sum(1 for s in sides if s["seen"])
        out.append({"event": event_id, "name": EVENTS[event_id]["name"], "day": EVENTS[event_id]["day"], "sides": sides,
                    "can": count >= 2, "seen": count, "compared": event_id in game.compared})
    return out


def _notebook(game):
    met = game.met()
    return [{"group": group, "entries": [{"id": i, "met": i in met, "name": name if i in met else "Not met yet",
                                          "text": text if i in met else ""}
                                         for i, (g, name, text) in notebook.ENTRIES.items() if g == group]}
            for group in notebook.GROUPS]


def _cards(game):
    """Every card met in a scene so far (plus any already read)."""
    met = {STORIES[t]["scenes"][s]["card"] for t in THREADS for s in STORIES[t]["scenes"] if s in game.seen}
    for thread in THREADS:
        state = game.states(thread)[-1]
        for sid in state["seen"]:
            met.add(STORIES[thread]["scenes"][sid]["card"])
    met |= game.cards
    out = []
    for card_id, (topic, source, text) in CARDS.items():
        if card_id not in met:
            continue
        title, publisher, url = SOURCES[source]
        name, ilse, dev, rosa = TOPICS[topic]
        out.append({"id": card_id, "topic": name, "text": text, "read": card_id in game.cards,
                    "source": {"title": title, "publisher": publisher, "url": url, "date_read": DATE_READ},
                    "voices": [["Ilse might say", ilse], ["Dev might say", dev], ["Rosa might say", rosa]]})
    return {"list": out, "total": len(CARDS), "read": len(game.cards)}


def build(game, message="", ok=True):
    facts = game.facts()
    thread = _thread_view(game)
    state = game.states(game.current)[-1]
    reservoir = game.world_reservoir(game.current, 8 if state["ending"] else thread["day"], state)
    level = events.bucket(reservoir)
    hard = game.difficulty == "hard"
    last = game.last
    return {
        "ok": ok, "message": message, "difficulty": game.difficulty, "thread": thread, "tabs": _tabs(game), "map": _map(game),
        "gauge": {"level": level, "word": LEVEL_WORDS[level], "value": None if hard else reservoir, "svg": render.gauge(reservoir)},
        "town": render.town(reservoir, game.current),
        "stats": None if hard else {"trust": state["stats"]["trust"], "fairness": state["stats"]["fairness"]},
        "last": None if not last else {"name": PEOPLE[last[0]]["short"], "value": last[1]},
        "compare": _compare(game), "notebook": _notebook(game), "cards": _cards(game), "totals": game.totals(),
        "goals": achievements.next_goals(facts), "achievements": achievements.view(facts),
        "achievements_summary": achievements.summary(facts), "hint": game.hint_view(), "info": info.view(),
    }
