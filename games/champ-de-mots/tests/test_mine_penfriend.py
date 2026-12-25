"""R4-PN-7, the pen-friend (champ_mine_penfriend.py)."""


def _index(module, thread, right):
    node = module.thread_node(thread)
    return next(i for i, o in enumerate(module.replies(thread, node)) if (o[2] is not None) == right)


def test_every_branch_reaches_an_ending_and_every_node_offers_right_and_wrong(game_env):
    module = game_env.module
    for thread, nodes in module.NODES.items():
        for node, (_fr, _en, options) in nodes.items():
            if options:
                assert any(o[2] is None for o in options) and any(o[2] is not None for o in options)
                assert all(o[2] is None or o[2] in nodes for o in options)


def test_every_listed_word_has_a_plot(game_env):
    module, state = game_env.module, game_env.state
    missing = [w for nodes in module.NODES.values() for _f, _e, options in nodes.values() for o in options
               for w in o[3] if w not in state.plots_by_id and module.plot_for_fr(w) is None]
    assert missing == []


def test_a_right_reply_waters_counts_and_saves_a_wrong_one_stays(game_env):
    module, state = game_env.module, game_env.state
    module.show_tool("penfriend")
    assert module.open_thread("hello")
    assert module.reply(_index(module, "hello", False)) is False
    assert module.thread_node("hello") == "start"
    assert module.reply(_index(module, "hello", True)) is True
    assert module.plot_for_fr("salut").last_watered == state.current_day
    while module.NODES["hello"][module.thread_node("hello")][2]:
        module.reply(_index(module, "hello", True))
    module.render()
    assert len(module.pen["endings"]) == 1
    assert module.practice_ledger["penfriend"]["total"] == len(module.pen["log"]) + 1
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.pen["endings"] == []
    module.load_state(saved)
    assert len(module.pen["endings"]) == 1
