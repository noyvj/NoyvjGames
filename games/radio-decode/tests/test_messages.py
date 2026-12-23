"""Every message is proved: it round-trips with its stored settings, a shift or rail signal has exactly one readable setting, the key graph has no loops and
the dial positions are far enough apart to tell stations apart."""

import re

import ciphers
import dial
import messages
import pytest

import brute

WORDS = brute.load_words()


@pytest.mark.parametrize("msg", messages.ALL, ids=lambda m: m["id"])
def test_the_stored_settings_decode_the_stored_signal_back_to_the_plaintext(msg):
    kind, raw = messages.encode(msg)
    steps = messages.solution_steps(msg)
    if kind == "letters":
        text = raw
        assert not steps or steps[0][0] in ciphers.CIPHERS
    else:
        assert steps[0][0] == kind, "the reading decoder comes first"
        text = ciphers.decode_symbols(kind, raw)
        assert text == messages.reading_text(msg)
        steps = steps[1:]
    for name, setting in steps:
        assert name in ciphers.CIPHERS
        text = ciphers.decode_cipher(name, setting, text)
    assert text == messages.plain_upper(msg)
    assert len(messages.solution_steps(msg)) <= 2


@pytest.mark.parametrize("msg", messages.ALL, ids=lambda m: m["id"])
def test_the_signal_is_not_already_readable_and_the_text_is_a_short_note(msg):
    kind, raw = messages.encode(msg)
    if kind == "letters":
        assert ciphers.letters_only(raw) != ciphers.letters_only(msg["plain"])
    assert 20 <= len(msg["plain"]) <= 140, msg["id"]
    assert re.fullmatch(r"[A-Za-z ,.'?-]+", msg["plain"]), "letters and simple punctuation only, so every code can carry it"
    assert msg["plain"] == msg["plain"].strip() and "  " not in msg["plain"]


@pytest.mark.parametrize("msg", messages.ALL, ids=lambda m: m["id"])
def test_shift_and_rail_have_exactly_one_readable_setting(msg):
    for name, hits in brute.check(msg, WORDS):
        assert len(hits) == 1, (msg["id"], name, hits)
        expected = dict(messages.solution_steps(msg))[name]
        assert hits[0] == (expected.get("shift") if name == "shift" else 2)


def test_every_word_of_every_message_is_in_the_bundled_list():
    missing = sorted({w for m in messages.ALL for w in brute.words_of(m["plain"]) if w not in WORDS})
    assert not missing, "run python3 tools/make_words.py: %s" % missing


def test_ids_titles_and_positions_are_sound():
    assert len(messages.BY_ID) == messages.TOTAL
    for band in messages.BANDS:
        assert len(band["messages"]) == 10 and len(band["positions"]) == 10
        spots = list(band["positions"])
        assert spots == sorted(spots) and spots[0] >= 0 and spots[-1] <= dial.POS_MAX
        assert min(b - a for a, b in zip(spots, spots[1:])) > dial.FADE
        titles = [m["title"] for m in band["messages"]]
        assert len(set(titles)) == len(titles) and band["name"] and band["blurb"]
    assert len({m["plain"] for m in messages.ALL}) == messages.TOTAL


def test_keys_are_found_in_messages_that_can_be_reached_first():
    """A keyword message names the message that holds its key; that message is in an earlier band or the same one, the word really is in it and the key
    graph has no loops."""
    for msg in messages.ALL:
        keys = [setting["key"] for name, setting in msg["layers"] if name == "keyword"]
        if not keys:
            assert msg["key_from"] == "", msg["id"]
            continue
        source = messages.BY_ID[msg["key_from"]]
        assert source["band"] <= msg["band"]
        assert keys[0] in brute.words_of(source["plain"]), (msg["id"], keys[0])
        assert msg["clue"], msg["id"]
        seen, step = {msg["id"]}, source
        while step["key_from"]:
            assert step["id"] not in seen, "the key graph loops at " + step["id"]
            seen.add(step["id"])
            step = messages.BY_ID[step["key_from"]]


def test_a_band_opens_at_six_of_the_band_before_it():
    assert messages.OPEN_AT == 6 and messages.band_open([], 0) and not messages.band_open([], 1)
    ids = [m["id"] for m in messages.in_band(0)]
    if len(messages.BANDS) > 1:
        assert not messages.band_open(ids[:5], 1) and messages.band_open(ids[:6], 1)
    assert not messages.band_open(ids, len(messages.BANDS))
