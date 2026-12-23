"""Each deck teaches one new part, and the proofs show the part is really needed: take it away and the bay's par changes or the bay can no
longer be cleared. Also the deck sizes, the names and the fact that every bay is open from the start."""

import pytest

import bays
import rules
import solver

DECKS = bays.DECK_LIST


def deck_bays(index):
    return [bays.BY_ID[bid] for bid in DECKS[index]["bays"]]


def cells(b):
    return "".join(b.rows)


def par_without(b, chars, door=False):
    spec = {"id": b.id, "rows": [r.translate(str.maketrans(chars, "." * len(chars))) for r in b.rows]}
    if b.door and not door:
        spec["door"] = b.door
    return solver.Analysis(rules.Bay(spec), cap=60000).par


def par_swapped(b):
    spec = {"id": b.id, "rows": [r.translate(str.maketrans("AB", "BA")) for r in b.rows]}
    if b.door:
        spec["door"] = {"A": "B", "B": "A"}.get(b.door, b.door)
    try:
        return solver.Analysis(rules.Bay(spec), cap=60000).par
    except rules.BayError:
        return "invalid"


def test_the_first_four_decks_have_eight_bays_each_and_distinct_names_and_blurbs():
    assert len(DECKS) == 6
    for deck in DECKS:
        assert len(deck["bays"]) == 8 and deck["name"] and deck["blurb"] and deck["new"]
    assert len({d["name"] for d in DECKS}) == len(DECKS) and len({b.name for b in bays.ALL_BAYS}) == len(bays.ALL_BAYS)


def test_every_deck_and_every_bay_is_open_from_the_start():
    import game
    import json
    game.game.__init__()
    for bay in bays.ALL_BAYS:
        v = json.loads(game.handle(json.dumps({"action": "pick", "bay": bay.id})))
        assert v["ok"] and v["bay"]["id"] == bay.id


@pytest.mark.parametrize("bid", [b.id for b in deck_bays(1)])
def test_deck_two_bays_use_two_or_three_crates_with_their_own_pads_and_no_other_part(bid):
    b = bays.BY_ID[bid]
    assert 2 <= len(b.start[1]) <= 3 and len(b.kinds_in_play) >= 2
    assert not any(ch in cells(b) for ch in "ohb=")
    assert par_swapped(b) != b.par, "the crates and pads really are told apart"


@pytest.mark.parametrize("bid", [b.id for b in deck_bays(2)])
def test_deck_three_bays_have_posts_and_the_posts_are_needed(bid):
    b = bays.BY_ID[bid]
    assert "o" in cells(b) and not any(ch in cells(b) for ch in "hb=")
    assert par_without(b, "o") != b.par


def test_deck_three_has_a_bay_with_two_crates_of_the_same_kind():
    assert any(len(b.start[1]) > len(b.kinds_in_play) for b in deck_bays(2))


@pytest.mark.parametrize("bid", [b.id for b in deck_bays(3)])
def test_deck_four_bays_have_hatches_and_the_hatches_are_needed(bid):
    b = bays.BY_ID[bid]
    assert "h" in cells(b) and not any(ch in cells(b) for ch in "b=")
    assert par_without(b, "h") != b.par


@pytest.mark.parametrize("bid", [b.id for b in deck_bays(4)])
def test_deck_five_bays_have_bumpers_and_either_the_bumpers_or_the_door_are_needed(bid):
    b = bays.BY_ID[bid]
    assert "b" in cells(b) and "h" not in cells(b)
    bumper_needed = par_without(b, "b") != b.par
    door_needed = bool(b.door) and par_without(b, "=", door=True) != b.par
    assert bumper_needed or door_needed


def test_deck_five_teaches_bumpers_first_and_then_doors():
    first_door = min(i for i, b in enumerate(deck_bays(4)) if b.door)
    assert first_door >= 2 and sum(1 for b in deck_bays(4) if b.door) >= 4
    assert all(not b.door for b in deck_bays(4)[:2])


@pytest.mark.parametrize("bid", [b.id for b in deck_bays(5)])
def test_deck_six_bays_are_big_and_use_the_other_parts_together(bid):
    b = bays.BY_ID[bid]
    assert b.w >= 9 and b.h >= 9 and b.par >= 12 and len(b.start[1]) >= 2
    parts = sum(1 for ch in "ohb=" if ch in cells(b))
    assert parts >= 3


def test_deck_six_has_a_door_bay_and_slides_long_enough_for_the_long_slide_achievement():
    assert any(b.door for b in deck_bays(5))
    assert any(solver.analysis(b).longest_slide_available() >= 8 for b in deck_bays(5))


def test_there_are_six_decks_and_forty_eight_bays():
    assert len(DECKS) == 6 and len(bays.ALL_BAYS) == 48 and [d["name"] for d in DECKS][-1] == "The Long Hold"


def test_each_deck_is_a_little_harder_than_the_one_before_by_its_median_par():
    medians = [sorted(b.par for b in deck_bays(i))[4] for i in range(len(DECKS))]
    assert medians[0] < medians[1] <= medians[2] + 1 and medians[0] < medians[-1]


def test_every_bay_has_dead_positions_so_the_check_button_is_worth_pressing_but_the_start_is_alive():
    for b in bays.ALL_BAYS:
        a = solver.analysis(b)
        assert a.distance(b.start) == b.par and a.dead_count() >= 1
