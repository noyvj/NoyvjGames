"""The Station Card and wave codecs: round trips over thousands of station states, every single typo caught."""

import itertools
import re

import pytest

import card
import deeds


def masks():
    """Thousands of deterministic patterns: every single room, every pair, rings and arithmetic mixes."""
    yield set()
    yield set(deeds.ORDER)
    for a, b in itertools.combinations_with_replacement(range(60), 2):
        yield {deeds.ORDER[a], deeds.ORDER[b]}
    for k in range(2000):
        bits = (k * 0x9E3779B97F4A7C15) % (1 << 60)
        yield card.rooms_of(bits)


def names():
    return [[a, n] for a in range(len(card.ADJECTIVES)) for n in range(len(card.NOUNS))]


def test_cards_round_trip_over_thousands_of_masks_and_every_name():
    all_names = names()
    for i, lit in enumerate(masks()):
        name = all_names[i % len(all_names)]
        code = card.encode_card(name, lit, "20261224")
        back = card.decode_card(code)
        assert back["lit"] == lit and back["name"] == name and back["date"] == "20261224"
    assert i > 3000


def test_every_single_changed_dropped_or_swapped_character_is_refused():
    code = card.encode_card([1, 2], {"r01", "r17", "r60"}, "20261224")
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-"
    broken = [code[:i] + c + code[i + 1:] for i in range(len(code)) for c in alphabet if c != code[i]]
    broken += [code[:i] + code[i + 1:] for i in range(len(code))]
    broken += [code[:i] + code[i + 1] + code[i] + code[i + 2:] for i in range(len(code) - 1) if code[i] != code[i + 1]]
    for bad in broken:
        with pytest.raises(card.CardError):
            card.decode_card(bad)


def test_names_outside_the_word_lists_tampered_and_long_codes_are_refused():
    body = "KSTN-RUDE.WORD-000000000000-20261224"
    with pytest.raises(card.CardError):
        card.decode_card(body + "-" + card.check(body))
    body = "KSTN-AMBER.HERON-000000000000-20261399"
    with pytest.raises(card.CardError):
        card.decode_card(body + "-" + card.check(body))
    for bad in ("", "x" * 500, None, 5, "KSTN-", "KSTN-AMBER.HERON-U00000000000-20261224-000"):
        with pytest.raises(card.CardError):
            card.decode_card(bad)
    with pytest.raises(card.CardError):
        card.encode_card([99, 0], set(), "20261224")
    with pytest.raises(card.CardError):
        card.encode_card([0, 0], set(), "20260230")


def test_waves_round_trip_and_typos_are_refused():
    for name in names():
        for wave in range(1, card.WAVE_COUNT + 1):
            assert card.decode_wave(card.encode_wave(name, wave)) == {"name": name, "wave": wave}
    code = card.encode_wave([0, 0], 7)
    for i in range(len(code)):
        for c in "0123456789ABCZ":
            if c != code[i]:
                with pytest.raises(card.CardError):
                    card.decode_wave(code[:i] + c + code[i + 1:])
    assert re.fullmatch(r"KSWV-AMBER\.HERON-07-[0-9A-Z]{3}", code)
    for bad in (0, 13):
        with pytest.raises(card.CardError):
            card.encode_wave([0, 0], bad)
