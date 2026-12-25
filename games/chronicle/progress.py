"""Chronicle -- the progress figures around the puzzles: the practice ledger (every side exercise counts), the one
"things I understand" total, and (below) what is still missing and what to aim for next.

The ledger only ever grows: a solve is recorded under its own id, a repeat adds nothing, and a merge unions."""

from actions import _set_for
from core import HELP, MODE_LABELS, S, SETS, SET_ORDER, _counts, _prog
from setdata import year_of

KINDS = ("logic", "drill", "chain", "case", "class", "pair", "dig", "scraps", "seat", "letters")
KIND_WORDS = {"logic": "logic grid", "drill": "glitch hunt", "chain": "chain", "case": "case file",
              "class": "class review", "pair": "shared timeline", "dig": "dug artefact", "scraps": "mended record", "seat": "treaty table", "letters": "witness story"}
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


def _step(ident, have, total, size, one, many, verb, mode):
    """The next small milestone of one kind: reach the next multiple of size (or the total)."""
    target = min(total, (have // size + 1) * size)
    left = target - have
    if left <= 0:
        return None
    return {"id": ident, "text": "%s %d more %s" % (verb, left, one if left == 1 else many), "mode": mode}


def goals(cset):
    """Three things to do next, in any order; only things that are open right now."""
    prog = _prog(cset.id)
    learned = prog["learned"]
    events, context = cset.event_ids("event"), cset.event_ids("context")
    out = [_step("moments", len(learned & set(events)), len(events), 3, "moment", "moments", "Find", "timeline")]
    for ch in cset.web_chapters:
        rels = [r for r in cset.web_relation_ids() if cset.relation_by_id[r]["from"] in ch["events"]
                and cset.relation_by_id[r]["to"] in ch["events"]]
        if set(rels) - prog["threads"] and set(ch["events"]) <= learned:
            out.append({"id": "web", "text": "Clear the cause web chapter \u201c%s\u201d" % ch["title"], "mode": "web"})
            break
    open_claims = [c for ch in cset.myth_chapters for c in ch["claims"] if cset.claims[c]["subject"] in learned]
    out.append(_step("claims", len(prog["sorted"] & set(open_claims)), len(open_claims), 5, "statement", "statements", "Sort", "myth"))
    out.append(_step("people", len(HELP.people_found(cset.id)), len(cset.people), 3, "person", "people", "Find", "timeline"))
    passages = ["%s/%s" % (a["id"], x["id"]) for a in cset.accounts if a["event"] in learned for x in a["passages"]]
    out.append(_step("sources", len(prog["judged"] & set(passages)), len(passages), 2, "source", "sources", "Weigh", "account"))
    choices = [d["id"] for d in cset.decisions if d["event"] in learned]
    out.append(_step("choices", len(set(choices) & set(prog["decided"])), len(choices), 1, "decision point", "decision points",
                     "Make a choice at", "decision"))
    out.append(_step("places", len(HELP.places_found(cset.id)), len(cset.places), 3, "place", "places", "Find", "timeline"))
    out.append(_step("elsewhere", len(learned & set(context)), len(context), 2, "moment from elsewhere",
                     "moments from elsewhere", "Find", "timeline"))
    out = [g for g in out if g][:3]
    # with the set nearly finished there are still three things to do
    for ident, text, mode in (("review", "Answer a review question", "review"), ("day", "Let a day pass in Review", "review"),
                              ("again", "Replay a timeline puzzle", "timeline")):
        if len(out) < 3:
            out.append({"id": ident, "text": text, "mode": mode})
    return out


def where(cset):
    """Where the player is: the mode and the board in play, for the welcome-back card."""
    mode = S["settings"].get("mode", "timeline")
    session = {"timeline": S["session"], "web": S["wsession"], "myth": S["msession"], "account": S["asession"],
               "decision": S["dsession"]}.get(mode)
    part = None
    if session and session.get("set") == cset.id:
        if mode == "timeline":
            item = cset.section(session["section"])
        elif mode == "web":
            item = cset.web_chapter(session["chapter"])
        elif mode == "myth":
            item = cset.myth_chapter(session["chapter"])
        elif mode == "account":
            item = cset.account(session["account"])
            item = {"title": cset.events[item["event"]]["title"]} if item else None
        else:
            item = cset.decision(session["decision"])
            item = {"title": "a choice faced by %s" % item["who"]} if item else None
        part = item["title"] if item else None
    text = MODE_LABELS[mode] if mode in MODE_LABELS else MODE_LABELS["timeline"]
    return "%s, \u201c%s\u201d, in %s" % (text, part, cset.title) if part else "%s in %s" % (text, cset.title)


def solves():
    """Every puzzle solved in any set: each solved round of the five modes and each finished exercise."""
    rounds = sum(len(_prog(set_id)[key]) for set_id in SET_ORDER
                 for key in ("solved", "wsolved", "msolved", "asolved", "decided"))
    return rounds + sum(count(k) for k in KINDS if k not in NOT_UNDERSTANDING)


def view(cset):
    counts = {k: count(k) for k in KINDS if count(k)}
    words = ["%d %s%s" % (n, KIND_WORDS[k], "" if n == 1 else "s") for k, n in counts.items()]
    return {"goals": goals(cset), "where": where(cset), "understood": dict(understood(), counts=counts, words=", ".join(words)),
            "solves": solves()}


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


def years():
    """Every year the player has something recorded for, in any set, with how many moments."""
    seen = {}
    for set_id in SET_ORDER:
        for event_id in _prog(set_id)["learned"]:
            year = year_of(SETS[set_id].events[event_id])
            seen[year] = seen.get(year, 0) + 1
    return [{"year": y, "label": ("%d BCE" % -y) if y < 0 else str(y), "count": seen[y]} for y in sorted(seen)]


READERS["years"] = lambda req: years()
READERS["checklist"] = lambda req: checklist(_set_for(req))
