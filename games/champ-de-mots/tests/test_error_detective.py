"""L-4: the error detective. One planted mistake per sentence, only where the catalog proves it wrong; tap the word, pick the
fix; one practice entry per sentence; nothing is lost on a wrong tap."""
import random


def _by_id(game_env):
    return {n.id: n for n in game_env.elements["detective-panel"].descendants() if n.id}


def _each_challenge(module, kind):
    return [c for _seq, s in module.sentence_pool() if (c := module.plant_mistake(s, kind)) is not None]


def test_every_kind_can_be_planted_in_a_useful_number_of_course_sentences(game_env):
    module = game_env.module
    counts = {kind: len(_each_challenge(module, kind)) for kind in module.KINDS}
    print(counts)
    assert all(n >= 4 for n in counts.values()), counts
    assert len(module.sentence_pool()) > 250


def test_a_gender_mistake_pairs_the_wrong_article_with_a_noun_of_known_gender(game_env):
    module = game_env.module
    genders = module.noun_genders()
    for c in _each_challenge(module, "gender"):
        words = module._words_of(c["wrong_sentence"])
        article, noun = words[c["index"]].lower(), words[c["index"] + 1].lower()
        assert noun not in module.TWO_GENDER_NOUNS
        assert genders[noun] == ("le" if article in ("la", "une") else "la")  # the planted article is the other gender
        assert c["fixed_word"].lower() in ("le", "la", "un", "une") and c["fixed_word"] in c["options"]
        assert module._words_of(c["right_sentence"])[c["index"]] == c["fixed_word"]


def test_an_accent_mistake_is_never_another_word_of_the_course(game_env):
    module = game_env.module
    known = module.known_words()
    for c in _each_challenge(module, "accent"):
        wrong = c["wrong_word"]
        assert wrong.lower() not in known and c["fixed_word"].lower() in known
        assert module._fold(c["fixed_word"]) == wrong and wrong != c["fixed_word"]


def test_an_auxiliary_mistake_only_swaps_to_a_helping_verb_that_cannot_be_right(game_env):
    module = game_env.module
    for c in _each_challenge(module, "auxiliary"):
        words = module._words_of(c["wrong_sentence"])
        index = c["index"]
        wrong, fixed, participle = words[index].lower(), c["fixed_word"].lower(), words[index + 1].lower()
        if fixed in module.ETRE_TO_AVOIR:  # an être verb written with avoir
            assert participle in module.ETRE_PARTICIPLES and wrong == module.ETRE_TO_AVOIR[fixed]
        else:  # an avoir verb written with être, only after je / nous
            assert fixed in module.AVOIR_TO_ETRE and participle not in module.ETRE_PARTICIPLES
            assert len(words) > index + 2  # something follows the participle, so it cannot be read as a passive or state


def test_an_agreement_mistake_uses_a_form_no_table_gives_for_that_subject(game_env):
    module = game_env.module
    tables = module.conjugation_tables()
    assert len(tables) >= 3
    for c in _each_challenge(module, "agreement"):
        words = module._words_of(c["wrong_sentence"])
        person = module.PERSON_OF_PRONOUN[words[c["index"] - 1].lower()]
        assert words[c["index"]].lower() not in {t[person] for t in tables}
        assert c["fixed_word"].lower() in {t[person] for t in tables}


def test_every_challenge_changes_exactly_one_word_and_offers_the_right_fix(game_env):
    module = game_env.module
    for kind in module.KINDS:
        for c in _each_challenge(module, kind):
            right, wrong = module._words_of(c["right_sentence"]), module._words_of(c["wrong_sentence"])
            assert len(right) == len(wrong) and [i for i, (a, b) in enumerate(zip(right, wrong)) if a != b] == [c["index"]]
            assert c["fixed_word"] in c["options"] and (c["wrong_word"] in c["options"] or kind == "accent")
            assert len(set(c["options"])) == len(c["options"]) >= 2


def test_the_accent_kind_leans_a_little_more_when_accent_slips_show_in_the_digest(game_env):
    module = game_env.module
    assert module.kind_weights() == {"gender": 1, "accent": 1, "auxiliary": 1, "agreement": 1}
    module.error_pattern_counts[module.ERROR_PATTERN_ACCENT] = 3
    assert module.kind_weights()["accent"] == 4
    module.error_pattern_counts[module.ERROR_PATTERN_ACCENT] = 99
    assert module.kind_weights()["accent"] == 5


def test_a_clean_round_taps_the_word_then_the_fix_and_counts_one_practice_entry(game_env):
    module = game_env.module
    game_env.elements["detective-toggle-button"].dispatch("click", None)
    _by_id(game_env)["detective-start-button"].dispatch("click", None)
    c = module.detective["challenge"]
    before = module.practice_score()
    _by_id(game_env)[f"detective-word-{c['index']}"].dispatch("click", None)
    assert module.detective["phase"] == "fix"
    _by_id(game_env)[f"detective-option-{c['fixed_word']}"].dispatch("click", None)
    assert module.detective["phase"] == "done"
    assert module.practice_ledger["detective"] == {**module.practice_ledger["detective"], "correct": 1, "total": 1}
    assert module.practice_score() == before + 1
    text = " ".join(n.innerText for n in game_env.elements["detective-panel"].descendants())
    assert "Fixed." in text and c["fixed_word"] in text


def test_a_wrong_tap_or_wrong_fix_costs_nothing_but_the_round_no_longer_counts_as_right(game_env):
    module = game_env.module
    game_env.elements["detective-toggle-button"].dispatch("click", None)
    _by_id(game_env)["detective-start-button"].dispatch("click", None)
    c = module.detective["challenge"]
    other = next(i for i in range(len(module._words_of(c["wrong_sentence"]))) if i != c["index"])
    _by_id(game_env)[f"detective-word-{other}"].dispatch("click", None)
    assert module.detective["phase"] == "find" and "nothing is lost" in module.detective["message"]
    _by_id(game_env)[f"detective-word-{c['index']}"].dispatch("click", None)
    wrong_option = next(o for o in c["options"] if o != c["fixed_word"])
    _by_id(game_env)[f"detective-option-{wrong_option}"].dispatch("click", None)
    assert module.detective["phase"] == "fix"
    _by_id(game_env)[f"detective-option-{c['fixed_word']}"].dispatch("click", None)
    ledger = module.practice_ledger["detective"]
    assert (ledger["correct"], ledger["total"]) == (0, 1)  # counted as an attempt, no point, nothing lost


def test_the_hint_names_the_kind_without_giving_the_word(game_env):
    module = game_env.module
    game_env.elements["detective-toggle-button"].dispatch("click", None)
    _by_id(game_env)["detective-start-button"].dispatch("click", None)
    c = module.detective["challenge"]
    _by_id(game_env)["detective-hint-button"].dispatch("click", None)
    text = " ".join(n.innerText for n in game_env.elements["detective-panel"].descendants())
    assert module.KIND_NAMES[c["kind"]] in text and c["fixed_word"] not in text.split("Hint:")[1].replace(".", " ").split()


def test_it_moves_no_plot_and_saves_nothing(game_env):
    module = game_env.module
    plots = [(p.stage, p.interval_days, p.next_due) for p in module.state.plots]
    keys = set(module.get_state())
    module.start_challenge(random.Random(5))
    module.pick_word(module.detective["challenge"]["index"])
    module.choose_fix(module.detective["challenge"]["fixed_word"])
    assert [(p.stage, p.interval_days, p.next_due) for p in module.state.plots] == plots
    assert set(module.get_state()) - keys <= {"practice_ledger"} or set(module.get_state()) == keys
