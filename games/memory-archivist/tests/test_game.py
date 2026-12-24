"""The rules of play through `handle`: placing, checking, cleaning, suggestions, banks and the Archive."""

import json

import game
import memories
from helpers import fresh, go, h, restore, restore_all, solution


def test_a_fresh_game_shows_the_first_memory_with_loose_scraps():
    out = fresh()
    m = out["memory"]
    assert m["id"] == "k1" and m["slots"] == [None] * 5 and len(m["tray"]) == 5 and not m["restored"] and m["text"] == ""
    assert [b["open"] for b in out["banks"]] == [True, False, False, False, False]
    assert game.get_state() == {}


def test_placing_the_right_order_restores_the_memory_and_counts_a_clean_run():
    fresh()
    out = restore("k1")
    assert out["memory"]["restored"] and out["memory"]["text"].startswith("Bram made")
    assert out["totals"]["restored"] == 1 and out["totals"]["clean"] == 1 and out["totals"]["nohint"] == 1
    assert "clean run" in out["message"].lower()
    assert not h("place", scrap=0, slot=0)["ok"], "a restored memory is not moved until it is scattered"


def test_a_full_wrong_strip_does_not_play_and_check_gives_only_a_number():
    fresh()
    sol = solution("k1")
    wrong = sol[1:] + sol[:1]
    for scrap in wrong:
        out = h("add", scrap=scrap)
    assert not out["memory"]["restored"] and "does not play yet" in out["message"]
    out = h("check")
    assert out["message"] == "0 of 5 scraps are in the right place." and out["totals"]["checks"] == 1
    h("scatter")
    for slot, scrap in enumerate(sol):
        out = h("place", scrap=scrap, slot=slot)
    assert out["memory"]["restored"] and out["totals"]["clean"] == 0, "a run with a Check is not clean"
    h("scatter")
    for slot, scrap in enumerate(sol):
        out = h("place", scrap=scrap, slot=slot)
    assert out["totals"]["clean"] == 1, "scattering and doing it again can earn the clean run"


def test_swapping_moving_and_lifting():
    fresh()
    h("place", scrap=0, slot=0)
    h("place", scrap=1, slot=1)
    out = h("place", scrap=0, slot=1)
    assert [s["key"] for s in out["memory"]["slots"][:2]] == [1, 0]
    out = h("move", slot=0, by=1)
    assert [s["key"] for s in out["memory"]["slots"][:2]] == [0, 1]
    assert not h("move", slot=0, by=-1)["ok"] and not h("lift", slot=4)["ok"]
    out = h("lift", slot=0)
    assert out["memory"]["slots"][0] is None and 0 in [s["key"] for s in out["memory"]["tray"]]
    assert not h("add", scrap=1)["ok"], "already on the strip"
    for bad in ({"scrap": 9, "slot": 0}, {"scrap": True, "slot": 0}, {"scrap": 0, "slot": -1}, {"scrap": "0", "slot": 0}):
        assert not h("place", **bad)["ok"]


def test_check_with_nothing_placed_is_not_counted():
    fresh()
    assert not h("check")["ok"]
    assert h("open")["totals"]["checks"] == 0


def test_corrupted_scraps_hide_their_chips_until_cleaned():
    fresh()
    for i in range(5):
        restore("k%d" % (i + 1))
    out = go("c1")
    hidden = [s for s in out["memory"]["tray"] if s["corrupted"]]
    assert hidden and all(s["chips"] == [] for s in hidden) and out["memory"]["corrupted"] == len(hidden)
    assert not h("clean_all")["ok"], "clean all is for Easy"
    out = h("clean", scrap=hidden[0]["key"])
    again = [s for s in out["memory"]["tray"] if s["key"] == hidden[0]["key"]][0]
    assert not again["corrupted"] and again["chips"] and out["totals"]["cleaned"] == 1
    assert not h("clean", scrap=hidden[0]["key"])["ok"]
    h("difficulty", level="easy")
    out = h("clean_all")
    assert out["memory"]["corrupted"] == 0


