"""Chronicle -- the Historian's Tree. Every thing you understand is one point, and a point can open a new view of what
you have already found. A branch opens up as you use its mode, and the deepest views also ask for a reputation.

Nothing that was open before is locked here, points only come from the total that never falls, and there are enough to
open every node. A view shows only found material."""

import progress
from actions import _Bad
from core import S, SET_ORDER, _cur_set, _prog, event_start_text
from setdata import event_key, format_date, year_of

ACTIONS = {}
READERS = {}

RANKS = ((0, "Visitor"), (10, "Reader"), (20, "Researcher"), (35, "Historian"))
BRANCHES = (("timeline", "Timeline", "moments found"), ("web", "Cause web", "cause links confirmed"),
            ("myth", "Myth or record", "statements sorted"), ("account", "Whose account?", "passages weighed"),
            ("decision", "Decision points", "choices made"), ("practice", "Exercises", "exercises finished"))
# id: (branch, parent, name, how many the branch needs, cost in points, reputation needed, what it shows)
NODES = {
    "gaps": ("timeline", None, "Gap lens", 3, 2, 0, "The years between your moments."),
    "decades": ("timeline", "gaps", "Decade map", 6, 2, 0, "How many of your moments fall in each decade."),
    "world": ("timeline", "gaps", "Wide lens", 6, 3, 10, "Your moments beside what happened elsewhere within five years."),
    "places": ("timeline", "decades", "Places index", 9, 3, 20, "Your moments gathered by where they happened."),
    "strength": ("web", None, "Strength lens", 1, 2, 0, "How strong each cause link you confirmed is said to be."),
    "people": ("web", "strength", "People in common", 2, 2, 10, "People who appear in more than one of your moments."),
    "disputes": ("myth", None, "Disputes file", 1, 2, 0, "Where the sources you have met disagree."),
    "publishers": ("myth", "disputes", "Publisher lens", 3, 2, 10, "Who publishes the things you have found."),
    "register": ("myth", "publishers", "Restricted register", 5, 3, 35, "Every source behind what you have found, with the date it was read."),
    "writers": ("account", None, "Who was writing", 1, 2, 0, "Author, date and standpoint of the passages you weighed."),
    "silences": ("account", "writers", "Silences", 2, 2, 20, "What each passage you weighed leaves out."),
    "ledger": ("decision", None, "Crossroads ledger", 1, 2, 0, "Your choices beside what was chosen."),
    "workbench": ("practice", None, "Workbench log", 2, 2, 0, "How many of each exercise you have finished."),
}


def have(branch):
    if branch == "practice":
        return sum(progress.count(k) for k in progress.KINDS if k not in progress.NOT_UNDERSTANDING)
    key = {"timeline": "learned", "web": "threads", "myth": "sorted", "account": "judged", "decision": "decided"}[branch]
    return sum(len(_prog(set_id)[key]) for set_id in SET_ORDER)


def rank_of(total):
    return next(name for need, name in reversed(RANKS) if total >= need)


def points():
    return progress.understood()["total"] - sum(NODES[n][4] for n in S["tree"])


def blocked(node):
    """Why a node cannot be opened yet, or "" when it can."""
    branch, parent, _name, need, cost, reputation, _about = NODES[node]
    if parent and parent not in S["tree"]:
        return "Open \u201c%s\u201d first." % NODES[parent][2]
    if have(branch) < need:
        return "%s: %d of the %d needed." % (next(w for b, _t, w in BRANCHES if b == branch).capitalize(), have(branch), need)
    if progress.understood()["total"] < reputation:
        return "Needs the reputation of %s (%d things understood)." % (rank_of(reputation), reputation)
    if points() < cost:
        return "Needs %d points (you have %d)." % (cost, points())
    return ""


def _act_tree_unlock(req):
    node = req.get("node")
    if not isinstance(node, str) or node not in NODES:
        raise _Bad("No such branch.")
    if node in S["tree"]:
        return False
    if blocked(node):
        raise _Bad(blocked(node))
    S["tree"].add(node)
    return True


ACTIONS["tree_unlock"] = _act_tree_unlock


def view(_cset):
    total = progress.understood()["total"]
    branches = []
    for branch, title, words in BRANCHES:
        nodes = []
        for node, (b, parent, name, _need, cost, _rep, about) in NODES.items():
            if b == branch:
                why = "" if node in S["tree"] else blocked(node)
                nodes.append({"id": node, "parent": parent, "name": name, "about": about, "cost": cost, "why": why,
                              "state": "open" if node in S["tree"] else ("locked" if why else "ready"),
                              "depth": 0 if parent is None else (1 if NODES[parent][1] is None else 2)})
        branches.append({"name": title, "have": have(branch), "words": words, "nodes": nodes})
    nxt = next(((need, name) for need, name in RANKS if need > total), None)
    return {"tree": {"points": points(), "rank": rank_of(total), "branches": branches,
                     "next_rank": {"at": nxt[0], "name": nxt[1]} if nxt else None,
                     "open": len(S["tree"]), "total": len(NODES)}}


# ---- the views a node opens: each gives [{head, lines, sources}] from found material only -----------------------------


def _row(head, lines=(), sources=()):
    return {"head": head, "lines": list(lines), "sources": list(sources)}


def _found(cset):
    learned = _prog(cset.id)["learned"]
    return sorted((e for e in learned if e in cset.events), key=lambda e: event_key(cset.events[e]))


def _date(cset, event_id):
    return format_date(event_start_text(cset.events[event_id]))


