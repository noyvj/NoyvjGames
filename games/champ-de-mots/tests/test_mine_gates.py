"""R4-PN-11, the grammar rule board (champ_mine_gates.py)."""

SENTENCES = (
    "Les chats dorment.", "Les fleurs sont rouges.", "La maison est petite.", "Je ne mange pas de pain.",
    "Je bois de l'eau.", "Cet homme est grand.", "Ces chaussures sont noires.", "Je vais à la plage.",
    "Nous allons à l'école.", "C'est mon amie.", "Elle est allée à Paris.", "Les filles sont arrivées.",
)


def test_each_gate_opens_on_exactly_the_right_french_and_waters(game_env):
    module, state = game_env.module, game_env.state
    module.show_tool("gates")
    assert len(module.GATE_LEVELS) == len(SENTENCES)
    for level, expected in enumerate(SENTENCES):
        module.open_level(level)
        module.render()
        assert module.check_gate() is False
        for i, tile in enumerate(module.GATE_LEVELS[level][2]):
            if not isinstance(tile, str):
                module.slide(i, tile[2] - tile[1])
        assert module.sentence() == expected
        assert module.check_gate() is True
        assert state.plots_by_id[module.GATE_LEVELS[level][3]].last_reviewed is not None
    assert module.practice_ledger["gates"]["correct"] == 12
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.gates["open"] == []
    module.load_state(saved)
    assert len(module.gates["open"]) == 12
