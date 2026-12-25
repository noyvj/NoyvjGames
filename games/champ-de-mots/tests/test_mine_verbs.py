"""R4-PN-9, the verb compiler (champ_mine_verbs.py)."""


def test_the_right_rules_write_the_right_french(game_env):
    module = game_env.module
    forms = {v: [module.expected(v, p) for p in range(6)] for v in module.COMPILER_VERBS}
    assert forms["parler"] == ["je parle", "tu parles", "il parle", "nous parlons", "vous parlez", "ils parlent"]
    assert forms["habiter"][0] == "j'habite" and forms["attendre"][:3] == ["j'attends", "tu attends", "il attend"]
    assert forms["finir"] == ["je finis", "tu finis", "il finit", "nous finissons", "vous finissez", "ils finissent"]
    assert forms["vendre"][2] == "il vend" and forms["vendre"][5] == "ils vendent"


def test_green_tests_water_once_and_save(game_env):
    module, state = game_env.module, game_env.state
    module.show_tool("compiler")
    module.choose_verb("finir")
    for person, ending in enumerate(module.ENDINGS["ir"]):
        module.set_rule(person, ending)
    module.set_rule(0, "e")
    assert [ok for ok, _w in module.run_tests()] == [False, True, True, True, True, True]
    module.set_rule(0, "is")
    module.run_tests()
    module.run_tests()
    module.render()
    assert module.green_total() == 6
    assert module.practice_ledger["compiler"]["correct"] == 6
    assert module.plot_for_fr("finir").last_watered == state.current_day
    assert state.plots_by_id["fren152-w2-grammar002"].last_watered == state.current_day
    assert game_env.elements["compiler-result-0"].innerText == "✓ je finis"
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.green_total() == 0
    module.load_state(saved)
    assert module.green_total() == 6
