"""Reading Order's own rules: what the details prove, swapping, and that every bundle has exactly one order."""

import levels
import rules
import timeline


def test_every_bundle_has_exactly_one_order_and_is_found_muddled():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            docs = level["docs"]
            assert timeline.orders(docs, limit=3) == [level["answer"]], level["id"]
            assert level["answer"] != list(range(len(docs)))
            assert len({d["title"] for d in docs}) == len(docs)
            assert len({timeline.body(d) for d in docs}) == len(docs)
            total += 1
    assert total == 20


def test_every_stage_has_two_wordings_of_its_own():
    lines = [line for _, stages in timeline.THREADS.values() for stage in stages for line in stage]
    assert len(set(lines)) == len(lines) == len(timeline.THREADS) * timeline.STAGES * 2


def test_a_later_stage_means_a_later_paper():
    docs = [{"marks": [["well", 2]]}, {"marks": [["well", 0], ["dog", 1]]}, {"marks": [["dog", 1]]}]
    assert timeline.before(docs) == {(1, 0)}
    assert len(timeline.orders(docs, limit=10)) == 3
    assert timeline.linking_thread(docs, 1, 0) == "well" and timeline.linking_thread(docs, 0, 1) is None


def test_swapping_and_refusals():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    new, message = rules.move(level, work, {"do": "swap", "a": 3, "b": 0})
    assert new["order"] == [3, 1, 2, 0] and "1 and 4" in message and work == rules.start(level)
    for bad in ({"do": "swap", "a": 0, "b": 0}, {"do": "swap", "a": 0, "b": 4}, {"do": "swap", "a": True, "b": 2}, {"do": "burn", "a": 0, "b": 1}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"order": [0, 0, 1, 2]}) is None
