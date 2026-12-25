"""CHMG-31 Pronoun Pinball: hand-written sentences, six slots and the practice ledger."""
import random


def test_every_sentence_holds_its_noun_and_uses_its_pronoun(game_env):
    module = game_env.module
    for slot, (sentence, noun, rewritten) in module.all_balls():
        assert sentence.count(noun) == 1, sentence
        words = rewritten.lower().replace("’", "'").replace("j'", "j' ").replace("l'", "l' ").split()
        words = [w.strip(".") for w in words]
        forms = {"le": {"le", "l'"}, "la": {"la", "l'"}, "en": {"en", "j'en"}, "y": {"y"}}.get(slot, {slot})
        assert forms & set(words), (slot, rewritten)
    assert len({sentence for _slot, (sentence, _n, _r) in module.all_balls()}) == 30


def test_shooting_counts_and_explains_a_miss(game_env):
    module = game_env.module
    module.start_pinball(random.Random(2))
    first = module.current_ball()
    assert module.shoot(first[0]) is True
    second = module.current_ball()
    wrong = next(slot for slot in module.SLOTS if slot != second[0])
    assert module.shoot(wrong) is False
    assert second[1][2] in module.pinball["last"] and module.HINTS[second[0]] in module.pinball["last"]
    while module.current_ball() is not None:
        module.shoot(module.current_ball()[0])
    entry = module.practice_ledger["pinball"]
    assert entry["total"] == 10 and entry["correct"] == 9
    assert module.pinball["phase"] == "done" and sum(module.pinball["caught"].values()) == 9


def test_the_panel_opens(game_env):
    game_env.elements["pinball-toggle-button"].dispatch("click", None)
    assert game_env.elements["pinball-panel"].hidden is False
