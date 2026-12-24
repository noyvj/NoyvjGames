"""Make it you: the touches apply, save, and earn their achievements."""

import json

import achievements
import game
from world import S


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def test_name_and_look_show_on_the_character():
    call(action="reset")
    out = call(action="touch", field="name", value="  Robin  Lee ")
    assert out["who"]["name"] == "Robin Lee" and "personal_touch" in achievements.earned()
    assert not call(action="touch", field="name", value="<b>")["ok"]
    out = call(action="touch", field="hair", value=3)
    assert out["ok"] and not call(action="touch", field="hair", value=99)["ok"]
    assert "made_it_mine" not in achievements.earned()
    out = call(action="touch", field="comfort", value="bear")
    assert "made_it_mine" in achievements.earned()


def test_a_usual_waking_time_moves_the_first_day_and_clock():
    call(action="reset")
    out = call(action="touch", field="wake", value=600)
    assert "10:00" in out["clock_words"]
    assert any(b["kind"] == "sleep" and (b["start"] + b["length"]) % 1440 == 600 for b in out["blocks"])


def test_pet_meal_and_keepsake():
    call(action="reset")
    out = call(action="touch", field="pet", value="cat")
    assert "A cat keeps them company" in out["room"]
    call(action="touch", field="meal", value="dumplings")
    out = call(action="keepsake")
    assert "dumplings" in out["you"]["keepsake"] and "keepsake" in achievements.earned()
    state = json.loads(json.dumps(game.get_state()))
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state and S["touches"]["pet"] == "cat"


def test_broken_touches_are_dropped_on_load():
    game.load_state({"touches": {"name": "<img>", "look": {"hair": 50, "skin": 1}, "pet": "lion", "wake": 7}})
    assert S["touches"] == {"look": {"skin": 1}}
