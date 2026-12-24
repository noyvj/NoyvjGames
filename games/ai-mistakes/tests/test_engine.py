"""The proofs: every case runs its real model, every Mistake case has exactly its own kind of mistake and a single change that shows the
cause, every Fine case is stable. Plus the models themselves, the content lint and the no-clock, no-dice scan."""

import json
import re
from pathlib import Path

import pytest

import cases
import check_cases
import fix
import kinds
import models
import rubric
from casekit import UNSURE

GAME_DIR = Path(__file__).resolve().parent.parent
BANNED = ("job", "hire", "loan", "police", "arrest", "crime", "race", "gender", "religion", "medical", "patient", "disease", "diagnos",
          "salary", "prison", "weapon", "gun", "blood", "died", "dead", "kill", "school", "election")


@pytest.mark.parametrize("cid", [c["id"] for c in cases.ALL])
def test_case_passes_every_proof(cid):
    assert check_cases.check(cases.BY_ID[cid]) == []


def test_ids_and_chapters():
    assert len(set(c["id"] for c in cases.ALL)) == cases.TOTAL
    for chapter in cases.CHAPTERS:
        assert len(chapter["cases"]) == 6 and chapter["name"] and chapter["blurb"]


def test_every_case_is_complete_and_its_ids_line_up():
    for c in cases.ALL:
        ids = [e["id"] for e in c["train"] + c["spares"]]
        assert len(ids) == len(set(ids)), c["id"]
        assert c["title"] and c["story"] and c["question"] and c["nudge"] and c["hint"] and c["why"], c["id"]
        assert c["truth"] == UNSURE or c["truth"] in c["labels"], c["id"]
        assert all(e["label"] in c["labels"] and e.get("really", e["label"]) in c["labels"] for e in c["train"] + c["spares"]), c["id"]
        assert set(c["look"]) <= {e["id"] for e in c["train"]}, c["id"]
        assert c["model"] in models.RUNNERS
        if c["model"] == "words":
            assert not c["features"] and c["input"]["text"]
        else:
            assert c["features"] and set(c["input"]["values"]) == {f["id"] for f in c["features"]}


def test_no_answer_is_stored_so_none_can_be_faked():
    for c in cases.ALL:
        assert not {"pip", "answer", "conf", "output"} & set(c), c["id"]


def test_models_are_deterministic_and_percentages_are_whole():
    for c in cases.ALL:
        a, b = models.run(c), models.run(c)
        assert a == b and a["label"] in c["labels"] and 0 <= a["conf"] <= 100 and isinstance(a["conf"], int) and a["working"]
    assert models.pct(1, 2) == 50 and models.pct(1, 3) == 33 and models.pct(2, 3) == 67 and models.pct(1, 8) == 13


def test_word_counter_skips_little_words():
    assert models.content_words("The soup was not good") == ["soup", "good"]


def test_fix_changes_one_example_and_never_edits_the_case():
    c = cases.ALL[0]
    before = json.dumps(c, sort_keys=True)
    assert len(fix.apply(c, {"op": "remove", "id": c["train"][0]["id"]})) == len(c["train"]) - 1
    assert len(fix.apply(c, {"op": "add", "id": c["spares"][0]["id"]})) == len(c["train"]) + 1
    changed = fix.apply(c, {"op": "relabel", "id": c["train"][0]["id"], "label": c["labels"][1]})
    assert changed[0]["label"] == c["labels"][1]
    assert fix.clean(c, {"op": "relabel", "id": c["train"][0]["id"], "label": c["train"][0]["label"]}) is None
    assert fix.clean(c, {"op": "nope", "id": "e1"}) is None and fix.clean(c, "e1") is None
    assert json.dumps(c, sort_keys=True) == before


def test_toy_domains_only():
    for c in cases.ALL:
        text = json.dumps(c).lower()
        for word in BANNED:
            assert not re.search(r"\b%s" % word, text), (c["id"], word)


def test_nothing_reads_a_clock_or_rolls_dice():
    for path in GAME_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(?:import|from)\s+(?:random|time|datetime|secrets)\b", text, re.M), path.name


def test_the_rubric_has_a_signature_for_every_kind():
    assert [k for k, _f in rubric.CHECKS] == list(kinds.IDS) and len(kinds.IDS) == 12


def test_the_whole_lab_is_36_cases_covering_all_twelve_kinds():
    assert cases.TOTAL == 36 and len(cases.CHAPTERS) == 6
    counts = {k: sum(1 for c in cases.ALL if c["kind"] == k) for k in kinds.IDS}
    assert all(v >= 2 for v in counts.values()), counts
    assert len(cases.FINE) >= 5 and len(cases.FINE) + len(cases.MISTAKES) == 36
    # enough mistake cases can be flipped to the truth for the "Fixed It" achievement
    assert sum(1 for c in cases.MISTAKES if c["truth"] != UNSURE and c["kind"] != "right_wrong") >= 10


def test_stories_and_titles_are_all_different():
    for field in ("title", "story", "nudge", "why"):
        values = [c[field] for c in cases.ALL]
        assert len(values) == len(set(values)), field
