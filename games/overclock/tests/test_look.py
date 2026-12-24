import json

from game import Game
from look import answer


def ask(game, **request):
    return json.loads(answer(game, json.dumps(request)))


def fighting():
    game = Game()
    game.start("s01")
    game.engage()
    return game


def test_an_intent_preview_plays_the_ring_forward_and_changes_nothing():
    game = fighting()
    before = game.to_data()
    now = ask(game, about="intent", k=0)
    assert now["title"] == "This turn" and "You take 6." in now["lines"] and "Hull 32 to 26." in now["lines"]
    later = ask(game, about="intent", k=1)
    assert later["title"] == "In 2 turns" and "Hull 26 to 26." in later["lines"]
    assert game.to_data() == before


def test_bad_questions_are_answered_with_nothing():
    game = fighting()
    assert ask(game, about="intent", k=9) is None and ask(game, about="nonsense") is None
    assert answer(game, "{") == "null"
    assert ask(Game(), about="intent", k=0) is None


def test_a_module_card_says_what_neighbours_change_and_what_firing_would_do():
    game = fighting()
    before = game.to_data()
    laser = ask(game, about="slot", i=0)
    assert laser["title"] == "Slot 1: Laser" and "Fire it now: Laser fires. Enemy takes 5." in laser["lines"]
    coolant = ask(game, about="slot", i=4)
    assert any("Boosted by the Amp" in line for line in coolant["lines"])
    assert game.to_data() == before
    assert ask(Game(), about="slot", i=0)["note"] == "Against a plain unarmoured target."
    assert ask(game, about="slot", i=99) is None
