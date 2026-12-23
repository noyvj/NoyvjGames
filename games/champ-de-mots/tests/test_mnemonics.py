"""L-13: personal memory stickers. Written after a missed answer in the practice panel, shown in the phrasebook and in
'My stickers', saved only once one exists, never touching a plot's schedule."""
import json


def _miss(game_env, plot_id=None):
    module = game_env.module
    plot = game_env.plot(plot_id) if plot_id else module.state.plots[0]
    module.open_practice(plot.plot_id)
    wrong = next(c for c in module.current_question["choices"] if c != module.current_question["answer"])
    module.submit_answer(wrong)
    return plot


def _find(game_env, element_id):
    for node in game_env.elements["practice-sticker"].descendants():
        if node.id == element_id:
            return node
    raise AssertionError(element_id)


def test_the_sticker_box_stays_hidden_until_a_miss(game_env):
    module = game_env.module
    plot = module.state.plots[0]
    module.open_practice(plot.plot_id)
    assert game_env.elements["practice-sticker"].hidden is True
    _miss(game_env, plot.plot_id)
    assert game_env.elements["practice-sticker"].hidden is False
    assert _find(game_env, "practice-sticker-write-button").innerText.startswith("Write a sticker")


def test_a_correct_answer_shows_no_sticker_box(game_env):
    module = game_env.module
    plot = module.state.plots[0]
    module.open_practice(plot.plot_id)
    module.submit_answer(module.current_question["answer"])
    assert game_env.elements["practice-sticker"].hidden is True


def test_write_a_sticker_after_a_miss_and_it_is_saved_and_reloaded(game_env):
    module = game_env.module
    plot = _miss(game_env)
    _find(game_env, "practice-sticker-write-button").dispatch("click", None)
    field = _find(game_env, "practice-sticker-input")
    assert field.value.startswith(f"{plot.items[0]['fr']} = ")  # the starter names the word and its meaning
    assert field.value.endswith("My hook:")
    field.value = "I picture a big red door"
    _find(game_env, "practice-sticker-save-button").dispatch("click", None)
    assert module.get_sticker(plot.plot_id) == "I picture a big red door"
    assert "I picture a big red door" in " ".join(n.innerText for n in game_env.elements["practice-sticker"].descendants())
    data = json.loads(json.dumps(module.get_state()))
    assert data["stickers"] == {plot.plot_id: "I picture a big red door"}
    module.stickers.clear()
    module.load_state(data)
    module.load_state(data)  # loading twice gives the same result as once
    assert module.get_sticker(plot.plot_id) == "I picture a big red door"


def test_editing_and_removing_a_sticker(game_env):
    module = game_env.module
    plot = _miss(game_env)
    module.set_sticker(plot.plot_id, "first")
    module.render()
    _find(game_env, "practice-sticker-edit-button").dispatch("click", None)
    field = _find(game_env, "practice-sticker-input")
    assert field.value == "first"
    field.value = "second"
    _find(game_env, "practice-sticker-save-button").dispatch("click", None)
    assert module.get_sticker(plot.plot_id) == "second"
    _find(game_env, "practice-sticker-remove-button").dispatch("click", None)
    assert module.get_sticker(plot.plot_id) == ""
    assert "stickers" not in module.get_state()


def test_a_sticker_never_changes_the_plots_schedule(game_env):
    module = game_env.module
    plot = _miss(game_env)
    before = (plot.ease_factor, plot.interval_days, plot.next_due, plot.stage)
    module.set_sticker(plot.plot_id, "hook")
    module.render()
    assert (plot.ease_factor, plot.interval_days, plot.next_due, plot.stage) == before


def test_an_old_save_without_stickers_loads_and_bad_values_are_dropped(game_env):
    module = game_env.module
    data = module.get_state()
    assert "stickers" not in data
    module.load_state(data)
    assert module.stickers == {}
    good = module.state.plots[0].plot_id
    data["stickers"] = {good: "  ok   hook ", "nope": "x", good + "-2": 5, 7: "y"}
    module.load_state(data)
    assert module.stickers == {good: "ok hook"}
    module.load_state({**data, "stickers": "garbage"})
    assert module.stickers == {}


def test_a_sticker_is_capped_in_length_and_count(game_env):
    module = game_env.module
    plot_id = module.state.plots[0].plot_id
    module.set_sticker(plot_id, "x" * 500)
    assert len(module.get_sticker(plot_id)) == module.STICKER_MAX_CHARS
    for plot in module.state.plots[: module.STICKER_LIMIT + 5]:
        module.set_sticker(plot.plot_id, "a")
    assert len(module.stickers) == module.STICKER_LIMIT


def test_the_suggestion_uses_the_plots_own_data_and_the_weeds_look_alike(game_env):
    module = game_env.module
    plot = next(p for p in module.state.plots if p.topic_type != "grammar" and module.weeds_confusions_for(p))
    text = module.suggest_sticker(plot)
    assert plot.items[0]["fr"] in text
    for other in module.weeds_confusions_for(plot):
        assert other in text
    assert text.endswith("My hook:")


def test_the_phrasebook_and_the_stickers_panel_show_the_sticker(game_env):
    module = game_env.module
    plot = module.state.plots[0]
    module.toggle_phrasebook(plot.plot_id)
    module.set_sticker(plot.plot_id, "pink cat")
    module.phrasebook_open = True
    module.render()
    texts = [n.innerText for n in game_env.elements["phrasebook-list"].descendants()]
    assert "Sticker: pink cat" in texts
    game_env.elements["stickers-toggle-button"].dispatch("click", None)
    panel_text = " ".join(n.innerText for n in game_env.elements["stickers-panel"].descendants())
    assert "pink cat" in panel_text and "Stickers written: 1." in panel_text
    remove = next(n for n in game_env.elements["stickers-panel"].descendants() if n.id == f"stickers-remove-{plot.plot_id}-button")
    remove.dispatch("click", None)
    assert module.get_sticker(plot.plot_id) == ""
