"""R4-PX-3: a talk after each world answers; replies change only what the crew say."""
import json
import re

import game
import talks
from pulse import say_door, say_lamps


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def contact():
    call(action="speak", marks=say_door("open"))
    return call(action="speak", marks=say_lamps(5))


def test_a_talk_appears_with_contact_and_waits_until_answered():
    assert call(action="open")["talks"] == []
    view = contact()
    assert [t["id"] for t in view["talks"]] == ["speech"] and len(view["talks"][0]["replies"]) == 3
    assert "reply" not in view["talks"][0]


def test_a_reply_is_kept_once_and_changes_nothing_else():
    before = contact()
    after = call(action="talk", talk="speech", reply="send")
    assert after["talks"][0]["log"] == "The captain's speech received no reply." and "replies" not in after["talks"][0]
    assert call(action="talk", talk="speech", reply="later")["talks"] == after["talks"]
    for key in ("station", "scenes", "notebook", "planets", "goals"):
        assert after[key] == before[key]


def test_nothing_is_recorded_before_contact_or_for_junk():
    call(action="talk", talk="speech", reply="send")
    contact()
    for talk, reply in (("upside", "kind"), ("speech", "zzz"), ("zzz", "send")):
        call(action="talk", talk=talk, reply=reply)
    assert "rooms" not in game.get_state()


def test_replies_survive_a_save_and_old_saves_load():
    contact()
    call(action="talk", talk="speech", reply="cannot")
    saved = json.loads(json.dumps(game.get_state()))
    call(action="reset")
    game.load_state(saved)
    assert call(action="open")["talks"][0]["reply"] == "They cannot read it yet."
    call(action="reset")
    game.load_state({"contact": {"pulse": True}, "rooms": {"talks": {"speech": 4}, "junk": 1}})
    assert "replies" in call(action="open")["talks"][0]


def test_five_talks_keep_the_house_style_and_leak_nothing():
    from test_story import FORBIDDEN
    pattern = re.compile(r"\b(" + "|".join(FORBIDDEN) + r")\b", re.IGNORECASE)
    assert len(talks.TALKS) == 5 and all(2 <= len(t["replies"]) <= 3 for t in talks.TALKS)
    for text in talks.all_text():
        assert "—" not in text and "–" not in text and "!" not in text, text
        assert not pattern.search(text), (pattern.search(text).group(0), text)
