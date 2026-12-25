"""CHMG-30 Tutorial Remix: the three tutorial formats over chosen weeks, correct French and the practice ledger."""
import random

import pytest


@pytest.mark.parametrize("args, expected", [
    (("parler", "tu", "es"), ("Tu parles.", "Tu ne parles pas.", "Est-ce que tu parles ?")),
    (("écouter", "je", "e"), ("J'écoute.", "Je n'écoute pas.", "Est-ce que j'écoute ?")),
    (("arriver", "elles", "ent"), ("Elles arrivent.", "Elles n'arrivent pas.", "Est-ce qu'elles arrivent ?")),
    (("étudier", "nous", "ons"), ("Nous étudions.", "Nous n'étudions pas.", "Est-ce que nous étudions ?")),
    (("chanter", "il", "e"), ("Il chante.", "Il ne chante pas.", "Est-ce qu'il chante ?")),
])
def test_the_rewrite_sentences(game_env, args, expected):
    assert game_env.module.rewrite_sentences(*args) == expected


def test_a_round_mixes_the_three_formats_from_the_chosen_weeks_only(game_env):
    module = game_env.module
    round_ = module.build_round(1, 6, random.Random(3))
    assert len(round_) == 10
    assert {q["kind"] for q in round_} == {"blank", "match", "rewrite"}
    for question in round_:
        assert 1 <= question["seq"] <= 6
        if question["kind"] == "blank":
            assert "_____" in question["text"] and question["answer"] in question["options"]


def test_playing_a_round_counts_every_answer(game_env):
    module = game_env.module
    module.remix.update({"from": 1, "to": 6})
    module.start_remix(random.Random(5))
    answers = 0
    while module.remix_question() is not None:
        question = module.remix_question()
        if question["kind"] == "blank":
            assert module.answer_blank(question["answer"]) is True
            answers += 1
        elif question["kind"] == "rewrite":
            assert module.answer_rewrite(question["answer"]) is True
            answers += 1
        else:
            for number in range(len(question["pairs"])):
                module.pick_french(number)
                assert module.pick_english(number) is True
                answers += 1
    entry = module.practice_ledger["remix"]
    assert entry["total"] == entry["correct"] == answers
    assert module.remix["phase"] == "done" and module.remix["right"] == module.remix["asked"]
    assert any("remix" in counts for counts in module.week_play.values())


def test_the_panel_opens(game_env):
    game_env.elements["remix-toggle-button"].dispatch("click", None)
    assert game_env.elements["remix-panel"].hidden is False
