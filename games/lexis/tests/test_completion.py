"""R4-PX-22: one percentage across signs, transmissions and achievements."""
import json

import achievements
import game


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def test_a_new_game_is_at_zero_with_three_parts():
    c = call(action="open")["completion"]
    assert c["percent"] == 0 and [p["label"] for p in c["parts"]] == ["Signs decoded", "Transmissions", "Achievements"]
    assert all(p["done"] == 0 and p["total"] > 0 for p in c["parts"])
    assert c["parts"][2]["total"] == len(achievements.ACHIEVEMENTS)


def test_it_rises_with_what_is_done_and_reaches_a_hundred_only_when_all_is():
    assert call(action="next_scene")["completion"]["parts"][1]["done"] == 1
    for planet in ("pulse", "compound", "bridge", "tally", "turning"):
        game.state.contact[planet] = True
        for _ in range(20):
            call(action="next_scene", planet=planet)
    c = call(action="open")["completion"]
    assert c["parts"][0]["done"] == c["parts"][0]["total"] and c["parts"][1]["done"] == c["parts"][1]["total"]
    assert c["percent"] < 100                        # achievements are still open
    everything = game.achievements.earned
    game.achievements.earned = lambda *a: [x[0] for x in achievements.ACHIEVEMENTS]
    try:
        assert call(action="open")["completion"]["percent"] == 100
    finally:
        game.achievements.earned = everything
