"""Chronicle -- the progress figures around the puzzles: the practice ledger (every side exercise counts), the one
"things I understand" total, and (below) what is still missing and what to aim for next.

The ledger only ever grows: a solve is recorded under its own id, a repeat adds nothing, and a merge unions."""

from actions import _set_for
from core import HELP, S, SETS, SET_ORDER, _counts, _prog
from setdata import year_of

KINDS = ("logic", "drill", "chain", "case", "class", "pair", "dig")
KIND_WORDS = {"logic": "logic grid", "drill": "glitch hunt", "chain": "chain", "case": "case file",
              "class": "class review", "pair": "shared timeline", "dig": "dug artefact"}
NOT_UNDERSTANDING = ("dig",)          # digging collects things; it is counted, but not as something understood
MAX_LEDGER = 5000

ACTIONS = {}          # action name -> fn(req) returning whether the state changed
READERS = {}          # action name -> fn(req) returning a value put in the response under that name


def record(kind, ident):
    """Count one solve; returns True when it is new."""
    held = S["practice"].setdefault(kind, set())
    if ident in held or len(held) >= MAX_LEDGER:
        return False
    held.add(ident)
    return True


def count(kind):
    return len(S["practice"].get(kind, ()))


def understood():
    """Everything found in every set, plus every exercise solved. It never goes down (only Reset clears it)."""
    found = sum(_counts(set_id)[0] for set_id in SET_ORDER)
    for set_id, raw in S["unknown"].items():          # sets this build lacks are still understood
        if set_id not in SETS:
            found += sum(len(raw.get(k, ())) for k in ("learned", "threads", "sorted", "judged", "decided"))
    solved = sum(count(k) for k in KINDS if k not in NOT_UNDERSTANDING)
    return {"total": found + solved, "found": found, "practice": solved}


def view(cset):
    counts = {k: count(k) for k in KINDS if count(k)}
    words = ["%d %s%s" % (n, KIND_WORDS[k], "" if n == 1 else "s") for k, n in counts.items()]
    return {"understood": dict(understood(), counts=counts, words=", ".join(words))}


def saved():
    held = {k: sorted(v) for k, v in sorted(S["practice"].items()) if v}
    return {"practice": held} if held else {}


def merge(data):
    raw = data.get("practice") if isinstance(data.get("practice"), dict) else {}
    for kind in KINDS:
        ids = raw.get(kind) if isinstance(raw.get(kind), list) else []
        for ident in ids[:MAX_LEDGER]:
            if isinstance(ident, str) and 0 < len(ident) <= 80:
                record(kind, ident)


# ---- the 100% checklist: everything still missing and which mode finds it -----------------------------------------
# No answer is given away: no dates, no passage authors, no statement wording, and a cause link names only its effect.


def _event_section(cset, event_id):
    s = cset.section(cset.events[event_id].get("section"))
    return "Timeline, section \u201c%s\u201d" % s["title"] if s else "Timeline"


def _elsewhere_how(cset, event_id):
    year = year_of(cset.events[event_id])
    names = [s["title"] for s in cset.sections if not s.get("from_sections")
             and any(abs(year_of(cset.events[i]) - year) <= cset.window for i in cset.section_pool(s["id"]))]
    where = " (try \u201c%s\u201d)" % names[0] if names else ""
    return "Timeline: shows under What else was happening when you solve a puzzle from its time%s" % where


def _appears(cset, ident, kind):
    for event_id in cset.event_order:
        e = cset.events[event_id]
        if (ident in e.get("people", [])) if kind == "person" else e.get("place") == ident:
            return "Timeline: place \u201c%s\u201d" % e["title"]
    return "Timeline"


def _chapter_of(chapters, key, ident, events=None):
    for ch in chapters:
        if ident in ch.get(key, []):
            return ch["title"]
    return chapters[0]["title"] if chapters else ""


def _group(ident, title, entries):
    """entries: (found, what, how, mode)"""
    missing = [{"what": what, "how": how, "mode": mode} for found, what, how, mode in entries if not found]
    return {"id": ident, "title": title, "total": len(entries), "found": len(entries) - len(missing), "missing": missing}


def checklist(cset):
    prog = _prog(cset.id)
    learned = prog["learned"]
    people, places = HELP.people_found(cset.id), HELP.places_found(cset.id)
    groups = [
        _group("events", "Moments", [(i in learned, cset.events[i]["title"], _event_section(cset, i), "timeline")
                                     for i in cset.event_ids("event")]),
        _group("elsewhere", "Elsewhere in the world", [(i in learned, cset.events[i]["title"], _elsewhere_how(cset, i), "timeline")
                                                       for i in cset.event_ids("context")]),
        _group("people", "People", [(i in people, cset.people[i]["name"], _appears(cset, i, "person"), "timeline")
                                    for i in cset.people]),
        _group("places", "Places", [(i in places, cset.places[i]["name"], _appears(cset, i, "place"), "timeline")
                                    for i in cset.places]),
    ]
    links = []
    for rid in cset.web_relation_ids():
        r = cset.relation_by_id[rid]
        ch = next((c["title"] for c in cset.web_chapters if r["from"] in c["events"] and r["to"] in c["events"]), "")
        links.append((rid in prog["threads"], "A cause link that leads to \u201c%s\u201d" % cset.events[r["to"]]["title"],
                      "Cause web, chapter \u201c%s\u201d" % ch, "web"))
    claims = [(cid in prog["sorted"], cset.claims[cid].get("short") or "A statement about \u201c%s\u201d" %
               cset.events[cset.claims[cid]["subject"]]["title"],
               "Myth or record, chapter \u201c%s\u201d" % _chapter_of(cset.myth_chapters, "claims", cid), "myth")
              for cid in cset.myth_claim_ids()]
    passages = [("%s/%s" % (a["id"], x["id"]) in prog["judged"], "Passage %d of %d about \u201c%s\u201d" % (n + 1, len(a["passages"]), cset.events[a["event"]]["title"]),
                 "Whose account?: answer the questions about it", "account")
                for a in cset.accounts for n, x in enumerate(a["passages"])]
    choices = [(d["id"] in prog["decided"], "A choice faced by %s" % d["who"], "Decision points: make your choice", "decision") for d in cset.decisions]
    for ident, title, entries in (("links", "Cause links", links), ("claims", "Statements", claims),
                                  ("passages", "Sources to weigh", passages), ("choices", "Crossroads", choices)):
        if entries:
            groups.append(_group(ident, title, entries))
    found, total = _counts(cset.id)
    return {"set": cset.id, "title": cset.title, "found": found, "total": total, "groups": groups}


READERS["checklist"] = lambda req: checklist(_set_for(req))
