"""Story mode: every anchor can finish every thread, hand-offs are fixed, and both sides are seen."""

import json

import pytest

import achievements
import game
import story
from world import S


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def play(choose=lambda q: 0, days=80):
    log = []
    for _ in range(days):
        out = call(action="open")
        if S["story"]["done"] >= len(story.ORDER):
            break
        if out["pending"] and out["pending"]["action"] == "story_choose":
            out = call(action="story_choose", i=choose(out["pending"]))
            assert out["ok"], out["message"]
        log.append(out["who"]["id"])
        out = call(action="run")
        assert out["ok"], out["message"]
        if out["pending"] and out["pending"]["action"] == "choose":
            call(action="choose", i=0)
    return log


@pytest.mark.parametrize("who", ["homebody", "planner", "owl"])
def test_every_anchor_finishes_the_story_and_stays_mostly_themself(who):
    call(action="reset")
    assert call(action="story_begin", anchor=who)["ok"]
    log = play()
    assert S["story"]["done"] == len(story.ORDER) and len(S["story"]["endings"]) == 4
    assert log.count("you") > len(log) / 2 and len(set(log)) > 2
    assert not any(a != "you" and b != "you" for a, b in zip(log, log[1:]))
    assert "both_sides" in achievements.earned()


def test_the_compromise_endings_and_good_neighbour_are_reachable():
    call(action="reset")
    call(action="story_begin", anchor="homebody")
    play(lambda q: 0)
    assert {"compromise", "good_neighbour", "both_sides"} <= set(achievements.earned())
    assert all(e == "compromise" for e in S["story"]["endings"].values())


def test_every_ending_can_be_found_by_beginning_again():
    call(action="reset")
    for choice in (0, 1, 2):
        call(action="story_begin", anchor="planner")
        play(lambda q: min(choice, len(q["choices"]) - 1))
    assert len(S["story"]["seen"]) == 12


def test_the_day_cannot_be_run_before_the_story_is_answered():
    call(action="reset")
    out = call(action="set_mode", id="story")
    assert not call(action="run")["ok"]
    out = call(action="story_begin", anchor="homebody")
    assert out["pending"] and out["story"]["whose"] == "Your day"
    assert not call(action="run")["ok"]
    out = call(action="story_choose", i=0)
    assert any(b["note"] == "Big night out" for b in out["blocks"])
    assert call(action="run")["ok"]


def test_story_saves_round_trip_midway():
    call(action="reset")
    call(action="story_begin", anchor="owl")
    play(days=9)
    state = json.loads(json.dumps(game.get_state()))
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state
    call(action="set_mode", id="days")
    assert call(action="open")["story"] is None


def test_no_story_text_has_a_token_left_unfilled():
    call(action="reset")
    call(action="story_begin", anchor="homebody")
    for thread in story.THREADS:
        for beat in thread["beats"]:
            texts = [beat["text"]] + list(beat.get("variants", {}).values())
            for choice in beat["choices"]:
                texts += [choice["label"], choice["after"], choice.get("meanwhile", "")]
                texts.append(choice["block"][4] if "block" in choice else "")
            for text in texts:
                assert "{" not in story.fill(text)


def test_the_debrief_belongs_to_whoever_lived_the_day():
    call(action="reset")
    call(action="story_begin", anchor="homebody")
    call(action="story_choose", i=0)
    out = call(action="run")
    assert out["debrief"]["name"] == "Sunny" and out["who"]["name"] == "Bram"      # tomorrow is somebody else
    assert out["debrief"]["report"]["day"] == 1 and call(action="open")["debrief"] is None
