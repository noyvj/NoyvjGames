"""R4-PN phrase packs (champ_mine_phrases.py)."""
import random


def _play(module, run, start, mode):
    assert start()
    while run.active:
        question = run.items[run.index][0]
        assert len(set(question["choices"])) == 4 and question["answer"] in question["choices"]
        module.render()
        run.answer(question["answer"])
    module.render()
    assert module.practice_ledger[mode]["correct"] == len(run.items) == 10


def test_the_rights_pack_counts_and_every_word_link_exists(game_env):
    module = game_env.module
    module.show_tool("rights")
    module.render()
    assert all(module.plot_for_fr(w) is not None for _n, rows in module.RIGHTS for _f, _e, w in rows if w)
    _play(module, module.rights_run, module.start_rights, "rights")
    assert module.pack_questions("x", module.RIGHTS, random.Random(1))


def test_the_banter_pack_counts(game_env):
    module = game_env.module
    module.show_tool("banter")
    _play(module, module.banter_run, module.start_banter, "banter")
