"""R4-CHMO-6: the Five-minute set picks due words, records each answer in the ledger and ends with a tally."""
import json


def answer_current(module, right=True):
    question = module.current_question
    module.submit_answer(question["answer"] if right else "zzz-not-this")


def test_a_fresh_farm_gets_ten_new_plots(game_env):
    module = game_env.module
    assert module.desk_five_start() == 10
    state = json.loads(module.desk_five_state())
    assert state["active"] and state["total"] == 10 and state["at"] == 1


def test_due_reviews_come_before_new_plots(game_env):
    module, state = game_env.module, game_env.state
    old = state.plots[5]
    module.water_plot(old)
    state.advance_day(2)
    assert module.five_minute_plots()[0] is old
    assert len(module.five_minute_plots()) == 10


def test_a_whole_set_counts_in_the_ledger_and_ends_with_a_summary(game_env):
    module = game_env.module
    module.desk_five_start()
    for number in range(10):
        answer_current(module, right=number != 3)
        module.on_next_practice_plot()
    state = json.loads(module.desk_five_state())
    assert state["done"] and not state["active"]
    assert (state["right"], state["answered"], state["watered"]) == (9, 10, 9)
    entry = module.practice_ledger["fiveminute"]
    assert entry["total"] == 10 and entry["correct"] == 9
    assert not module.practice_open


def test_closing_the_question_leaves_the_set(game_env):
    module = game_env.module
    module.desk_five_start()
    module.close_practice()
    assert json.loads(module.desk_five_state())["active"] is False
    module.open_practice(game_env.state.plots[30].plot_id)
    answer_current(module)
    assert module.practice_ledger["fiveminute"]["total"] == 0
