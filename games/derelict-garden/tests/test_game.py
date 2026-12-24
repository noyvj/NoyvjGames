"""Playing through the engine: placing, moving, growth that stays, restoring, the tidy mark, decorating and the save."""

import json

import game
import sections
from helpers import free_square, fresh, h, place_all

S1 = sections.BY_ID["s1"]


def test_a_fresh_garden_opens_with_every_section_and_saves_as_nothing():
    view = fresh()
    assert view["section"]["id"] == "s1" and len(view["sections"]) == 12
    assert view["totals"] == {"restored": 0, "sections": 12, "bloom": 0, "bloom_total": 90, "cards": 0, "cards_total": 60, "placed": 0}
    assert game.get_state() == {}
    for sid in sections.ORDER:
        assert h("section", id=sid)["section"]["id"] == sid
    assert not h("section", id="s99")["ok"]


def test_placing_is_checked_and_free_to_undo():
    fresh()
    item = list(S1["answer"].values())[0]
    bed = next(iter(S1["beds"]))
    hull = next(iter(S1["hull"]))
    assert not h("place", item=item, cell=bed)["ok"] and not h("place", item=item, cell=hull)["ok"]
    assert not h("place", item="vent", cell=free_square("s1"))["ok"], "section 1 has no vent"
    assert not h("place", item=item, cell=None)["ok"] and not h("place", item=7, cell=0)["ok"]
    cell = free_square("s1")
    view = h("place", item=item, cell=cell)
    assert view["ok"] and view["section"]["cells"][cell]["item"] == item and view["totals"]["placed"] == 1
    assert not h("place", item="pipe", cell=cell)["ok"], "the square is taken"
    view = h("take", cell=cell)
    assert view["ok"] and view["section"]["cells"][cell]["item"] == "" and not h("take", cell=cell)["ok"]


def test_the_tray_runs_out():
    fresh()
    h("place", item="lamp", cell=free_square("s1"))
    view = h("place", item="lamp", cell=next(c for c in S1["answer"] if S1["answer"][c] != "lamp"))
    assert not view["ok"] and "left in the tray" in view["message"]


def test_growth_is_kept_when_the_pieces_move_or_are_taken():
    fresh()
    out = place_all("s1")
    assert out["section"]["restored"] and out["section"]["full_now"] and all(b["stage"] == 3 for b in out["section"]["beds"])
    cell = next(iter(S1["answer"]))
    out = h("take", cell=cell)
    assert out["section"]["restored"] and not out["section"]["full_now"]
    assert all(b["stage"] == 3 for b in out["section"]["beds"]) and any(b["now"] < 3 for b in out["section"]["beds"])
    out = h("clear")
    assert out["section"]["bloom"] == 4 and out["section"]["restored"] and out["totals"]["restored"] == 1
    assert all(not c["item"] for c in out["section"]["cells"])


def test_news_is_in_words_and_big_news_is_counted():
    fresh()
    out = place_all("s1")
    assert "Section restored" in out["message"] and out["said"]
    h("section", id="s12")
    for _ in range(3):
        h("hint")
    message = h("apply")["message"]
    assert "12 plants grew" in message and "new cards in the Greenhouse Book" in message


def test_moving_a_piece_and_the_rearrangement_count():
    fresh()
    cell, item = next((c, i) for c, i in S1["answer"].items())
    h("place", item=item, cell=cell)
    free = free_square("s1")
    assert h("move", **{"from": cell, "to": free})["ok"]
    assert not h("move", **{"from": cell, "to": free})["ok"], "nothing there any more"
    assert not h("move", **{"from": free, "to": next(iter(S1["beds"]))})["ok"]
    grew = any(game.game.state.best_of("s1"))
    assert h("move", **{"from": free, "to": free})["ok"]
    assert game.game.state.moved.get("s1", 0) == (1 if grew else 0), "setting a piece back where it was is not a move"
    place_all("s2")
    at = next(iter(sections.BY_ID["s2"]["answer"]))
    h("take", cell=at)
    assert game.game.state.moved["s2"] == 1


