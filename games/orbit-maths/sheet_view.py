"""Orbit Maths -- what the page is told about one sheet. Pure functions of the sheet and the player's marks; nothing secret is sent: the method and the
answer go out only once the sheet is ticked (the first line when asked for)."""

import facts
import render
import units


def given_text(value, unit):
    return units.with_word(value, unit)


def view(sheet, ticked, tries, peeked, stage_name, label):
    """`label` is the small line over the title ('Stage 1 Pad, sheet 3 of 8')."""
    out = {"id": sheet["id"], "kind": sheet["kind"], "title": sheet["title"], "story": sheet["story"], "label": label, "stage_name": stage_name,
           "givens": [{"label": name, "text": given_text(value, unit)} for _k, name, value, unit in sheet["givens"]],
           "reminders": list(sheet["reminders"]), "ask": sheet["ask"], "places": sheet["places"],
           "unit_word": units.word(sheet["unit"]) if sheet["unit"] else "", "ticked": ticked, "tries": tries,
           "options": [o[0] for o in sheet["options"]] if sheet["kind"] == "pick" else [], "scene": render.scene(sheet["scene"]),
           "first_line": sheet["method"][0] if (peeked and not ticked) else "", "method": list(sheet["method"]) if ticked else [], "answer_text": "",
           "practice": bool(sheet.get("practice")), "stage": sheet["stage"] + 1,
           "real": bool(sheet.get("real")), "sources": [facts.source(s) for s in sheet.get("sources", [])]}
    if ticked:
        out["answer_text"] = sheet["answer"] if sheet["kind"] == "pick" else units.with_word(sheet["answer"], sheet["unit"])
    return out
