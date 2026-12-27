"""Every shift card is proved against every parcel it could ever be sent: each line can be reached, no line is idle, and the belt is fair."""

import parcels
import pytest
import belt
import shifts

IDS = [s["id"] for s in shifts.SHIFTS]


def test_twelve_shifts_in_three_watches_of_four():
    assert len(shifts.SHIFTS) == 12 and len(set(IDS)) == 12
    for watch in shifts.WATCHES:
        assert sum(1 for s in shifts.SHIFTS if s["watch"] == watch["id"]) == 4


@pytest.mark.parametrize("sid", IDS)
def test_every_line_is_reachable_and_changes_some_answer(sid):
    shift = shifts.BY_ID[sid]
    rules = shift["rules"]
    everything = parcels.all_parcels(shifts.shows(shift))
    assert rules[-1][0] == {} and all(rule[0] for rule in rules[:-1]), "exactly the last line catches everything"
    assert 2 <= len(rules) <= 5
    hit = {parcels.line_for(rules, p) for p in everything}
    assert hit == set(range(len(rules))), "a line nothing can reach"
    for i in range(len(rules) - 1):
        without = rules[:i] + rules[i + 1:]
        assert any(parcels.answer(rules, p) != parcels.answer(without, p) for p in everything), ("idle line", sid, i + 1)


@pytest.mark.parametrize("sid", IDS)
def test_a_card_only_asks_about_what_its_parcels_show(sid):
    shift = shifts.BY_ID[sid]
    shows = shifts.shows(shift)
    for condition, bin_id in shift["rules"]:
        assert bin_id in parcels.BINS
        assert "stamp" in shows or "stamp" not in condition
        assert "weight" in shows or not {"over", "under"} & set(condition)
        for key in ("over", "under"):
            assert condition.get(key) not in parcels.WEIGHTS, "a parcel never weighs exactly the number on the card"


@pytest.mark.parametrize("sid", IDS)
def test_the_queue_is_the_same_each_time_and_uses_every_line(sid):
    rules = shifts.BY_ID[sid]["rules"]
    for attempt in range(1, 6):
        queue = belt.queue(sid, attempt)
        assert len(queue) == belt.PER_SHIFT
        assert belt._make(sid, attempt) == queue
        counts = [sum(1 for p in queue if parcels.line_for(rules, p) == i) for i in range(len(rules))]
        assert min(counts) >= belt.PER_SHIFT // len(rules)
    assert belt.queue(sid, 1) != belt.queue(sid, 2)


def test_the_words_read_as_sentences():
    assert parcels.condition_words({}) == "Everything else"
    assert parcels.condition_words({"mark": "leaking"}) == "Anything leaking"
    assert parcels.condition_words({"kind": "food", "mark": "frozen"}) == "Frozen food"
    assert parcels.condition_words({"stamp": False}) == "Anything unstamped"
    assert parcels.condition_words({"over": 20}) == "Anything over 20 kg"
    assert parcels.condition_words({"kind": "mail", "under": 10}) == "Mail under 10 kg"
    assert parcels.condition_words({"kind": "parts", "mark": "any"}) == "Parts with a warning mark"
    assert parcels.condition_words({"mark": "any", "stamp": True}) == "Anything stamped with a warning mark"
    assert parcels.line_words(({"stamp": False, "over": 20}, "airlock")) == "Anything unstamped over 20 kg → Airlock"


def test_the_clock_is_longer_when_slower_and_for_longer_cards_and_absent_in_practice():
    for sid in IDS:
        assert belt.limit_ms(sid, "practice") == 0
        assert belt.limit_ms(sid, "slower") > belt.limit_ms(sid, "normal") > belt.limit_ms(sid, "faster") >= 4500
    assert belt.limit_ms("e1", "normal") == 7000 and belt.limit_ms("n3", "normal") == 10000
