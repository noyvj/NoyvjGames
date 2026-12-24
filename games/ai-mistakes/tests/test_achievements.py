"""Fourteen achievements: the manifest matches the code, every one is reachable by plain play, the saved list is write-only."""

import json
from pathlib import Path

import achievements
import cases
import game
from play import do, fresh, solve, stored_change

GAME_DIR = Path(__file__).resolve().parent.parent


def earned():
    return [a["id"] for a in do("open")["achievements"] if a["earned"]]


def test_the_manifest_matches_the_code():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(m["id"], m["label"], m["description"]) for m in manifest] == [(a[0], a[1], a[2]) for a in achievements.ACHIEVEMENTS]
    assert len(manifest) == 14 and sorted(achievements.GOAL_ORDER) == sorted(achievements.IDS)


def test_nothing_is_earned_at_the_start():
    fresh()
    assert earned() == [] and "achievements_earned" not in game.get_state()


def test_every_achievement_is_reachable_by_plain_play():
    fresh()
    do("pick", case=cases.ORDER[0])
    for rung in ("nudge", "hint", "answer"):
        do("hint", rung=rung)
    assert "second_opinion" in earned()
    for c in cases.MISTAKES:                       # the Fix step on every mistake case
        do("pick", case=c["id"])
        fx = stored_change(c)
        do("change", op=fx["op"], id=fx["id"])
    assert {"fixer", "fixed_it"} <= set(earned())
    for cid in cases.ORDER:
        solve(cid)
    assert sorted(earned()) == sorted(achievements.IDS)
    assert sorted(game.get_state()["achievements_earned"]) == sorted(achievements.IDS)


def test_a_case_marked_low_can_be_redone_for_thirty_clean():
    fresh()
    for c in cases.ALL:
        do("pick", case=c["id"])
        do("verdict", mistake=not c["kind"])                          # wrong first go
        do("verdict", mistake=bool(c["kind"]))
        if c["kind"]:
            do("kind", kind=c["kind"])
    got = earned()
    assert "whole_lab" in got and not {"thirty_clean", "sharp_eye"} & set(got)
    for cid in cases.ORDER:
        solve(cid)
    assert {"thirty_clean", "sharp_eye", "right_reason"} <= set(earned())


def test_the_saved_list_is_never_read_back():
    fresh()
    game.load_state({"schema": 1, "achievements_earned": list(achievements.IDS)})
    assert earned() == []


def test_counts_show_how_close():
    fresh()
    solve(cases.ORDER[0])
    by = {a["id"]: a for a in do("open")["achievements"]}
    assert (by["first_check"]["have"], by["first_check"]["earned"]) == (1, True)
    assert (by["ten_cases"]["have"], by["ten_cases"]["need"]) == (1, 10)
