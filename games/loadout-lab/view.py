"""Loadout Lab -- turn the game into the plain dictionary the page draws. It reads the game and never changes it."""

import achievements
import calc
import challenges
import goals
import hints
import info
import parts
import render
import rigs
from parts import EMPTY, SLOTS, STAT_NAMES, STATS

PART_LIST = tuple({"slot": slot, "name": parts.SLOT_NAMES[slot], "parts": parts.PARTS[slot]} for slot in SLOTS)


def _words(stats):
    return ", ".join("%s %+d" % (STAT_NAMES[s], stats[s]) for s in STATS if stats[s]) or "No plain numbers"


def shelf():
    """The 24 parts in words. Never changes."""
    out = []
    for group in PART_LIST:
        rows = [{"id": p["id"], "name": p["name"], "tags": list(p["tags"]), "numbers": _words(p["stats"]), "note": p["note"]} for p in group["parts"]]
        out.append({"slot": group["slot"], "name": group["name"], "parts": rows})
    return out


def pair_rules():
    out = []
    for pair in parts.PAIRS:
        bits = ["%s x%g" % (STAT_NAMES[s], top / bottom) for s, (top, bottom) in pair.get("times", {}).items()]
        bits += ["%s %+d" % (STAT_NAMES[s], n) for s, n in pair.get("plus", {}).items()]
        text = "Two %s parts: %s." % (pair["tag"], ", ".join(bits))
        if "trio" in pair:
            text += " Three or more: %s." % ", ".join("%s x%g" % (STAT_NAMES[s], top / bottom) for s, (top, bottom) in pair["trio"].items())
        out.append({"tag": pair["tag"], "name": pair["name"], "text": text})
    return out


def _challenge(game):
    data = game.data
    cid, code = game.current, game.code()
    complete = parts.valid_code(code)
    shown = code != EMPTY * len(SLOTS) and (game.difficulty != "hard" or game.ran == (cid, code))
    why = []
    stats = calc.evaluate(code, data["rig"], why) if shown else None
    reqs = []
    for stat, op, n in data["req"]:
        row = {"stat": stat, "words": calc.req_words(stat, op, n), "have": None, "ok": None}
        if stats:
            row["have"] = stats[stat]
            row["ok"] = calc.meets(stats, ((stat, op, n),))
        reqs.append(row)
    filed = game.found.get(cid, [])
    swaps = None
    if game.difficulty == "easy":     # what the headline stat would be with each part swapped in
        swaps = [[calc.evaluate(code[:s] + str(n) + code[s + 1:], data["rig"])[data["head"]] for n in range(parts.PER_SLOT)] for s in range(len(SLOTS))]
    rows = calc.table(data["rig"])
    chapter = challenges.CHAPTER_OF[cid]
    best_mass = min((rows[c]["mass"] for c in filed), default=None)
    pairs = [{"name": pair["name"], "parts": names} for pair, names in calc.pairs_in(code)] if stats else []
    return {"id": cid, "name": data["name"], "brief": data["brief"], "chapter": chapter + 1, "chapter_name": challenges.CHAPTERS[chapter]["name"],
            "intro": challenges.CHAPTERS[chapter]["intro"], "number": int(cid.split("w")[1]), "rig_name": rigs.RIGS[data["rig"]]["name"],
            "rig_line": rigs.line(data["rig"]), "head": data["head"], "head_name": STAT_NAMES[data["head"]], "req": reqs,
            "bench": [-1 if ch == EMPTY else int(ch) for ch in code], "code": code, "complete": complete,
            "build_name": parts.build_name(code) if complete else "", "stats": stats, "why": why, "pairs": pairs,
            "art": render.rover(code, "Your build: %s." % (parts.build_name(code) or "nothing yet")),
            "passes": data["passes"], "filed": len(filed), "passed": bool(filed), "par": data["par"], "best_mass": best_mass,
            "on_file": code in filed, "stamped": cid in game.broken,
            "broken_name": parts.build_name(data["broken"]) if cid in game.broken else "", "swaps": swaps, "hint": _hint(game),
            "clue": hints.broken_clue(data) if cid in game.clues else ""}


def _hint(game):
    rung = game.rungs.get(game.current, 0)
    out = {"rung": rung, "nudge": "", "hint": "", "answer": "", "ghost": None}
    if not rung:
        return out
    data = game.data
    out["nudge"] = hints.nudge(data)
    if rung >= 2:
        slot, part = hints.hint_part(data, game.code())
        out["hint"] = "Try the %s in the %s slot." % (parts.PARTS[SLOTS[slot]][part]["name"], parts.SLOT_NAMES[SLOTS[slot]])
        out["ghost"] = {"slot": slot, "part": part}
    if rung >= 3:
        out["answer"] = "%s pass." % parts.build_name(hints.answer(data))
    return out


def _chapters(game):
    out = []
    for i, chapter in enumerate(challenges.CHAPTERS):
        opened = game.open_chapter(i)
        rows = []
        for n, c in enumerate(chapter["challenges"]):
            filed = len(game.found.get(c["id"], ()))
            rows.append({"id": c["id"], "number": n + 1, "name": c["name"], "passed": bool(filed), "filed": filed, "passes": c["passes"],
                         "stamped": c["id"] in game.broken, "open": opened or bool(filed), "current": c["id"] == game.current})
        out.append({"number": i + 1, "name": chapter["name"], "open": opened, "need": "" if opened else game.need(i), "challenges": rows,
                    "done": game.passed_in(i), "total": len(rows)})
    return out


def _used_parts(game):
    """For the Parts Shelf: how many filed builds hold each part, and whether it has been run."""
    count = {}
    for codes in game.found.values():
        for code in codes:
            for part in parts.parts_of(code):
                count[part["id"]] = count.get(part["id"], 0) + 1
    return {pid: {"filed": count.get(pid, 0), "run": pid in game.used or pid in count} for pid in parts.BY_PART_ID}


def build(game, message="", ok=True, remark=""):
    facts = game.facts()
    out = {"ok": ok, "message": message, "remark": remark, "difficulty": game.difficulty, "challenge": _challenge(game), "chapters": _chapters(game),
           "totals": {"passed": facts["passed"], "total": challenges.TOTAL, "percent": int(100 * facts["passed"] / challenges.TOTAL),
                      "builds": facts["builds"], "builds_total": challenges.PASS_TOTAL, "broken": len(game.broken), "parts": facts["used"],
                      "complete": sum(1 for c, v in game.found.items() if len(v) >= challenges.BY_ID[c]["passes"]),
                      "runs": game.tally["runs"], "swaps": game.tally["swaps"]},
           "book": {cid: list(codes) for cid, codes in game.found.items()}, "shelf": shelf(), "pair_rules": pair_rules(), "icons": render.icons(),
           "used_parts": _used_parts(game), "goals": goals.next_goals(facts), "info": info.view(), "achievements": achievements.view(facts),
           "achievements_summary": achievements.summary(facts)}
    return out
