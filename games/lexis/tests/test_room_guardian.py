"""R4-PX-2: the broken guardian's log, found in any order, read in date order."""
import json
import re
from pathlib import Path

import game
import room_guardian as g


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")
    game.state.contact["pulse"] = True


def test_pieces_settle_into_date_order_and_the_ending_waits_for_all():
    for place in ("window", "mast"):
        out = call(action="room", room="guardian", op="look", place=place)
    assert [p["day"] for p in out["room"]["log"]] == [1, 9100] and "ending" not in out["room"]
    for key in g.IDS:
        out = call(action="room", room="guardian", op="look", place=key)
    assert len(out["room"]["log"]) == 8 and out["room"]["ending"] == g.ENDING
    days = [p["day"] for p in out["room"]["log"]]
    assert days == sorted(days)
    assert game.get_state()["rooms"]["guardian"]["done"] == sorted(g.IDS)


def test_it_keeps_the_house_style_explains_no_sign_and_hides_with_the_story():
    from test_story import FORBIDDEN
    pattern = re.compile(r"\b(" + "|".join(FORBIDDEN) + r")\b", re.IGNORECASE)
    for text in g.all_text():
        assert "—" not in text and "!" not in text, text
        assert not pattern.search(text), (pattern.search(text).group(0), text)
    assert next(r for r in call(action="room")["rooms"] if r["id"] == "guardian")["story"] is True
    html = (Path(game.__file__).parent / "index.html").read_text(encoding="utf-8")
    assert ".story-room" in re.search(r'data-story-selectors="([^"]+)"', html).group(1)
