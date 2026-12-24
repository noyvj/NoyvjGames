"""Milestone 3: the Bake Book, the shop front, the hint ladder and the three goals."""

from xml.dom import minidom

import achievements
import bakebook
import game
import hints
import orders
import render_bakes
import solver
from helpers import fresh, h, serve, serve_all


def test_the_book_has_48_bakes_each_tied_to_a_slip():
    assert bakebook.TOTAL == len(bakebook.BAKES) == 8 * len(orders.CHAPTERS)
    assert len({b["id"] for b in bakebook.BAKES}) == bakebook.TOTAL and len({b["name"] for b in bakebook.BAKES}) == bakebook.TOTAL
    numbers = [b["slip"] for b in bakebook.BAKES]
    assert set(numbers) == {o["number"] for o in orders.ALL}
    for b in bakebook.BAKES:
        assert b["note"] and b["shape"] in render_bakes.SHAPES and b["tone"] in render_bakes.TONES


def test_every_bake_and_the_shop_front_draw_as_svg():
    for b in bakebook.BAKES:
        for made in (True, False):
            minidom.parseString(render_bakes.bake_svg(b, made))
    for count in (0, 10, bakebook.TOTAL):
        made = {b["id"] for b in bakebook.BAKES[:count]}
        svg = render_bakes.shop_svg(bakebook.BAKES, made, "The shop")
        minidom.parseString(svg)
        assert svg.count('class="bk-lamp lit"') == render_bakes.lamps_lit(count, bakebook.TOTAL)
    assert render_bakes.lamps_lit(bakebook.TOTAL, bakebook.TOTAL) == render_bakes.LAMPS and render_bakes.lamps_lit(0, 48) == 0


def test_serving_fills_the_book_and_the_completion_run_fills_all_48():
    fresh()
    v = serve("a1")
    assert v["book"]["made"] == 1 and "Soft roll" in v["message"]
    v = serve_all()
    assert v["book"]["made"] == bakebook.TOTAL == v["totals"]["bakes"] and all(c["made"] for c in v["book"]["cards"])
    assert v["goals"] == [g for g in v["goals"] if not g["earned"]]


def test_three_goals_are_always_the_next_unearned_ones():
    v = fresh()
    assert [g["id"] for g in v["goals"]] == ["first_bell", "ten_slips", "day_done"]
    v = serve("a1")
    assert [g["id"] for g in v["goals"]] == ["ten_slips", "day_done", "full_counter"]
    assert v["goals"][0]["have"] == 1 and v["goals"][0]["need"] == 10


def test_the_ladder_opens_one_step_at_a_time_and_its_answer_is_right():
    for order in orders.ALL:
        fresh()
        h("slip", id=order["id"])
        assert not h("set_answer")["ok"]
        v = h("hint")
        assert v["hint"]["rung"] == 1 and v["hint"]["nudge"] and not v["hint"]["hint"] and v["hint"]["can_ask"]
        answer = solver.nearest(order, orders.start(order))
        for r, marks in hints.ghosts(order, answer).items():
            assert all(answer[r][i] for i in marks)
        v = h("hint")
        assert v["hint"]["hint"] and not v["hint"]["answer"]
        v = h("hint")
        assert v["hint"]["answer"] and not v["hint"]["can_ask"]
        assert not h("hint")["ok"]
        assert h("set_answer")["ok"]
        assert h("ring")["ok"], order["id"]
        assert "second_opinion" in game.get_state()["achievements_earned"]


def test_the_nudge_names_a_tray_that_really_belongs():
    for order in orders.ALL:
        answer = solver.nearest(order, orders.start(order))
        text = hints.nudge_text(order, answer)
        sizes = [int(word) for word in text.replace(".", " ").split() if word.isdigit()]
        on = {row["trays"][i] for r, row in enumerate(order["rows"]) if row["fixed"] is None for i, s in enumerate(answer[r]) if s and i not in row["stuck"]}
        assert sizes and sizes[-1] in on, (order["id"], text)


def test_achievement_facts_are_read_from_the_save_not_stored():
    fresh()
    serve("a1")
    saved = game.get_state()
    saved["achievements_earned"] = list(achievements.IDS)
    game.load_state(saved)
    assert game.get_state()["achievements_earned"] == ["first_bell"]
