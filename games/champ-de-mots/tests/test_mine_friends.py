"""R4-PN friends (champ_mine_friends.py)."""
import random


def _finish(run):
    while run.active:
        run.answer(run.items[run.index][0]["answer"])


def test_one_code_gives_both_seats_the_same_words_and_waters(game_env):
    module, state = game_env.module, game_env.state
    module.show_tool("duet")
    code = module.make_code(random.Random(3))
    french = module.duet_questions(code, "fr")
    english = module.duet_questions(code, "en")
    assert len(french) == 10 and [p for _q, p in french] == [p for _q, p in english]
    for (a, plot_id), (b, _same) in zip(french, english):
        assert a["prompt"] == b["answer"] and b["prompt"] == a["answer"] and len(set(a["choices"])) == 4
    assert module.take_seat("en", code.lower())
    _finish(module.duet_run)
    module.render()
    assert module.practice_ledger["duet"]["correct"] == 10
    assert state.plots_by_id[english[0][1]].last_watered == state.current_day
    assert module.get_state()["mine"]["duet"] == {"together": 1}
    assert not module.take_seat("fr", "DUET-04-AB")
