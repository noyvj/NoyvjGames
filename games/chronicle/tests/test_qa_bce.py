"""QA-1: dates before the common era read properly in the case file and the dig site, and their squares stay dug."""
import copy

import dig
import puzzles
from puzzle import span_words

SET = "presidents-sample"


def test_a_span_of_years_is_worded_on_both_sides_of_the_common_era():
    assert span_words(1789, 100) == "the 1700s" and span_words(1789, 10) == "the 1780s"
    assert span_words(-431, 100) == "500 to 401 BCE" and span_words(-431, 10) == "440 to 431 BCE"
    assert span_words(14, 100) == "1 to 99"


def test_the_case_clues_for_a_moment_before_the_common_era(g):
    cset = copy.copy(g.SETS[SET])
    hidden = cset.event_order[0]
    cset.events = dict(cset.events)
    cset.events[hidden] = dict(cset.events[hidden], date="-0431")
    clues = dict(puzzles.case_clues(cset, hidden, cset.event_order[:8]))
    assert clues["The century"] == "It happened in 500 to 401 BCE."
    assert clues["The decade"] == "It happened in 440 to 431 BCE."


def test_a_dug_square_in_a_layer_before_the_common_era_survives_a_load(g, monkeypatch):
    monkeypatch.setattr(dig, "layers", lambda cset: [(-500, {0: cset.event_order[0]}, 8)])
    g.load_state({"dug": ["%s:-500:3" % SET, "%s:-500:99" % SET, "nonsense"]})
    assert g.get_state()["dug"] == ["%s:-500:3" % SET]
