"""Memory Archivist -- turns the state in game.py into the JSON the page draws. Nothing here changes anything."""

import achievements
import goals
import hints
import info
import memories
import rules

GLYPHS = ("\u25cb", "\u25d0", "\u25cf")          # first, middle and last value of a track; always next to words
ASIDES = ("Oh. I remember that.", "Yes. That is how it went, I think.", "Thank you. That one had been bothering me.",
          "There it is. I had the middle backwards.", "I would have told it differently, and been wrong.", "Keep that one near the front, please.")


def chips(memory, k):
    scrap = memory.scraps[k]
    out = []
    if scrap["time"] is not None:
        out.append({"kind": "time", "glyph": "\u25f7", "text": rules.TIMES[scrap["time"]]})
    for key, value in scrap["tracks"].items():
        track = memory.tracks[key]
        out.append({"kind": "state", "glyph": GLYPHS[track.values.index(value) if track.directed else 2 * track.values.index(value)],
                    "text": track.chip(value)})
    for mark in scrap["follows"]:
        out.append({"kind": "follows", "glyph": "\u21b3", "text": "just after: " + memory.scraps[memory.marks[mark]]["mark_label"]})
    for mark in scrap["after"]:
        out.append({"kind": "after", "glyph": "\u21a9", "text": "after: " + memory.scraps[memory.marks[mark]]["mark_label"]})
    if scrap["mark"]:
        out.append({"kind": "mark", "glyph": "\u25c6", "text": scrap["mark_label"]})
    return out


def scrap_view(g, memory, k):
    hidden = k in memory.corrupted and not g.is_clean_scrap(memory.id, k) and memory.id not in g.restored
    return {"key": k, "text": memory.scraps[k]["text"], "corrupted": hidden, "chips": [] if hidden else chips(memory, k)}


def memory_view(g):
    memory = g.memory
    slots = g.slots_of(memory.id)
    done = g.laid_out(memory.id)
    bank = memories.BANK_OF[memory.id]
    used = {k for k in slots if k is not None}
    return {"id": memory.id, "title": memory.title, "day": memory.day, "n": memory.n, "bank": bank + 1,
            "bank_name": memories.BANKS[bank]["name"], "intro": memories.BANKS[bank]["intro"],
            "number": memories.ORDER.index(memory.id) % 8 + 1, "restored": done, "archived": memory.id in g.restored, "clean": memory.id in g.clean,
            "slots": [None if k is None else scrap_view(g, memory, k) for k in slots],
            "tray": [scrap_view(g, memory, k) for k in range(memory.n) if k not in used],
            "tracks": [t.describe() for t in memory.tracks.values()],
            "times": list(rules.TIMES),
            "corrupted": sum(1 for k in memory.corrupted if memory.id not in g.restored and not g.is_clean_scrap(memory.id, k)),
            "clashes": [] if done else hints.clashes(memory, slots, g.difficulty),
            "text": memory.restored_text if done else "",
            "aside": ASIDES[rules.fnv(memory.id) % len(ASIDES)] if done else "",
            "read": memory.id in g.read,
            "hint": hints.view(memory, slots, g.rungs.get(memory.id, 0), done)}


def banks_view(g):
    out = []
    for i, bank in enumerate(memories.BANKS):
        opened = g.open_bank(i)
        rows = [{"id": m["id"], "number": n + 1, "title": m["title"], "restored": m["id"] in g.restored, "clean": m["id"] in g.clean,
                 "open": opened or m["id"] in g.restored, "current": m["id"] == g.current} for n, m in enumerate(bank["memories"])]
        need = "" if opened else "Opens when %d memories of %s are restored (%d so far)." % (
            memories.OPEN_AT, memories.BANKS[i - 1]["name"], g.done_in(i - 1))
        out.append({"number": i + 1, "name": bank["name"], "intro": bank["intro"], "open": opened, "need": need, "memories": rows,
                    "done": g.done_in(i), "total": len(rows)})
    return out


def archive_view(g):
    """The drawers: the restored text of every restored memory, by bank."""
    return [{"id": i, "title": memories.BY_ID[i]["title"], "bank": memories.BANK_OF[i] + 1, "day": memories.BY_ID[i]["day"],
             "text": memories.BY_ID[i]["restored"], "read": i in g.read} for i in memories.ORDER if i in g.restored]


def timeline_view(g):
    """The station's whole story by day; a memory not yet restored is only a dark space."""
    out = []
    for i in sorted(memories.ORDER, key=lambda m: (memories.BY_ID[m]["day"], m)):
        data = memories.BY_ID[i]
        done = i in g.restored
        first = data["restored"].split(". ")[0].rstrip(".") + "."
        out.append({"day": data["day"], "id": i if done else "", "title": data["title"] if done else "", "line": first if done else ""})
    return out


def build(g, message="", ok=True):
    facts = g.facts()
    restored = len(g.restored)
    return {"ok": ok, "message": message, "difficulty": g.difficulty, "memory": memory_view(g), "banks": banks_view(g),
            "totals": {"restored": restored, "total": memories.TOTAL, "percent": int(100 * restored / memories.TOTAL),
                       "placed": g.tally["placed"], "checks": g.tally["checks"], "cleans": g.tally["cleans"],
                       "banks_done": sum(1 for i in range(len(memories.BANKS)) if g.done_in(i) == 8), "banks": len(memories.BANKS),
                       "clean": len(g.clean), "nohint": len(g.nohint), "cleaned": len(g.cleaned), "read": len(g.read)},
            "archive": archive_view(g), "timeline": timeline_view(g), "story_seen": g.story,
            "goals": goals.next_goals(facts), "info": info.view(), "achievements": achievements.view(facts),
            "achievements_summary": achievements.summary(facts)}
