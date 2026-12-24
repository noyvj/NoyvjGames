"""Heist Committee -- the planning screen's live checks: which requirements the plan covers, which actions are
missing what they need, which cells are long shots, which crew clash. Plain text, never blocks the player."""

import bots
import engine
from engine import LANES


def _slot_label(content, crew, slot):
    return "%s's %s in beat %d" % (crew[slot["lane"]]["short"], slot["action"]["name"], slot["start"] + 1)


def planned_requirements(content, target_id, crew_ids, plan):
    """Walk the requirements the way the engine does, assuming every action works. Returns a list of
    {id, label, optional, met, slot (lane/start/end) or None, action ids}."""
    target = content.targets[target_id]
    n = len(target["beats"])
    clean = engine.clean_plan(content, plan, n)
    slots_by_lane, _ = engine.build_slots(content, clean, n)
    done = {}
    used = set()
    out = []
    for req in target["requirements"]:
        lo, hi = req["window"]
        found = None
        best = None
        for lane in range(LANES):
            for slot in slots_by_lane[lane]:
                if slot["action"]["id"] not in req["actions"] or slot["truncated"] or (lane, slot["start"]) in used:
                    continue
                if not (lo <= slot["start"] + 1 <= hi):
                    continue
                if any(d not in done or done[d] >= slot["start"] for d in req.get("needs_done", [])):
                    continue
                if best is None or slot["start"] < best["start"]:
                    best = slot
        if best:
            found = {"lane": best["lane"], "start": best["start"], "end": best["end"], "action": best["action"]["id"]}
            done[req["id"]] = best["end"]
            used.add((best["lane"], best["start"]))
        out.append({"id": req["id"], "label": req["label"], "optional": bool(req.get("optional")), "met": bool(found),
                    "slot": found, "actions": list(req["actions"]), "window": list(req["window"]),
                    "needs_done": list(req.get("needs_done", [])), "value": req.get("value", 0), "final": bool(req.get("final"))})
    return out


def _names(content, ids):
    return " or ".join(content.actions[a]["name"] for a in ids)