def _claims(cset):
    """Claims the player has met: the date of every found moment and every statement sorted."""
    ids = [cset.date_claim(e)["id"] for e in _found(cset)] + sorted(_prog(cset.id)["sorted"])
    return [cset.claims[c] for c in dict.fromkeys(ids) if c in cset.claims]


def _passages(cset):
    judged = _prog(cset.id)["judged"]
    return [(a, x) for a in cset.accounts for x in a["passages"] if "%s/%s" % (a["id"], x["id"]) in judged]


def _lens_gaps(cset):
    events = _found(cset)
    return [_row("%s to %s" % (_date(cset, a), _date(cset, b)),
                 ["%d years between \u201c%s\u201d and \u201c%s\u201d." %
                  (year_of(cset.events[b]) - year_of(cset.events[a]), cset.events[a]["title"], cset.events[b]["title"])])
            for a, b in zip(events, events[1:])]


def _lens_decades(cset):
    by = {}
    for e in _found(cset):
        by.setdefault(year_of(cset.events[e]) // 10 * 10, []).append(cset.events[e]["title"])
    return [_row("The %ds: %d" % (d, len(t)), t) for d, t in sorted(by.items())]


def _lens_world(cset):
    events = _found(cset)
    out = []
    for e in events:
        if cset.events[e]["kind"] == "context":
            continue
        near = [o for o in events if cset.events[o]["kind"] == "context"
                and abs(year_of(cset.events[o]) - year_of(cset.events[e])) <= 5]
        if near:
            out.append(_row("%s (%s)" % (cset.events[e]["title"], _date(cset, e)),
                            ["Elsewhere: %s (%s)" % (cset.events[o]["title"], _date(cset, o)) for o in near]))
    return out


def _lens_places(cset):
    by = {}
    for e in _found(cset):
        place = cset.events[e].get("place")
        if place:
            by.setdefault(cset.places[place]["name"], []).append("%s (%s)" % (cset.events[e]["title"], _date(cset, e)))
    return [_row(name, lines) for name, lines in sorted(by.items())]


def _lens_strength(cset):
    out = []
    for rid in sorted(_prog(cset.id)["threads"]):
        r = cset.relation_by_id.get(rid)
        if r:
            claim = cset.claims[r["claim"]]
            out.append(_row("%s led to %s" % (cset.events[r["from"]]["title"], cset.events[r["to"]]["title"]),
                            ["Strength: %s." % r["strength"].replace("_", " "), claim["text"]],
                            cset.resolved_sources(claim)))
    return out


def _lens_people(cset):
    by = {}
    for e in _found(cset):
        for p in cset.events[e].get("people", []):
            by.setdefault(cset.people[p]["name"], []).append(cset.events[e]["title"])
    return [_row(name, lines) for name, lines in sorted(by.items()) if len(lines) > 1]


def _lens_disputes(cset):
    return [_row(c["text"], ["Another account: %s" % a for a in c["alternatives"]], cset.resolved_sources(c))
            for c in _claims(cset) if c.get("alternatives")]


def _lens_publishers(cset):
    by = {}
    for c in _claims(cset):
        for s in cset.resolved_sources(c):
            by.setdefault(s["institution"], set()).add(s["id"])
    return [_row(name, ["%d of the sources behind what you have found." % len(ids)])
            for name, ids in sorted(by.items(), key=lambda x: (-len(x[1]), x[0]))]


def _lens_register(cset):
    by = {}
    for c in _claims(cset):
        for s in cset.resolved_sources(c):
            by.setdefault(s["id"], dict(s, note=""))
    return [_row(s["title"], [], [s]) for s in sorted(by.values(), key=lambda s: (s["institution"], s["title"]))]


def _lens_writers(cset):
    return [_row("%s, on %s" % (x["author"], cset.events[a["event"]]["title"]),
                 ["Written: %s." % (format_date(x["written"]) if x.get("written") else "undated web page"), "Standpoint: %s." % x["vantage"].replace("-", " "), x["purpose_note"]])
            for a, x in _passages(cset)]


def _lens_silences(cset):
    return [_row("%s, on %s" % (x["author"], cset.events[a["event"]]["title"]),
                 ["Leaves out: %s." % p["label"] for p in a["points"] if p["id"] not in x["mentions"]]
                 or ["Mentions every point in this set."])
            for a, x in _passages(cset)]


def _lens_ledger(cset):
    out = []
    for d in cset.decisions:
        mine = _prog(cset.id)["decided"].get(d["id"])
        if mine:
            texts = {o["id"]: o["text"] for o in d["options"]}
            done = cset.claims[d["claims"]["choice"]]
            out.append(_row("%s, %s" % (d["who"], d["when"]),
                            ["You picked: %s" % texts.get(mine.get("picked"), "nothing recorded"), done["text"]],
                            cset.resolved_sources(done)))
    return out


def _lens_workbench(_cset):
    return [_row("%s: %d" % (progress.KIND_WORDS[k], progress.count(k))) for k in progress.KINDS if progress.count(k)]


def _read_lens(req):
    node = req.get("node")
    cset = _cur_set()
    if not isinstance(node, str) or node not in S["tree"] or cset is None:
        raise _Bad("Open that branch first.")
    return {"node": node, "name": NODES[node][2], "about": NODES[node][6], "rows": globals()["_lens_" + node](cset)}


READERS["lens"] = _read_lens


def saved():
    return {"tree": sorted(S["tree"])} if S["tree"] else {}


def merge(data):
    raw = data.get("tree") if isinstance(data.get("tree"), list) else []
    known = [n for n in NODES if n in raw]          # NODES lists every parent before its children
    for node in known:
        if NODES[node][1] is None or NODES[node][1] in S["tree"]:
            S["tree"].add(node)
