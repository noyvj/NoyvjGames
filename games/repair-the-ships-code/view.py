"""Repair the Ship's Code: the whole picture the page draws, built from the engine's state. The page never works anything out for itself."""

import achievements
import bestiary
import check
import hints
import info
import levels
import tokens
from levelkit import SHOWN


def ship(state):
    out = []
    for chapter in levels.CHAPTERS:
        modules = []
        for lv in chapter["levels"]:
            modules.append({"id": lv["id"], "number": levels.NUMBER_OF[lv["id"]], "title": lv["title"], "fixed": lv["id"] in state["fixed"],
                            "current": lv["id"] == state["current"]})
        out.append({"id": chapter["id"], "name": chapter["name"], "blurb": chapter["blurb"], "modules": modules,
                    "fixed": sum(1 for m in modules if m["fixed"])})
    return out


def _status(row):
    if row is None:
        return "none"
    if row["skipped"]:
        return "skipped"
    if row["ok"]:
        return "pass"
    return "error" if row["error"] else "fail"


def _test_row(lv, i, row):
    args, expected = lv["tests"][i]
    return {"i": i, "call": check.call_words(lv["func"], args), "expected": check.shown(expected), "status": _status(row),
            "got": row["got"] if row and row["got"] is not None else "", "error": row["error"] if row else None}


def tests_view(lv, result):
    rows = result["tests"] if result else [None] * len(lv["tests"])
    shown = [_test_row(lv, i, rows[i]) for i in range(SHOWN)]
    hidden = list(range(SHOWN, len(lv["tests"])))
    passed = sum(1 for i in hidden if rows[i] and rows[i]["ok"])
    first_bad = next((i for i in hidden if rows[i] and not rows[i]["ok"] and not rows[i]["skipped"]), None)
    extra = None
    if first_bad is not None and all(r["status"] == "pass" for r in shown):
        extra = _test_row(lv, first_bad, rows[first_bad])          # the shown tests are green, so one failing extra case is shown to work from
    return {"tests": shown, "hidden": {"total": len(hidden), "passed": passed, "ran": bool(result) and not result["error"], "first": extra}}


def level_view(state, result, stale):
    lid = state["current"]
    lv = levels.BY_ID[lid]
    code = state["code"].get(lid, lv["code"])
    helpers = levels.helper_code(lid)
    chapter = levels.CHAPTERS[levels.CHAPTER_OF[lid]]
    out = {"id": lid, "chapter": chapter["name"], "number": levels.NUMBER_OF[lid], "title": lv["title"], "system": lv["system"], "func": lv["func"],
           "code": code, "changed": code != lv["code"], "lines": tokens.segments(code, helpers), "blocks": tokens.blocks(code, lv["choices"]),
           "helpers": helpers, "fixed": lid in state["fixed"], "note": lv["note"] if lid in state["fixed"] else "",
           "bug": bestiary.NAMES[lv["bug"]] if lid in state["fixed"] else "", "stale": bool(result) and stale,
           "afterward": info.afterward(lid) if lid in state["fixed"] else None,
           "syntax": result["error"] if result else None, "output": result["output"] if result else ""}
    out.update(tests_view(lv, result))
    return out


def stats(state):
    green = sum(len(levels.BY_ID[lid]["tests"]) if lid in state["fixed"] else state["green"].get(lid, 0)
                for lid in set(state["fixed"]) | set(state["green"]))
    return {"fixed": len(state["fixed"]), "total": levels.TOTAL, "percent": 100 * len(state["fixed"]) // levels.TOTAL, "green": green,
            "green_total": sum(len(lv["tests"]) for lv in levels.ALL), "kinds": len(bestiary.met(state["fixed"], levels.BY_ID)),
            "kinds_total": len(bestiary.KINDS), "runs": state["tally"]["runs"]}


def build(state, result, stale, message, ok, difficulty="normal"):
    lid = state["current"]
    lv = levels.BY_ID[lid]
    facts = achievements.facts(state)
    rung = state["attempt"].get(lid, {}).get("rung", 0)
    return {"ok": ok, "message": message, "ship": ship(state), "level": level_view(state, result, stale),
            "hint": hints.view(lv, rung, state["code"].get(lid) == lv["fix"], hints.TOP_RUNG[difficulty]), "difficulty": difficulty, "stats": stats(state), "tally": dict(state["tally"]),
            "bestiary": bestiary.view(state["fixed"], levels.BY_ID), "goals": achievements.goals(facts), "achievements": achievements.view(facts),
            "achievements_summary": achievements.summary(facts), "info": info.view()}