def check(content, target_id, crew_ids, plan, gear_ids=(), relations=None, hidden_quirks=()):
    """Returns (messages, preview, pairs). messages: list of {level, text, lane, beat}."""
    target = content.targets[target_id]
    n = len(target["beats"])
    clean = engine.clean_plan(content, plan, n)
    crew = [content.crew[i] for i in crew_ids]
    preview = engine.preview(content, target_id, crew_ids, clean, gear_ids, relations, hidden_quirks)
    pairs = engine.pair_preview(content, target_id, crew_ids, clean, relations, hidden_quirks)
    slots_by_lane, occ = engine.build_slots(content, clean, n)
    messages = []
    planned = planned_requirements(content, target_id, crew_ids, clean)
    any_cell = any(cell for lane in clean["lanes"] for cell in lane)
    if not any_cell:
        messages.append({"level": "info", "text": "The plan is empty. Pick an action below, then tap a cell in the timeline.",
                         "lane": None, "beat": None})
    for item in planned:
        lo, hi = item["window"]
        where = "beat %d" % lo if lo == hi else "beats %d to %d" % (lo, hi)
        if item["met"]:
            slot = item["slot"]
            who = crew[slot["lane"]]["short"]
            messages.append({"level": "ok", "text": "%s: %s's %s, beat %d." % (
                item["label"], who, content.actions[slot["action"]]["name"], slot["start"] + 1),
                "lane": slot["lane"], "beat": slot["start"]})
        else:
            deps = [r["label"] for r in planned if r["id"] in item["needs_done"] and not r["met"]]
            tail = " It also waits on: %s." % ", ".join(deps) if deps else ""
            level = "info" if item["optional"] else "warn"
            messages.append({"level": level, "text": "%s: needs %s starting in %s, and nobody is planned for it.%s" % (
                item["label"], _names(content, item["actions"]), where, tail), "lane": None, "beat": None})
    for lane in range(LANES):
        for slot in slots_by_lane[lane]:
            action = slot["action"]
            if action["kind"] not in ("task", "support"):
                continue
            label = _slot_label(content, crew, slot)
            if slot["truncated"]:
                messages.append({"level": "warn", "text": "%s needs %d beats but the timeline ends." % (label, action["duration"]),
                                 "lane": lane, "beat": slot["start"]})
            for need in action.get("needs", []):
                missing = []
                for b in range(slot["start"], slot["end"] + 1):
                    provided = any(occ[o][b] and occ[o][b]["action"]["kind"] == "support"
                                   and need in occ[o][b]["action"].get("provides", []) for o in range(LANES))
                    if not provided:
                        missing.append(b)
                if missing:
                    when = "beat %d" % (missing[0] + 1) if len(missing) == 1 else "beats %s" % " and ".join(str(b + 1) for b in missing)
                    messages.append({"level": "warn", "text": "%s needs a %s in %s: no Lookout planned then." % (
                        label, content.tag_label(need).lower(), when), "lane": lane, "beat": missing[0]})
            info = preview[lane].get(slot["start"])
            if info and info["word"] in (engine.LONG, engine.NONE):
                bad = [p for p in info["parts"][1:] if p[1] < 0]
                why = "; ".join("%s %+d" % (p[0], p[1]) for p in bad[:3]) or "low skill"
                word = "a long shot" if info["word"] == engine.LONG else "very unlikely"
                messages.append({"level": "warn", "text": "%s is %s (%s)." % (label, word, why), "lane": lane,
                                 "beat": slot["start"]})
    for pair in pairs:
        if pair["value"] < 0:
            messages.append({"level": "warn", "text": "Clash in beat %d: %s" % (pair["beat"] + 1, pair["text"]),
                             "lane": pair["lane"], "beat": pair["beat"]})
        elif pair["value"] > 0:
            messages.append({"level": "info", "text": "Beat %d: %s (a small bonus)." % (pair["beat"] + 1, pair["text"]),
                             "lane": pair["lane"], "beat": pair["beat"]})
    return messages, preview, pairs


_WHEN = {"same_beat": "working the same beat", "neighbour_lane": "in neighbouring lanes in the same beat",
         "adjacent_beat": "in beats next to each other"}


def ties(content, crew_ids, relations, known_quirks):
    """R4-HCPC-10: every clash, friendship and coaching pair among these crew, for seating them. A pair that only
    exists because of a quirk nobody has seen yet is left out, so nothing hidden is given away."""
    out = []

    def seen(cid, selector):
        kind, _, value = selector.partition(":")
        member = content.crew[cid]
        return kind != "trait" or value == member.get("trait") or (value == member.get("quirk") and cid in known_quirks)

    def add(a, b, kind, text):
        out.append({"a": a, "b": b, "kind": kind, "text": text})

    ids = list(crew_ids)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            first, second = content.crew[a], content.crew[b]
            names = (first["short"], second["short"])
            relation = relations.get("|".join(sorted((a, b))))
            if relation == "friends":
                add(a, b, "friends", "%s and %s are friends: a little better working the same beat." % names)
            elif relation == "feud" or b in first.get("rival_of", []) or a in second.get("rival_of", []):
                add(a, b, "clash", "%s and %s do not get along: worse, and noisy, working the same beat." % names)
            for x, y in ((a, b), (b, a)):
                member, other = content.crew[x], content.crew[y]
                if y in member.get("mentor_of", []):
                    add(x, y, "mentor", "%s coaches %s: a little better working the same or the next beat."
                        % (member["short"], other["short"]))
                for rule in content.pair_rules:
                    if engine._matches(content, member, rule["a"]) and engine._matches(content, other, rule["b"]) \
                            and seen(x, rule["a"]) and seen(y, rule["b"]):
                        effect = rule["effect"]
                        bad = effect.get("margin", 0) < 0 or "noise" in effect.get("emits", [])
                        line = rule["line"].replace("{a}", member["short"]).replace("{b}", other["short"])
                        add(x, y, "clash" if bad else "friends", "%s Only when %s." % (line, _WHEN[rule["geometry"]]))
    return out


