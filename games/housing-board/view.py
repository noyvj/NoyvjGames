"""Housing Board -- builds the one reply the page draws: the round, the five voices, the Case Book, stats, goals, the suggestion ladder and
achievements. Plain dicts only; no DOM."""

import achievements
import art
import goals
import hints
import info
import people
import rounds
import rules
from homes import RENT_WORDS
from voices import NAMES, NOTE_AT, NOTES, VOICE_IDS, WHO, rule_text

LETTERS = "ABCDE"
_info = info.view()


def facts(s):
    return achievements.facts(s.stamps, s.met(), s.board(), s.tally, s.fair)


def _households(round_, plan):
    where = {who: home["id"] for home in round_["homes"] for who in [plan.get(home["id"])] if who}
    letters = {home["id"]: LETTERS[i] for i, home in enumerate(round_["homes"])}
    out = []
    for h in round_["households"]:
        home = where.get(h["id"], "")
        out.append({"id": h["id"], "name": h["name"], "who": h["who"], "people": h["people"], "beds": h["beds"], "step": h["step"],
                    "anchor": h["anchor"], "anchor_name": people.PLACES[h["anchor"]], "rent": h["rent"], "rent_word": RENT_WORDS[h["rent"]],
                    "months": h["months"], "need": h["need"], "need_word": rules.NEED_WORDS[h["need"]], "home": home,
                    "letter": letters.get(home, ""), "svg": art.portrait(h["id"])})
    return out


def _homes(round_, plan, ghost):
    names = {h["id"]: h["name"] for h in round_["households"]}
    out = []
    for i, home in enumerate(round_["homes"]):
        who = plan.get(home["id"], "")
        suggested = ghost.get(home["id"], "")
        out.append({"id": home["id"], "letter": LETTERS[i], "name": home["name"], "street": home["street"], "beds": home["beds"],
                    "step": home["step"], "near": [people.PLACES[p] for p in home["near"]], "rent": home["rent"], "rent_word": RENT_WORDS[home["rent"]],
                    "held": home["id"] in round_["held"], "who": who, "who_name": names.get(who, ""),
                    "ghost": suggested if suggested != who else "", "ghost_name": names.get(suggested, "") if suggested != who else "",
                    "svg": art.floor_plan(home)})
    return out


def _voices(s, round_, result):
    heard = s.heard.get(round_["id"], [])
    out = []
    for v in VOICE_IDS:
        level, reason = result["voices"][v]
        out.append({"id": v, "name": NAMES[v], "who": WHO[v], "level": level, "word": rules.LEVEL_WORDS[level], "mark": rules.LEVEL_MARKS[level],
                    "reason": reason, "rule": rule_text(v, round_["chapter"]), "heard": v in heard})
    return out


def _chapters(s):
    done = s.done()
    out = []
    for i, chapter in enumerate(rounds.CHAPTERS):
        open_ = rounds.is_open(i, done)
        lock = "" if open_ else "Opens when %d rounds of %s are settled." % (rounds.NEED_TO_OPEN, rounds.CHAPTERS[i - 1]["name"])
        out.append({"name": chapter["name"], "intro": chapter["intro"], "open": open_, "lock": lock,
                    "done": rounds.settled_in(i, done), "total": len(chapter["rounds"]),
                    "rounds": [{"id": r["id"], "name": r["name"], "stamp": s.stamps.get(r["id"], 0),
                                "mark": rules.STAMP_MARKS[s.stamps.get(r["id"], 0)],
                                "stamp_name": rules.STAMP_NAMES[s.stamps.get(r["id"], 0)]} for r in chapter["rounds"]]})
    return out


def _casebook(s, met, board):
    households = [{"id": h, "name": people.PEOPLE[h]["name"], "who": people.PEOPLE[h]["who"], "met": h in met,
                   "notes": list(people.PEOPLE[h]["lines"][:min(met.get(h, 0), 3)]), "svg": art.portrait(h) if h in met else ""}
                  for h in people.IDS]
    members = [{"id": v, "name": NAMES[v], "who": WHO[v], "rounds": board[v],
                "notes": [NOTES[v][i] for i, need in enumerate(NOTE_AT) if board[v] >= need]} for v in VOICE_IDS]
    return {"households": households, "board": members, "town": art.town(s.stamps)}


def build(s, difficulty, message, ok):
    round_ = rounds.BY_ID[s.current]
    plan = s.plan()
    result = rules.judge(round_, plan)
    top = hints.TOP_RUNG[difficulty]
    rung = min(s.rungs.get(s.current, 0), top)
    hint = hints.build(round_, plan, rung)
    ghost = hint.pop("ghost")
    hint.update(rung=rung, limit=top)
    met, board = s.met(), s.board()
    f = achievements.facts(s.stamps, met, board, s.tally, s.fair)
    stamp = result["stamp"]
    best = s.stamps.get(s.current, 0)
    spare = None
    if round_["chapter"] >= 3:
        by_id = {h["id"]: h for h in round_["households"]}
        used = rules.spare_rooms([(home, by_id[plan[home["id"]]]) for home in round_["homes"] if home["id"] in plan])
        spare = {"used": used, "allowed": round_["spare"]}
    return {
        "ok": ok, "message": message,
        "round": {"id": s.current, "name": round_["name"], "chapter": round_["chapter"], "chapter_name": rounds.CHAPTERS[round_["chapter"]]["name"],
                  "number": rounds.ORDER.index(s.current) + 1, "star": round_["star"], "placed": len(plan), "stamp": stamp,
                  "stamp_name": rules.STAMP_NAMES[stamp], "stamp_mark": rules.STAMP_MARKS[stamp], "best": best,
                  "best_name": rules.STAMP_NAMES[best], "spare": spare, "households": _households(round_, plan),
                  "homes": _homes(round_, plan, ghost), "voices": _voices(s, round_, result)},
        "hint": hint, "chapters": _chapters(s),
        "totals": {"settled": f["settled"], "good": f["good"], "common": f["common"], "total": rounds.TOTAL, "met": len(met),
                   "people": len(people.IDS), "tally": s.tally, "resets": s.resets},
        "casebook": _casebook(s, met, board), "goals": goals.view(f), "info": _info, "achievements": achievements.view(f),
        "achievements_summary": achievements.summary(f),
    }
