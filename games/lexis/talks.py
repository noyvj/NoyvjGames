"""Lexis -- crew talks (R4-PX-3): one short talk after each world answers, with two or three replies.

Replies change only what the crew say back and one line in the crew log. They never touch a puzzle, nothing
can be missed (a talk waits until you answer it) and the captain makes real mistakes. Like the story, no
line here says what any sign means (tests/test_talks.py scans them).
"""

VARGA, DOV, PELL = "Captain Ines Varga", "Engineer Dov Mensah", "Navigator Pell"


def _talk(talk_id, planet, title, prompt, replies):
    return {"id": talk_id, "planet": planet, "title": title, "prompt": prompt,
            "replies": [{"id": r[0], "text": r[1], "response": r[2], "log": r[3]} for r in replies]}


TALKS = (
    _talk("speech", "pulse", "The welcome speech",
          ((VARGA, "I have written the beacon a welcome. Three paragraphs, with a part about our hopes. Send it?"),),
          (("later", "Save it. One step at a time.",
            ((VARGA, "Very well. It goes in a drawer, with the other speeches."),), "The speech went into a drawer."),
           ("send", "Send it and see.",
            ((VARGA, "I sent it. The beacon was silent for a whole hour and I assumed we had offended it."),
             (DOV, "You sent three paragraphs to a machine that reads four marks at a time."),
             (VARGA, "Yes. That was a mistake and it was mine. Do not let me near the antenna again.")),
            "The captain's speech received no reply."),
           ("cannot", "They cannot read it yet.",
            ((VARGA, "You are right, and I should have seen that before I wrote the second paragraph."),),
            "The captain conceded the point."))),
    _talk("upside", "compound", "The upside down notes",
          ((VARGA, "Confession. I copied yesterday's signs into the log upside down, and then briefed Dov from them."),
           (DOV, "I spent the morning preparing for the wrong visit.")),
          (("kind", "Easy to do. The signs look odd either way up.",
            ((VARGA, "That is kind. I will still draw an arrow on every page from now on."),),
            "Every page of the log now has an arrow."),
           ("honest", "Please let me do the copying.",
            ((VARGA, "Done. You copy, I sign, and I try not to hold anything while I sign."),),
            "Copying duties moved to communications."),
           ("laugh", "Dov, what did you prepare?",
            ((DOV, "Crates. Very good crates. Nobody wanted them."), (VARGA, "I will put the crates in my report as my error.")),
            "The crates are staying. Nobody has the heart."))),
    _talk("early", "bridge", "The early announcement",
          ((VARGA, "I told the whole ship we had made contact with the station. That was before you had finished."),
           (PELL, "The galley made a cake.")),
          (("fine", "It worked out. Eat the cake.",
            ((VARGA, "It did work out. It could have gone the other way, and I would have been eating alone."),),
            "The cake was early and very good."),
           ("wait", "Next time wait for me.",
            ((VARGA, "Agreed. You will tell me when it is real, and until then I will practise saying nothing."),),
            "The captain is practising saying nothing."))),
    _talk("bulkhead", "tally", "The bulkhead drawing",
          ((VARGA, "I wiped the drawing off the bulkhead. I thought it was an old maintenance scrawl."),
           (DOV, "It was our notes on the moon.")),
          (("redo", "We can draw it again together.",
            ((VARGA, "I will hold the pen still and you will tell me where it goes."),),
            "The drawing is back, slightly straighter."),
           ("copy", "I kept a copy in my notebook.",
            ((VARGA, "Of course you did. Thank you. I owe Dov an apology and a clean cloth."),),
            "A copy saved the day."))),
    _talk("home", "turning", "Before the long way home",
          ((VARGA, "I have made more mistakes this voyage than I will put in writing. You caught most of them."),
           (PELL, "Course is set whenever you are.")),
          (("proud", "You owned every one of them.",
            ((VARGA, "That is the nicest thing anyone has said about my errors."),), "Course set for home."),
           ("write", "Put them in writing. It will help the next ship.",
            ((VARGA, "You are right, and I hate it. Chapter one is the speech."),),
            "The captain started a chapter of honest mistakes."))),
)

BY_ID = {t["id"]: t for t in TALKS}


def clean(raw):
    """{talk id: reply id} for talks and replies that exist."""
    if not isinstance(raw, dict):
        return None
    return {k: v for k, v in raw.items()
            if k in BY_ID and isinstance(v, str) and v in {r["id"] for r in BY_ID[k]["replies"]}} or None


def merge(mine, theirs):
    return {**theirs, **mine}


def answer(state, talk_id, reply_id):
    """Record a reply. A talk is answered once; only talks whose world has answered can be."""
    talk = BY_ID.get(talk_id)
    if talk and state.contact.get(talk["planet"]) and clean({talk_id: reply_id}):
        chosen = state.rooms.setdefault("talks", {})
        chosen.setdefault(talk_id, reply_id)


def _lines(pairs):
    return [{"speaker": s, "text": t} for s, t in pairs]


def view(state):
    """The talks in range, newest first. An unanswered one carries its replies; an answered one carries what
    was said."""
    chosen = state.rooms.get("talks") or {}
    out = []
    for talk in TALKS:
        if not state.contact.get(talk["planet"]):
            continue
        entry = {"id": talk["id"], "title": talk["title"], "lines": _lines(talk["prompt"])}
        reply = next((r for r in talk["replies"] if r["id"] == chosen.get(talk["id"])), None)
        if reply:
            entry.update(reply=reply["text"], response=_lines(reply["response"]), log=reply["log"])
        else:
            entry["replies"] = [{"id": r["id"], "text": r["text"]} for r in talk["replies"]]
        out.append(entry)
    return list(reversed(out))


def all_text():
    out = []
    for talk in TALKS:
        out.append(talk["title"])
        out.extend(t for _s, t in talk["prompt"])
        for reply in talk["replies"]:
            out.extend([reply["text"], reply["log"]] + [t for _s, t in reply["response"]])
    return out
