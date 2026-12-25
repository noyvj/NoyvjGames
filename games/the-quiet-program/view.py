"""The Quiet Program -- everything the page draws, as plain data. It reads the Game and changes nothing."""

import achievements
import evenings
import fragments
import goals
import hints
import info
import net
import plan
import render
import story
import wick


def _plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def _listed(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def event_words(event):
    kind = event["type"]
    if kind == "lost":
        return "Wick lost your first line (%s)." % hints.line_words(event["line"], 2)
    if kind == "ignored":
        _k, mid, _s, _d, link = plan.parse(event["line"])
        return "Wick looked past the %s line, so %s stayed." % (net.link_name(link), mid)
    if kind == "move":
        how = "A copy of %s crossed" % event["msg"] if event["copy"] else "%s went" % event["msg"]
        return "%s from %s to %s." % (how, net.name(event["from"]), net.name(event["to"]))
    if kind == "wander":
        return "Nothing was moving, so Wick sent %s to %s on its own." % (event["msg"], net.name(event["to"]))
    if kind == "arrive":
        return "%s reached %s." % (event["msg"], net.name(event["to"]))
    return "%s reached %s, too late." % (event["msg"], net.name(event["to"]))


def history(ev, beats):
    state, out = plan.start(ev), []
    for n, lines in enumerate(beats):
        state, events = plan.play(ev, state, lines)
        words = [event_words(e) for e in events] or ["A quiet beat."]
        if state[4]:
            words.append("Wick is saying it again: %s fewer next beat." % _plural(state[4], "line"))
        out.append({"beat": n + 1, "words": " ".join(words)})
    return out


def _tags(ev, state, pending, level):
    """What will happen to each pending line, as much as the difficulty shows."""
    tags = ["" for _ in pending]
    if level == "hard" or plan.finished(ev, state):
        return tags, ""
    after, events = plan.play(ev, state, pending)
    for event in events:
        if event["type"] == "lost":
            tags[0] = "Wick would lose this"
        elif event["type"] == "ignored":
            tags[pending.index(event["line"])] = "Wick would look past this"
    if level != "easy":
        return tags, ""
    words = [event_words(e) for e in events] or ["Nothing would move."]
    if after[4]:
        words.append("Wick would say it again: %s fewer next beat." % _plural(after[4], "line"))
    return tags, "If you send this beat now: " + " ".join(words)


def _messages(ev, state):
    out = []
    for mid, places in zip(ev.ids, state[0]):
        msg = ev.msgs[mid]
        left = [d for d in msg["to"] if (mid, d) not in state[1]]
        if not left:
            status = "Arrived."
        elif state[2] > ev.by(mid):
            status = "Too late for %s tonight." % _listed([net.name(d) for d in left])
        else:
            status = "Waiting at %s. For %s, by beat %d." % (
                _listed([net.name(p) for p in places]), _listed([net.name(d) for d in left]), ev.by(mid))
        out.append({"id": mid, "text": msg["text"], "status": status, "done": not left, "urgent": ev.by(mid) < ev.beats,
                    "from": net.name(msg["from"]), "to": _listed([net.name(d) for d in msg["to"]]), "by": ev.by(mid)})
    return out


def _choices(ev, state, pending):
    """The advice buttons: one group per message still wanted, then Remember this and the nudge."""
    groups = []
    over = plan.finished(ev, state)

    def button(token, label):
        return {"token": token, "label": label, "off": plan.refusal(ev, state, pending, token)}

    for mid, places in zip(ev.ids, state[0]):
        wanted = [d for d in ev.msgs[mid]["to"] if (mid, d) not in state[1]]
        if over or (not wanted and "shy" not in ev.faults):
            continue
        buttons = []
        for src in places:
            for dst, _link in ev.near[src]:
                pair = "%s>%s" % (src, dst)
                start = "%s to " % net.name(src) if len(places) > 1 else "to "
                buttons.append(button("s:%s:%s" % (mid, pair), start + net.name(dst)))
                if len(ev.msgs[mid]["to"]) == 2 and len(places) == 1 and len(wanted) == 2:
                    buttons.append(button("c:%s:%s" % (mid, pair), "two copies to " + net.name(dst)))
        groups.append({"msg": mid, "title": "Message %s" % mid, "buttons": buttons})
    extras = []
    if not over:
        if "forgets" in ev.faults:
            extras.append(button("r", "Remember this"))
        if ev.ignored:
            extras.append(button("n:" + ev.ignored, "Nudge the %s line" % net.link_name(ev.ignored)))
    return groups, extras


def _result(game, ev, state):
    if not plan.finished(ev, state):
        return None
    grade = plan.grade(ev, state)
    used = plan.lines_in(game.beats())
    number = evenings.ORDER.index(ev.id)
    if grade == "delivered":
        reply, head = ev.data["thanks"], "Delivered"
        note = "Everything arrived, with %s (the fewest possible is %d)." % (_plural(used, "advice line"), ev.data["par"])
    elif grade == "mostly":
        reply, head = story.MOSTLY[number % len(story.MOSTLY)], "Mostly delivered"
        note = "%d of %d addresses reached." % (len(state[1]), len(ev.wanted))
    else:
        reply, head = story.QUIET[number % len(story.QUIET)], "A quiet evening"
        note = "No message arrived this time."
    return {"grade": grade, "title": head, "reply": reply, "note": note, "short": ev.id in game.short,
            "fragment": fragment(number) if grade == "delivered" else None}


def fragment(index):
    fid, title, text, kind = fragments.FRAGMENTS[index]
    return {"id": fid, "title": title, "text": text, "icon": render.keepsake(kind)}


def evening(game):
    ev, state, pending = game.evening, game.state(), game.pending()
    data = ev.data
    number = evenings.ORDER.index(ev.id)
    chapter = evenings.CHAPTER_OF[ev.id]
    over = plan.finished(ev, state)
    beat = state[2]
    box = render.frame(ev.nodes)
    stations = []
    for n in ev.nodes:
        wants = [mid for mid, dst in ev.wanted if dst == n and (mid, dst) not in state[1]]
        got = [mid for mid, dst in ev.wanted if dst == n and (mid, dst) in state[1]]
        stations.append(dict(render.shares(n, box, 16), id=n, name=net.name(n), wants=wants, got=got))
    envelopes = []
    for mid, places in zip(ev.ids, state[0]):
        for k, node in enumerate(places):
            done = (mid, node) in state[1]
            envelopes.append(dict(render.shares(node, box, -16), key="%s:%s:%d" % (ev.id, mid, k), msg=mid, done=done, node=net.name(node)))
    tags, preview = _tags(ev, state, pending, game.difficulty)
    groups, extras = _choices(ev, state, pending)
    faults = []
    for key in wick.ORDER:
        if key in ev.faults:
            name, rule = wick.FAULTS[key]
            if key == "ignores":
                rule = rule % net.link_name(ev.ignored)
            faults.append({"id": key, "name": name, "rule": rule})
    held = state[4]
    label = "Tonight's net: %d stations. " % len(ev.nodes) + " ".join(
        "%s is %s." % (net.link_name(link), {"open": "working", "flaky": "flickering", "down": "broken"}[ev.links[link]]) for link in ev.order)
    mood = wick.mood(len(state[1]), len(ev.wanted))
    result = _result(game, ev, state)
    return {
        "id": ev.id, "name": data["name"], "number": number % 6 + 1, "chapter": chapter + 1,
        "chapter_name": evenings.CHAPTERS[chapter]["name"], "intro": evenings.CHAPTERS[chapter]["intro"], "home": net.name(data["at"]),
        "beat": beat, "beats": ev.beats, "over": over, "hold": ev.hold, "room": plan.capacity(ev, state), "repeating": held,
        "used": plan.lines_in([pending]), "par": data["par"], "kept": ev.id in game.won, "grade": game.grade_of(ev.id),
        "hello": data["hello"], "mood": mood, "faults": faults, "clear_note": "" if faults else wick.CLEAR_HEADED,
        "remembering": state[3], "messages": _messages(ev, state), "svg": render.net_svg(ev, beat, label), "ratio": round(box[2] / box[3], 3),
        "stations": stations, "envelopes": envelopes, "groups": groups, "extras": extras,
        "pending": [{"token": t, "words": hints.line_words(t, 2), "tag": tag, "cost": plan.cost(t)} for t, tag in zip(pending, tags)],
        "preview": preview, "history": history(ev, game.beats()), "result": result,
        "hint": hints.rungs(ev, state, game.route_from(state) if game.rungs.get(ev.id) and not over else None, game.rungs.get(ev.id, 0)),
    }


def chapters(game):
    out = []
    for n, chapter in enumerate(evenings.CHAPTERS):
        rows = [{"id": e["id"], "number": i + 1, "name": e["name"], "grade": game.grade_of(e["id"]), "current": e["id"] == game.current}
                for i, e in enumerate(chapter["evenings"])]
        out.append({"number": n + 1, "name": chapter["name"], "evenings": rows, "kept": sum(1 for r in rows if r["grade"]),
                    "delivered": sum(1 for r in rows if r["grade"] == "delivered")})
    return out


def harrow(game):
    delivered = game.delivered()
    lit = game.lit()
    stations = []
    for node in net.ORDER:
        here = [i for i in evenings.ORDER if evenings.BY_ID[i]["at"] == node]
        found = next((evenings.ORDER.index(i) for i in here if i in delivered), None)
        stations.append({"name": net.name(node), "lit": node in lit, "found": fragments.FRAGMENTS[found][1] if found is not None else "",
                         "waiting": [evenings.BY_ID[i]["name"] for i in here if i not in delivered]})
    label = "Map of the Harrow Net: %d of %d stations lit." % (len(lit), len(net.ORDER))
    return {"svg": render.map_svg(lit, label), "stations": stations, "lit": len(lit), "total": len(net.ORDER)}


def archive(game):
    held = game.fragments()
    out = []
    for n, (fid, _title, _text, _kind) in enumerate(fragments.FRAGMENTS):
        if fid in held:
            out.append(dict(fragment(n), kept=True))
        else:
            out.append({"id": fid, "kept": False, "need": fragments.how_to_get(n + 1, evenings.NAMES)})
    return {"items": out, "kept": len(held), "total": fragments.TOTAL}


def quiet(game):
    hours = [{"n": h["n"], "name": h["name"], "heard": h["n"] in game.hours, "lines": [{"who": w, "text": t} for w, t in h["lines"]]}
             for h in story.QUIET_HOURS]
    unlocked = game.grade_of(evenings.LAST) == "delivered"
    ends = [{"id": i, "name": name, "about": about, "seen": i in game.endings, "text": list(text) if unlocked and i in game.endings else []}
            for i, name, about, text in story.ENDINGS]
    need = "" if unlocked else "Deliver everything on “%s”, the last Evening of the Last Ring, to choose how things end." % evenings.BY_ID[evenings.LAST]["name"]
    return {"hours": hours, "endings": ends, "open": unlocked, "need": need}


def build(game, message="", ok=True):
    facts = game.facts()
    kept = len(game.won)
    lit = len(game.lit())
    return {"ok": ok, "message": message, "difficulty": game.difficulty, "evening": evening(game), "chapters": chapters(game),
            "totals": {"kept": kept, "total": evenings.TOTAL, "percent": int(100 * kept / evenings.TOTAL), "delivered": len(game.delivered()),
                       "fragments": facts["fragments"], "fragments_total": fragments.TOTAL, "lit": lit, "stations": len(net.ORDER),
                       "beats": game.tally["beats"], "backs": game.tally["backs"], "restores": game.tally["restores"]},
            "harrow": harrow(game), "archive": archive(game), "quiet": quiet(game), "goals": goals.next_goals(facts), "info": info.view(),
            "achievements": achievements.view(facts), "achievements_summary": achievements.summary(facts)}