def chain_notes(content, action, start, span, known_ids):
    """R4-HCPC-1: what this action could set off, as plain sentences. Only trouble the player already knows about
    (scouted or met before) is named, so the card never gives away more than the case file."""
    good = list(action.get("emits_success", []))
    bad = list(action.get("emits_fail", []))
    noise = int(action.get("noise", 0))
    if noise >= 2 and "noise" not in good:
        good.append("noise")
    if noise >= 1 and "noise" not in bad:
        bad.append("noise")
    out = []
    for when, tags in (("Doing it", good), ("If it goes badly", [t for t in bad if t not in good])):
        for tag in tags:
            names = []
            for cid in known_ids:
                comp = content.complications[cid]
                wanted = list(comp.get("requires", [])) + list(comp.get("requires_any", []))
                lo, hi = comp["beats"]
                if tag in wanted and hi >= start + 1 and lo <= start + span + 1:
                    names.append(comp["name"])
            if names:
                out.append("%s raises %s, which could set off: %s." % (when, content.tag_label(tag).lower(), ", ".join(names)))
    return out


def _sketch(content, crew_ids, plan):
    """A plan in words, one sentence per crew member with anything to do."""
    out = []
    for lane in range(LANES):
        cells = plan["lanes"][lane]
        steps = ["beat %d %s" % (b + 1, content.actions[c]["name"]) for b, c in enumerate(cells)
                 if c and (b == 0 or cells[b - 1] != c or c == "lookout")]
        if steps:
            out.append("%s: %s." % (content.crew[crew_ids[lane]]["short"], ", ".join(steps)))
    return " ".join(out)


def ladder(content, target_id, crew_ids, plan, messages, seed):
    """QI-54: the graded hint (shared/hint-ladder.js) for the plan on screen: a nudge, a hint, then one full plan
    that covers the job. Built from the crew's skills and the job's steps only, never from hidden trouble or quirks."""
    example = bots.greedy_plan(content, target_id, crew_ids, standby=False)
    mine = planned_requirements(content, target_id, crew_ids, plan)
    theirs = {r["id"]: r for r in planned_requirements(content, target_id, crew_ids, example)}
    missing = [r for r in mine if not r["met"] and not r["optional"]]
    if missing:
        first = missing[0]
        nudge = "Start with a step nobody is planned for yet: %s. The checklist says when it has to begin." % first["label"].lower()
        slot = theirs[first["id"]]["slot"]
        if slot:
            action = content.actions[slot["action"]]
            hint = "%s could do %s in beat %d%s." % (content.crew[crew_ids[slot["lane"]]]["short"], action["name"],
                                                    slot["start"] + 1, ", with a Lookout beside them" if action.get("needs") else "")
        else:
            hint = "This crew finds that step hard: try %s in the beats the checklist names." % _names(content, first["actions"])
    else:
        nudge = "Every step of the job is covered. Now look for warnings: a missing Lookout or a long shot is where it goes wrong."
        warns = [m["text"] for m in messages if m["level"] == "warn"]
        hint = warns[0] if warns else "Give anyone standing idle a Standby for a kind of trouble you scouted."
    short = [r["label"] for r in theirs.values() if not r["met"] and not r["optional"]]
    answer = "One plan that works, among others. %s %s" % (
        _sketch(content, crew_ids, example),
        "It still leaves out: %s." % ", ".join(short) if short else "Anyone left idle can stand by for scouted trouble.")
    return {"id": "heist:%s:%s:%s" % (target_id, seed, "-".join(crew_ids)), "nudge": nudge, "hint": hint, "answer": answer}
