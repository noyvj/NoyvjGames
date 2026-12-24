"""L-3: the city-by-city voyage."""


def _voyage(env):
    import champ_voyage

    return champ_voyage


def _play(voyage, index, wrong=0):
    assert voyage.start_city(index)
    misses = 0
    while voyage.leg["question"] is not None:
        answer = voyage.leg["question"]["answer"]
        if misses < wrong:
            misses += 1
            voyage.leg["retries"] = 0
            voyage.answer_city("certainly not this")
        else:
            voyage.answer_city(answer)
    return voyage.leg["right"]


def test_the_route_covers_every_course_week_once_and_is_multiple_choice(game_env):
    voyage = _voyage(game_env)
    weeks = [w for _city, ws in voyage.CITIES for w in ws]
    assert sorted(weeks) == [row.sequence for row in game_env.state.rows] and len(voyage.CITIES) == 11
    for index in range(len(voyage.CITIES)):
        voyage.progress["cleared"] = index
        assert voyage.start_city(index) and voyage.leg["question"]["mode"] == "choice"


def test_four_right_opens_the_next_city_and_less_loses_nothing(game_env):
    voyage, module = _voyage(game_env), game_env.module
    assert voyage.start_city(1) is False
    assert _play(voyage, 0, wrong=2) == 3
    assert voyage.progress["cleared"] == 0 and voyage.progress["best"][0] == 3
    assert _play(voyage, 0, wrong=1) == 4
    assert voyage.progress["cleared"] == 1 and voyage.city_open(1)
    assert module.practice_ledger["voyage"]["total"] == 10 and module.practice_ledger["voyage"]["correct"] == 7


def test_perks_unlock_with_cities_and_work(game_env):
    voyage = _voyage(game_env)
    assert voyage.perk_count("hint") == 0 and voyage.perk_count("retry") == 0
    for index in range(8):
        assert _play(voyage, index) == 5
    assert voyage.perk_count("hint") == 2 and voyage.perk_count("retry") == 2
    assert voyage.stars() == 8
    voyage.start_city(8)
    choices = voyage.leg["question"]["choices"]
    assert voyage.use_hint() is True and voyage.leg["hints"] == 1
    assert voyage.leg["question"]["answer"] not in voyage.leg["hidden"]
    assert 0 < len(voyage.leg["hidden"]) <= 2 and len(choices) - len(voyage.leg["hidden"]) >= 2
    number = voyage.leg["number"]
    assert voyage.answer_city("certainly not this") is False
    assert voyage.leg["number"] == number and voyage.leg["retries"] == 1
    assert voyage.answer_city(voyage.leg["question"]["answer"]) is True and voyage.leg["number"] == number + 1


def test_progress_is_saved_and_damage_is_ignored(game_env):
    voyage, module = _voyage(game_env), game_env.module
    assert "voyage" not in module.get_state()
    _play(voyage, 0)
    saved = module.get_state()
    assert saved["voyage"] == {"cleared": 1, "best": {"0": 5}}
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert voyage.progress == {"cleared": 0, "best": {}}
    module.load_state(saved)
    assert voyage.progress == {"cleared": 1, "best": {0: 5}}
    module.load_state({"version": 1, "current_day": 0, "plots": {},
                       "voyage": {"cleared": 99, "best": {"0": 9, "x": 2, "3": True, "2": 4}}})
    assert voyage.progress == {"cleared": 11, "best": {2: 4}}


def test_the_panel_drives_a_city(game_env):
    voyage = _voyage(game_env)
    game_env.elements["voyage-toggle-button"].dispatch("click", None)
    game_env.elements["voyage-city-0-button"].dispatch("click", None)
    question = voyage.leg["question"]
    index = question["choices"].index(question["answer"])
    game_env.elements[f"voyage-choice-{index}"].dispatch("click", None)
    assert voyage.leg["right"] == 1 and voyage.leg["number"] == 1