def test_the_tidy_mark_needs_few_placements_and_can_always_be_tried_again():
    fresh()
    cell, item = next((c, i) for c, i in S1["answer"].items())
    free = free_square("s1")
    for _ in range(sections.par(S1) + 1):
        h("place", item=item, cell=free)
        h("take", cell=free)
    out = place_all("s1")
    assert out["section"]["restored"] and not out["section"]["tidy"] and out["section"]["tries"] > out["section"]["par"]
    h("clear")
    out = place_all("s1")
    assert out["section"]["tidy"] and "tidy" in out["message"].lower()


def test_the_answer_layout_gives_no_tidy_mark():
    fresh()
    for _ in range(3):
        h("hint")
    out = h("apply")
    assert out["section"]["restored"] and not out["section"]["tidy"]
    h("clear")
    assert place_all("s1")["section"]["tidy"]


def test_difficulty_changes_the_bar_and_the_help_never_the_rules():
    pars = {}
    for level in ("easy", "normal", "hard"):
        view = fresh(level)
        pars[level] = view["section"]["par"]
        assert view["difficulty"] == level and bool(view["section"]["helpful"]) == (level == "easy")
        assert place_all("s3")["section"]["restored"]
    assert pars["easy"] > pars["normal"] > pars["hard"] >= sections.items_in(S1)
    assert not h("difficulty", level="silly")["ok"]
    assert "difficulty" not in game.get_state()
    h("difficulty", level="normal")


def test_decorating_opens_after_restoring_and_is_only_for_looks():
    fresh()
    hull = next(iter(S1["hull"]))
    assert not h("decor", cell=hull, item="bench")["ok"]
    place_all("s1")
    before = json.dumps(game.game.state.best), game.game.state.placements
    out = h("decor", cell=hull, item="bench")
    assert out["ok"] and out["section"]["cells"][hull]["decor"] == "bench"
    free = free_square("s1")
    assert h("decor", cell=free, item="pool")["ok"]
    assert not h("decor", cell=next(iter(S1["beds"])), item="rock")["ok"]
    assert not h("decor", cell=next(iter(S1["answer"])), item="rock")["ok"], "a fixture stands there"
    assert not h("decor", cell=free, item="throne")["ok"] and not h("decor", cell=None, item="rock")["ok"]
    assert (json.dumps(game.game.state.best), game.game.state.placements) == before
    assert h("decor", cell=hull, item="")["ok"] and not h("decor", cell=hull, item="")["ok"]


def test_the_save_round_trips():
    fresh()
    place_all("s1")
    h("decor", cell=next(iter(S1["hull"])), item="urn")
    h("section", id="s10")
    for cell, item in list(sections.BY_ID["s10"]["answer"].items())[:5]:
        h("place", item=item, cell=cell)
    h("hint")
    saved = json.loads(json.dumps(game.get_state()))
    assert saved["schema"] == 1 and saved["current"] == "s10"
    h("reset")
    assert game.get_state() == {}
    game.load_state(saved)
    assert json.loads(json.dumps(game.get_state())) == saved


def test_a_damaged_save_never_breaks_the_garden():
    for bad in (None, [], "x", 3, {"layouts": 5, "best": [], "restored": "s1", "current": "nowhere"},
                {"layouts": {"s1": {"-1": "lamp", "999": "lamp", "a": "lamp", "0": "vent", "3": 7}, "s77": {}}, "best": {"s1": [9, "3", None, -2, 3]}},
                {"restored": ["s1", 4], "tidy": ["s1"], "tries": {"s1": -5}, "moved": {"s1": True}, "placements": 10 ** 30, "rungs": {"s1": 9}},
                {"decor": {"s1": {"0": "bench"}}, "best": {"s2": "333"}}):
        game.load_state(bad)
        view = h("open")
        assert view["ok"] and view["totals"]["restored"] == 0 and view["totals"]["placed"] == 0
        assert all(v <= 3 for row in game.game.state.best.values() for v in row)
    game.load_state({"layouts": {"s1": {str(c): "lamp" for c in range(16)}}})
    assert list(game.game.state.layout("s1").values()).count("lamp") <= 1, "never more pieces than the tray holds"
    game.load_state({})


def test_start_over_and_bad_requests():
    fresh()
    place_all("s1")
    view = h("reset")
    assert view["totals"]["bloom"] == 0 and game.get_state() == {}
    assert "error" in json.loads(game.handle("nonsense")) and "error" in h("dance")
    assert "error" in json.loads(game.handle("[1]"))
