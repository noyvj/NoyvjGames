"""R4-PI-10: harbour mysteries."""


def click(env, action, arg=""):
    handled, sentence = env.module.handle_harbour(action, arg)
    env.module.render()
    return handled, sentence


def test_six_cases_each_with_three_logs_three_causes_one_right_and_a_source(game_env):
    cases = game_env.module.MYSTERY_CASES
    assert len(cases) == 6 and len({c[0] for c in cases}) == 6
    for _id, _title, log, causes, fact, page in cases:
        assert len(log) == 3 and len(causes) == 3 and fact and page
        assert sum(1 for _c, _l, why in causes if not why) == 1


def test_wrong_guess_lets_you_try_again_and_right_one_is_kept(game_env):
    m = game_env.module
    for i, case in enumerate(m.MYSTERY_CASES):
        click(game_env, "mystery:case", str(i))
        wrong = next(c for c, _l, why in case[3] if why)
        assert "Try again" in click(game_env, "mystery:guess", wrong)[1]
        assert case[0] not in m.keep_ids("mysteries")
        assert click(game_env, "mystery:guess", m.right_cause(case))[1].startswith("Solved")
    assert len(m.keep_ids("mysteries")) == 6
    assert click(game_env, "mystery:guess", "nonsense")[1] == ""
    assert click(game_env, "mystery:case", "99")[1] == ""