def test_clashes_depend_on_difficulty():
    for level in ("easy", "normal", "hard"):
        fresh(level)
        sol = solution("k1")
        h("place", scrap=sol[4], slot=0)
        out = h("place", scrap=sol[0], slot=1)
        assert bool(out["memory"]["clashes"]) == (level != "hard"), level
    fresh("easy")
    sol = solution("k1")
    h("place", scrap=sol[4], slot=0)
    assert h("place", scrap=sol[0], slot=3)["memory"]["clashes"], "easy also points out scraps that are not neighbours"
    fresh("normal")
    h("place", scrap=sol[4], slot=0)
    assert not h("place", scrap=sol[0], slot=3)["memory"]["clashes"]


def test_suggestions_go_nudge_hint_answer_and_place_them():
    fresh()
    out = h("hint")
    assert out["memory"]["hint"]["nudge"] and not out["memory"]["hint"]["hint"]
    assert not h("place_answer")["ok"]
    out = h("hint")
    ghost = out["memory"]["hint"]["ghost"]
    assert ghost == {"slot": 0, "key": solution("k1")[0]}
    out = h("hint")
    assert out["memory"]["hint"]["answer"].startswith("The whole order: 1.")
    assert not h("hint")["ok"]
    out = h("place_answer")
    assert out["memory"]["restored"] and out["totals"]["clean"] == 0 and out["totals"]["nohint"] == 0


def test_every_memory_has_a_nudge_in_words_from_an_empty_and_a_reversed_strip():
    for memory_id in memories.ORDER:
        fresh()
        game.game.current = memory_id
        nudge = h("hint")["memory"]["hint"]["nudge"]
        assert " goes before " in nudge and "next to each other" not in nudge, (memory_id, nudge)
        for scrap in reversed(solution(memory_id)):
            h("add", scrap=scrap)
        assert " goes before " in h("open")["memory"]["hint"]["nudge"]


def test_banks_open_after_five_of_the_one_before():
    fresh()
    for i in range(4):
        restore("k%d" % (i + 1))
    assert not h("memory", id="c1")["ok"]
    out = restore("k5")
    assert "Corridors" in out["message"] and out["banks"][1]["open"]
    assert h("memory", id="c1")["ok"] and not h("memory", id="g1")["ok"]


def test_next_and_step_stay_among_open_memories():
    fresh()
    restore("k1")
    assert h("next")["memory"]["id"] == "k2"
    assert h("step", by=-1)["memory"]["id"] == "k1"
    assert h("step", by=-1)["memory"]["id"] == "k8"
    assert not h("step", by=0)["ok"]


def test_the_archive_timeline_and_reading():
    fresh()
    out = restore("k2")
    assert [d["id"] for d in out["archive"]] == ["k2"]
    assert not h("read", id="k1")["ok"]
    assert h("read", id="k2")["totals"]["read"] == 1 and h("read", id="k2")["totals"]["read"] == 1
    line = h("timeline")
    assert len(line["timeline"]) == 40 and sum(1 for x in line["timeline"] if x["id"]) == 1 and not line["story_seen"]
    assert [x["day"] for x in line["timeline"]] == sorted(x["day"] for x in line["timeline"])
    assert all(not x["title"] and not x["line"] for x in line["timeline"] if not x["id"]), "a dark space tells nothing"


def test_restoring_everything_finishes_the_game():
    fresh()
    restore_all()
    out = h("timeline")
    assert out["totals"]["restored"] == 40 and out["totals"]["banks_done"] == 5 and out["story_seen"]
    assert not h("next")["ok"]


def test_unknown_and_bad_requests():
    fresh()
    assert "error" in h("nothing")
    assert "error" in json.loads(game.handle("not json")) and "error" in json.loads(game.handle("[1]"))
    assert not h("memory", id=["k1"])["ok"] and not h("difficulty", level="extreme")["ok"]
