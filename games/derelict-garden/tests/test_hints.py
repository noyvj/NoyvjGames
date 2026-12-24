"""The hint ladder, Easy's helpful squares and the three goals."""

import achievements
import rules
import sections
from helpers import fresh, h, place_all, restore_all
from place import NEEDS_OF


def test_the_ladder_is_nudge_then_one_piece_then_the_answer():
    view = fresh()
    assert view["section"]["hint"]["rung"] == 0 and view["section"]["hint"]["ghosts"] == []
    h("section", id="s12")
    hint = h("hint")["section"]["hint"]
    assert hint["nudge"] and not hint["hint"] and not hint["ghosts"]
    assert "asks the most" in hint["nudge"]
    hint = h("hint")["section"]["hint"]
    assert hint["hint"] and len(hint["ghosts"]) == 1
    cell, item = hint["ghosts"][0]
    assert sections.BY_ID["s12"]["answer"][cell] == item
    assert not h("apply")["ok"], "the answer is not open yet"
    hint = h("hint")["section"]["hint"]
    assert len(hint["ghosts"]) == len(sections.BY_ID["s12"]["answer"])
    assert not h("hint")["ok"]
    out = h("apply")
    assert out["section"]["restored"] and out["section"]["hint"]["ghosts"] == []


def test_the_hint_piece_serves_a_plant_and_follows_what_is_on_the_board():
    fresh()
    for sid in sections.ORDER:
        board = sections.BY_ID[sid]
        h("section", id=sid)
        h("hint")
        for _ in range(sections.items_in(board) + 2):
            hint = h("open")["section"]["hint"] if hint_open(sid) else h("hint")["section"]["hint"]
            if not hint["ghosts"]:
                break
            cell, item = hint["ghosts"][0]
            layout = h("open")["section"]["cells"]
            if layout[cell]["item"]:
                h("take", cell=cell)
            assert h("place", item=item, cell=cell)["ok"]
        assert h("open")["section"]["restored"], sid


def hint_open(sid):
    import game
    return game.game.state.rungs.get(sid, 0) >= 2


def test_hard_has_no_answer_rung():
    fresh("hard")
    h("hint")
    h("hint")
    out = h("hint")
    assert not out["ok"] and "Hard" in out["message"] and out["section"]["hint"]["cap"] == 2 and not h("apply")["ok"]
    h("difficulty", level="normal")


def test_easy_squares_really_help():
    fresh("easy")
    for sid in ("s1", "s5", "s12"):
        board = sections.BY_ID[sid]
        view = h("section", id=sid)
        helpful = view["section"]["helpful"]
        assert set(helpful) == set(rules.stock(board)) and any(helpful.values())
        for item, squares in helpful.items():
            for cell in squares:
                before = sum(r["met"].count(True) for r in rules.judge(board, {}, NEEDS_OF) if r["cell"] is not None)
                after = sum(r["met"].count(True) for r in rules.judge(board, {cell: item}, NEEDS_OF) if r["cell"] is not None)
                assert after > before and rules.accepts(board, cell, item)
    h("difficulty", level="normal")


def test_three_goals_and_the_long_count_waits_its_turn():
    view = fresh()
    assert len(view["goals"]) == 3 and "moss_approves" not in [g["id"] for g in view["goals"]]
    quiet = {a["id"]: a["quiet"] for a in view["achievements"]}
    assert quiet["moss_approves"] and not quiet["first_sprout"]
    view = place_all("s1")
    assert len(view["goals"]) == 3 and view["goals"][0]["have"] > 0
    out = restore_all()
    assert [g["id"] for g in out["goals"]] == ["moved_things", "moss_approves"]
    facts = dict.fromkeys(("sprouts", "bloom", "restored", "cards", "herbs", "leaves", "rarities", "tidy", "moved"), 0)
    facts["placements"] = 900
    assert achievements.next_goals(facts)[0]["id"] == "moss_approves"
