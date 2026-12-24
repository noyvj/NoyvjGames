"""The small things that happen: enough of them, all reachable, follow-ups arrive, nothing random."""

import json
import re

import events
import game
import runs
from world import S


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def live(days):
    for _ in range(days):
        out = call(action="run")
        if out["pending"]:
            out = call(action="choose", i=0)
    return out


def test_there_are_about_forty_and_every_follow_up_exists():
    assert len(events.EVENTS) >= 40 and len(events.BY_ID) == len(events.EVENTS)
    chained = set()
    for event in events.EVENTS:
        for choice in event[4:6]:
            assert len(choice) == 4
            if choice[3]:
                assert events.BY_ID[choice[3][0]][3] == "chain"
                chained.add(choice[3][0])
    assert chained == {e[0] for e in events.EVENTS if e[3] == "chain"}


def test_copy_has_no_banned_words():
    text = json.dumps(events.EVENTS).lower()
    assert not re.search(r"\b(diagnos\w*|disorder|insomnia|treat\w*|cure[sd]?|therap\w*|symptom\w*|journal|tracker)\b", text)


def test_the_same_play_gives_the_same_events_and_many_can_be_met():
    call(action="reset")
    first = [call(action="run")["pending"]["id"] for _ in range(1)]
    call(action="reset")
    assert call(action="run")["pending"]["id"] == first[0]
    call(action="choose", i=1)
    live(45)
    assert len(S["seen"]) >= 25


def test_a_follow_up_arrives_when_due():
    call(action="reset")
    call(action="open")
    run = runs.current("you")
    run["follow"].append([run["body"]["day"] + 1, "thank_you_note"])
    assert call(action="run")["pending"]["title"] == "A note of thanks"


def test_the_question_survives_a_save_and_blocks_editing():
    call(action="reset")
    call(action="run")
    state = json.loads(json.dumps(game.get_state()))
    game.load_state(state)
    assert call(action="open")["pending"]
    assert not call(action="add", kind="rest")["ok"]
    assert call(action="choose", i=0)["debrief"]["report"]["day"] == 1
