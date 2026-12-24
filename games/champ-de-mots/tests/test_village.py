"""L-5: the village's neighbours and their daily requests."""


def _village(env):
    import champ_village

    return champ_village


def _serve(village, npc):
    assert village.open_request(npc)
    return village.answer_request(village.village_visit["question"]["answer"])


def test_every_neighbour_asks_for_french_and_keeps_the_same_request_all_day(game_env):
    village = _village(game_env)
    for npc in village.NEIGHBOUR_ORDER:
        question = village.request_question(npc)
        assert question["variant"].startswith(("en_to_fr", "example_en_to_fr")), question["variant"]
        assert village.request_question(npc)["plot_id"] == question["plot_id"]
        assert len(village.NEIGHBOURS[npc][5]) == len(village.LEVELS) - 1


def test_one_request_a_day_and_a_wrong_answer_only_waits(game_env):
    village, module = _village(game_env), game_env.module
    village.open_request("baker")
    assert village.answer_request("not it") is False
    assert village.points_of("baker") == 0 and village.village_visit["open"] == "baker"
    assert village.answer_request(village.village_visit["question"]["answer"]) is True
    assert village.points_of("baker") == 1 and village.served_today("baker")
    assert village.open_request("baker") is False
    assert module.practice_ledger["village"]["total"] == 2 and module.practice_ledger["village"]["correct"] == 1
    module.state.advance_day()
    assert _serve(village, "baker") is True and village.points_of("baker") == 2


def test_friendship_levels_open_the_story_in_order(game_env):
    village, module = _village(game_env), game_env.module
    assert village.story_lines("vet") == ()
    for _ in range(14):
        _serve(village, "vet")
        module.state.advance_day()
    assert village.level_of(village.points_of("vet")) == (6, "Dear friend", None)
    assert village.story_lines("vet") == village.NEIGHBOURS["vet"][5]


def test_friendships_are_saved_and_damage_is_ignored(game_env):
    village, module = _village(game_env), game_env.module
    assert "village" not in module.get_state()
    _serve(village, "tailor")
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert village.village == {}
    module.load_state(saved)
    assert village.points_of("tailor") == 1 and village.served_today("tailor")
    module.load_state({"version": 1, "current_day": 0, "plots": {},
                       "village": {"tailor": {"points": -4}, "ghost": {"points": 3}, "baker": "x", "vet": {"points": 2}}})
    assert village.village == {"vet": {"points": 2, "day": -1}}


def test_the_panel_asks_and_answers(game_env):
    village = _village(game_env)
    game_env.elements["village-toggle-button"].dispatch("click", None)
    game_env.elements["village-postman-ask-button"].dispatch("click", None)
    question = village.village_visit["question"]
    index = question["choices"].index(question["answer"])
    game_env.elements[f"village-postman-choice-{index}"].dispatch("click", None)
    assert village.points_of("postman") == 1
    assert "Friendship +1" in game_env.elements["village-note"].innerText
