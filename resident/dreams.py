"""Dreams: two or three real memories combined into one strange idea, kept in a journal (dreams.json).

Every dream must cite the ids of the memories it used, like [m0003]. The code rejects a dream that cites fewer than
two of the memories it was given, more than three, or any id it was not given (which also catches invented memories).
"""

import random
import re

from resident import books, prompts, state as st
from resident.model import Request

FILE = "dreams.json"
MAX_TEXT = 600
ATTEMPTS = 2
_ID = re.compile(r"\bm\d{4,}\b")

_FRAMES = [
    "A dial where every tile remembers. One tile says: %s Another answers: %s",
    "A puzzle made of two days at once. First layer: %s Second layer: %s",
    "A room where the grid hums. On the left wall: %s On the right wall: %s",
    "A game where one old move changes a new one. The old move: %s The new one: %s",
]


def pick_memories(memories, rng):
    """The newest memory plus one or two others, or [] when there are fewer than two."""
    if len(memories) < 2:
        return []
    want = 3 if len(memories) >= 3 and rng.random() < 0.5 else 2
    return [memories[-1]] + rng.sample(memories[:-1], want - 1)


def check_citations(text, offered):
    """The cited ids in order of first mention, or None when the citations are not acceptable."""
    cited = []
    for mid in _ID.findall(str(text)):
        if mid not in cited:
            cited.append(mid)
    if not 2 <= len(cited) <= 3 or any(mid not in offered for mid in cited):
        return None
    return cited


def fake_dream(chosen, rng):
    quoted = ["%s [%s]" % (m["text"], m["id"]) for m in chosen]
    text = rng.choice(_FRAMES) % (quoted[0], quoted[1])
    if len(quoted) > 2:
        text += " And under both: %s" % quoted[2]
    return text


def dream(calls, state, folder, seed, day, wake_of_day, keep=1):
    """Dream once. Returns (record or None, number of dreams rejected). ``keep`` model calls are left for later steps."""
    rng = random.Random(int(seed) ^ 0xD4EA)
    chosen = pick_memories(state["memories"], rng)
    if not chosen:
        return None, 0
    offered = [m["id"] for m in chosen]
    system = prompts.persona(state) + (
        "\nYou are dreaming. Combine the memories below into ONE strange idea for a game, in 2 to 4 sentences. "
        "Cite every memory you use by its id in square brackets, like [%s]. Use only the ids listed." % offered[0])
    prompt = "Memories:\n" + "\n".join("[%s] %s" % (m["id"], m["text"]) for m in chosen)
    facts = {"fake": lambda: fake_dream(chosen, rng)}
    rejected = 0
    for _attempt in range(ATTEMPTS):
        text = calls.ask(Request("dream", system, prompt, facts), keep=keep)
        if text is None:
            break
        text = prompts.tidy(text, MAX_TEXT)
        cited = check_citations(text, offered)
        if cited and prompts.voice_ok(text):
            record = {"id": "d-%s-w%d" % (day, wake_of_day), "date": day, "wake": wake_of_day, "text": text, "cites": cited,
                      "quoted": [{"id": m["id"], "text": m["text"]} for m in chosen if m["id"] in cited]}
            for mid in cited:
                st.pin_memory(state, mid)
            journal = [d for d in books.read_items(folder, FILE, "dreams") if d["id"] != record["id"]]
            books.write_items(folder, FILE, "dreams", journal + [record])
            return record, rejected
        rejected += 1
    return None, rejected
