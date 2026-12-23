"""The hint ladder, the Stethoscope and difficulty; the three goals."""

import json

import game
import goals
import hints
import pytest
import robots
from test_friends import give, mend
from test_game_handle import ask, fix_current


@pytest.fixture(autouse=True)
def fresh():
    game.difficulty = "normal"
    ask(action="reset")
    yield
    game.difficulty = "normal"
    ask(action="reset")


def test_the_ladder_opens_one_rung_at_a_time_and_only_when_asked():
    v = ask(action="open")["robot"]["hint"]
    assert v["rung"] == 0 and v["can_ask"] and not v["nudge"]
    v = ask(action="hint")["robot"]
    assert v["hint"]["rung"] == 1 and v["hint"]["nudge"].startswith("Press ") and not v["hint"]["hint"] and not v["helped"]
    v = ask(action="hint")["robot"]
    assert v["hint"]["hint"] and v["helped"] and not v["hint"]["answer"]
    v = ask(action="hint")["robot"]
    assert v["hint"]["answer"] and len(v["hint"]["answer_lines"]) == v["n"] and "rr-ghost" in v["bays"][0]["svg"] and not v["hint"]["can_ask"]
    assert not ask(action="hint")["ok"]


def test_a_nudge_keeps_the_tag_and_a_hint_loses_it():
    ask(action="hint")
    assert fix_current()["verdict"]["tag"]
    ask(action="reset")
    ask(action="hint")
    ask(action="hint")
    assert not fix_current()["verdict"]["tag"]


def test_following_the_nudge_pins_every_robot_down():
    """Press what the nudge names (fitting what it says) until it says the wiring is known, on every robot."""
    for robot in robots.ALL_ROBOTS:
        game.shop.current = robot.id
        ask(action="hint")
        for turn in range(40):
            text = ask(action="open")["robot"]["hint"]["nudge"]
            if text.startswith("Your probes already"):
                break
            if text.startswith("Settle"):
                ask(action="apply_fix")
                attempt = game.shop.attempt
                attempt.cables[0] = robot.fix()[0][0]
                continue
            word = text[len("Press "):].split(":")[0]
            if "Fit the" in text:
                part = next(p for p in ("inverter", "bypass", "delay buffer") if "Fit the %s" % p in text)
                port = int(text.split("into port ")[1].split()[0].rstrip(".")) - 1
                bay = 1 if "patch bay B first" in text else 0
                ask(action="part", bay=bay, port=port, part=part.replace("delay ", ""))
            ask(action="press", cmd=robot.words.index(word))
            ask(action="open")
            for k in range(len(robot.bays)):
                game.shop.attempt.parts[k].clear()
        else:
            raise AssertionError(robot.id)
        assert game.shop.attempt.probes <= 30


def test_wire_it_for_me_needs_the_answer_rung_and_then_the_rig_passes():
    assert not ask(action="apply_fix")["ok"]
    for _ in range(3):
        ask(action="hint")
    assert ask(action="apply_fix")["ok"]
    v = ask(action="test")
    assert v["verdict"]["kind"] == "fixed" and not v["verdict"]["tag"]
    assert not ask(action="hint")["ok"]


def test_easy_opens_two_rungs_together_and_hard_has_no_answer():
    ask(action="difficulty", level="easy")
    assert ask(action="hint")["robot"]["hint"]["rung"] == 2
    ask(action="reset")
    ask(action="difficulty", level="hard")
    ask(action="hint")
    v = ask(action="hint")["robot"]["hint"]
    assert v["rung"] == 2 and v["max"] == 2 and not v["can_ask"]
    assert not ask(action="hint")["ok"] and not ask(action="apply_fix")["ok"]
    assert not ask(action="difficulty", level="brutal")["ok"]
    ask(action="difficulty", level="normal")
    assert hints.next_rung(3, "normal") is None and hints.next_rung(2, "hard") is None


def test_the_difficulty_choice_is_never_saved():
    ask(action="difficulty", level="hard")
    assert game.get_state() == {}


def test_the_stethoscope_needs_the_gift_and_works_once_per_attempt():
    assert not ask(action="listen", port=0)["ok"]
    give("stethoscope")
    v = ask(action="listen", port=1)
    assert v["ok"] and v["message"].startswith("You listen: port 2 drives ") and v["robot"]["heard"] and not v["robot"]["can_listen"]
    assert not ask(action="listen", port=0)["ok"] and not ask(action="listen", port=9)["ok"]
    data = json.loads(json.dumps(game.get_state()))
    game.load_state(data)
    assert ask(action="open")["robot"]["heard"] == v["robot"]["heard"]
    ask(action="restart")
    assert ask(action="open")["robot"]["can_listen"]


def test_the_stethoscope_hears_both_bays_of_a_chain():
    for k in range(5):
        for robot in robots.SHELVES[k]["robots"]:
            game.shop.fixed.add(robot.id)
    give("stethoscope")
    ask(action="pick", robot="ink-and-quill")
    assert " of patch bay B" in ask(action="listen", port=0)["message"]


def test_three_goals_stay_in_view_and_move_on():
    first = ask(action="open")["goals"]
    assert [g["id"] for g in first] == ["first", "gift", "shelf1"]
    mend("pip")
    assert [g["id"] for g in ask(action="open")["goals"]] == ["gift", "shelf1", "fixed-10"]
    assert len({g[0] for g in goals.GOALS}) == len(goals.GOALS)
    for g in goals.all_goals(game.shop):
        assert 0 <= g["have"] <= g["need"]
