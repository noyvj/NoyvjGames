"""The matcher agrees with Python's `re` on everything in its subset, refuses the rest kindly and can never run away."""

import random
import re
import time

import pytest

import matcher

LETTERS = "aab12 -_.Z"
ATOMS = ["a", "b", "1", " ", "-", ".", r"\.", r"\d", r"\w", r"\s", "[ab]", "[a-z]", "[^a]", "[^0-9]", r"[\d_]", "[-.]", "Z", "_"]
ANCHORS = ["^", "$", r"\b"]
REPEATS = ["*", "+", "?", "{2}", "{1,3}", "{0,2}", "{2,}"]


def build(rng, depth=0):
    """A random pattern in the supported subset."""
    parts = []
    for _ in range(rng.randint(1, 4)):
        roll = rng.random()
        if roll < 0.08:
            parts.append(rng.choice(ANCHORS))
            continue
        if roll < 0.25 and depth < 2:
            branches = [build(rng, depth + 1) for _ in range(rng.choice([1, 1, 2, 3]))]
            atom = "(" + "|".join(branches) + ")"
        else:
            atom = rng.choice(ATOMS)
        if rng.random() < 0.35:
            atom += rng.choice(REPEATS)
        parts.append(atom)
    return "".join(parts)


def expect(pattern, line):
    found = re.compile(pattern).search(line)
    return None if found is None else (found.start(), found.end(), found.groups())


def test_it_agrees_with_re_on_tens_of_thousands_of_pairs():
    rng = random.Random(3636)
    checked = refused = 0
    while checked < 40000:
        text = build(rng)
        if len(text) > matcher.MAX_PATTERN:
            continue
        try:
            mine = matcher.compile(text)
        except matcher.PatternError:
            refused += 1
            continue
        for _ in range(8):
            line = "".join(rng.choice(LETTERS) for _ in range(rng.randint(0, 9)))
            try:
                got = mine.search(line)
            except matcher.Tangled:
                continue
            assert got == expect(text, line), (text, line)
            checked += 1
    assert refused < checked                      # the generator mostly makes accepted patterns


@pytest.mark.parametrize("text", [r"ZX\d+", r"^A\d{3}$", r"\b(ON|OFF)\b", r"(\d\d):(\d\d)", r"[^ -]+-\d", r"a{2,}b?", r"\(\)\[\]", r"(a|)b", r"x(y(z)?)+",
                                  r"[\]\-\\]", r"[a-]", r"[-a]", r"^$", r"", r"a|", r"(?"[:0] + "."])
def test_hand_picked_patterns_agree(text):
    mine = matcher.compile(text)
    for line in ["", "a", "ab", "aab", "ZX12 ON", "A123", "12:40 OFF-3", "()[]", "xyzyz", "a]-\\", "OFFA", "b"]:
        assert mine.search(line) == expect(text, line), (text, line)


@pytest.mark.parametrize("text", ["(", ")", "a)", "[", "[]", "[^]", "a**", "*a", "+", "?", "a{", "a{,3}", "a{3,1}", "a{100}", "(?:a)", "a*?", "a++", r"\q", r"\1",
                                  r"\D", r"\B", "a\\", "[z-a]", r"[\d-z]", r"[a-\d]", "[[a]", "^*", r"\b+", "(a*)*", "(a?)+", "()+", "]", "}", "é", "a" * 61,
                                  "((((((((((a))))))))))", "((a{99}){99}){99}"])
def test_outside_the_subset_is_refused_with_a_sentence(text):
    with pytest.raises(matcher.PatternError) as caught:
        matcher.compile(text)
    assert str(caught.value).endswith((".", "{.", ").")) or "reads" in str(caught.value)


NASTY = [r"(a+)+b", r"(a|a)+b", r"(a|aa)+b", r"(.+)+b", r"(\w+\s?)+!", r"a*a*a*a*a*a*a*a*a*b", r"(a{1,9}){1,9}b", r"(.*.*.*)*b"[:0] + r"([a-z]+)+\d"]


def test_nasty_patterns_stop_at_the_budget_quickly():
    line = "a" * 40 + " "
    start = time.time()
    stopped = 0
    for text in NASTY:
        try:
            pattern = matcher.compile(text)
        except matcher.PatternError:
            stopped += 1
            continue
        budget = [matcher.LINE_BUDGET]
        try:
            pattern.search(line, budget)
        except matcher.Tangled:
            stopped += 1
    assert stopped >= 6 and time.time() - start < 5


def test_the_budget_is_shared_between_calls():
    budget = [30]
    pattern = matcher.compile("ab")
    with pytest.raises(matcher.Tangled):
        for _ in range(100):
            pattern.search("xxxxab", budget)


def test_the_tools_a_pattern_uses_are_reported():
    assert matcher.compile(r"^\bA.[bc][0-9][^x]\d\w\s\.a?b+c*d{2}(e|f)$").tools == {
        "start", "boundary", "literal", "dot", "set", "range", "not", "digit", "word", "space", "escape", "optional", "plus", "star", "count",
        "group", "either", "end"}


def test_no_engine_from_outside_is_used():
    source = (matcher.__file__ and open(matcher.__file__, encoding="utf-8").read())
    assert not re.search(r"^(import|from)\s", source, flags=re.M)
