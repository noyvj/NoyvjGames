"""L-7: cloze stories. Hand-written paragraphs from course vocabulary, easiest first, gaps answered by choosing a form;
each gap is one practice entry, nothing is lost for a wrong choice, no plot moves."""
import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
CATALOG = json.loads((GAME_DIR / "fren_combined_catalog.json").read_text(encoding="utf-8"))


def _atoms(text):
    return [a for a in re.split(r"[\s'’\-.,!?;:()/]+", text.lower()) if a]


def _first_week_of_each_word():
    first = {}
    for week in CATALOG["weeks"]:
        texts = [item.get("fr", "") for topic in week["topics"] for item in topic["items"]]
        texts += [b["fr"] for b in week.get("bonus_sentences", [])]
        for text in texts:
            for atom in _atoms(text):
                first.setdefault(atom, week["sequence"])
    return first


def _by_id(game_env):
    return {n.id: n for n in game_env.elements["cloze-panel"].descendants() if n.id}


def test_every_gap_answer_is_a_catalog_word_taught_by_the_stories_own_week(game_env):
    first = _first_week_of_each_word()
    for story in game_env.module.STORIES:
        for gap in story["gaps"]:
            word = gap["answer"]
            assert word in first, (story["id"], word)
            assert first[word] <= story["sequence"], (story["id"], word, first[word])


def test_each_story_has_matching_gaps_one_right_option_and_no_duplicates(game_env):
    for story in game_env.module.STORIES:
        numbers = [int(n) for n in re.findall(r"\{(\d+)\}", story["text"])]
        assert numbers == list(range(1, len(story["gaps"]) + 1)), story["id"]
        for gap in story["gaps"]:
            assert gap["options"].count(gap["answer"]) == 1
            assert len(set(gap["options"])) == len(gap["options"]) == 3
        assert story["en"] and story["title"]


def test_the_stories_run_from_easy_to_hard(game_env):
    sequences = [s["sequence"] for s in game_env.module.STORIES]
    assert sequences == sorted(sequences) and len(sequences) >= 6
    assert len({s["id"] for s in game_env.module.STORIES}) == len(sequences)


def test_filled_in_stories_read_as_the_intended_french(game_env):
    module = game_env.module
    lea = module.STORIES[0]
    text = module.MARKER.sub(lambda m: lea["gaps"][int(m.group(1)) - 1]["answer"], lea["text"])
    assert text == "Bonjour, je m'appelle Léa. J'habite à Lyon et je parle français et anglais. Mon frère travaille à Paris."
    paris = module.STORIES[-1]
    assert module.MARKER.sub(lambda m: paris["gaps"][int(m.group(1)) - 1]["answer"], paris["text"]) == (
        "Hier, elle est arrivée à Paris. Je suis allé au musée. Et mon frère est resté à la maison.")


def test_story_parts_mark_filled_current_and_later_gaps(game_env):
    module = game_env.module
    parts = module.story_parts(module.STORIES[0], 1, 1)
    kinds = [k for k, _t in parts if k != "text"]
    assert kinds == ["done", "now", "later"]
    assert ("done", "habite") in parts and parts.count(("now", "____")) == 1


def test_a_clean_run_through_a_story_scores_every_gap_and_shows_the_english(game_env):
    module = game_env.module
    game_env.elements["cloze-toggle-button"].dispatch("click", None)
    _by_id(game_env)["cloze-open-lea-button"].dispatch("click", None)
    before = module.practice_score()
    for gap in module.STORIES[0]["gaps"]:
        index = gap["options"].index(gap["answer"])
        _by_id(game_env)[f"cloze-option-{index}"].dispatch("click", None)
    assert module.practice_score() == before + 3
    assert module.practice_ledger["cloze"]["correct"] == 3 and module.practice_ledger["cloze"]["total"] == 3
    text = " ".join(n.innerText for n in game_env.elements["cloze-panel"].descendants())
    assert "Story finished: 3 of 3 gaps right on the first try." in text and "In English:" in text
    assert "cloze-next-button" in _by_id(game_env)


def test_a_wrong_choice_costs_nothing_and_that_gap_no_longer_scores(game_env):
    module = game_env.module
    game_env.elements["cloze-toggle-button"].dispatch("click", None)
    _by_id(game_env)["cloze-open-lea-button"].dispatch("click", None)
    gap = module.STORIES[0]["gaps"][0]
    wrong = next(i for i, o in enumerate(gap["options"]) if o != gap["answer"])
    _by_id(game_env)[f"cloze-option-{wrong}"].dispatch("click", None)
    assert module.cloze["gap"] == 0 and "nothing is lost" in _by_id(game_env)["cloze-message"].innerText
    _by_id(game_env)[f"cloze-option-{gap['options'].index(gap['answer'])}"].dispatch("click", None)
    assert module.cloze["gap"] == 1
    assert (module.practice_ledger["cloze"]["correct"], module.practice_ledger["cloze"]["total"]) == (0, 1)
    assert module.practice_score() == 0
    assert module.story_score() == (0, 1)


def test_the_list_can_return_and_nothing_is_saved_or_moved(game_env):
    module = game_env.module
    plots = [(p.stage, p.interval_days, p.next_due) for p in module.state.plots]
    keys = set(module.get_state())
    game_env.elements["cloze-toggle-button"].dispatch("click", None)
    _by_id(game_env)["cloze-open-hier-button"].dispatch("click", None)
    _by_id(game_env)["cloze-list-button"].dispatch("click", None)
    assert module.cloze["story"] is None and "cloze-open-hier-button" in _by_id(game_env)
    game_env.elements["cloze-close-button"].dispatch("click", None)
    assert [(p.stage, p.interval_days, p.next_due) for p in module.state.plots] == plots
    assert set(module.get_state()) == keys
