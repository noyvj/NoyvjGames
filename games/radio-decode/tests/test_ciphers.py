"""The encoders and decoders are pure and undo each other exactly."""

import ciphers
import pytest

TEXT = "THE MAST IS HUMMING, ISN'T IT? YES - QUIETLY."


@pytest.mark.parametrize("kind", ciphers.READING)
def test_every_symbol_code_round_trips_one_token_per_character(kind):
    tokens = ciphers.encode_symbols(kind, TEXT)
    assert len(tokens) == len(TEXT)
    assert ciphers.decode_symbols(kind, tokens) == TEXT


def test_the_codes_are_the_standard_ones():
    assert ciphers.encode_symbols("bits", "A Z") == ["01000001", "00100000", "01011010"]
    assert ciphers.encode_symbols("hex", "A Z") == ["41", "20", "5A"]
    assert ciphers.encode_symbols("morse", "SOS E") == ["...", "---", "...", "/", "."]
    assert len(set(ciphers.MORSE.values())) == len(ciphers.MORSE) and set(ciphers.ALPHABET) <= set(ciphers.MORSE)


@pytest.mark.parametrize("name,setting", [("shift", {"shift": 7}), ("shift", {"shift": 25}), ("mirror", {}), ("reverse", {}), ("rail", {}),
                                          ("keyword", {"key": "LANTERN"})])
def test_every_cipher_decoder_undoes_its_encoder(name, setting):
    coded = ciphers.encode_cipher(name, setting, TEXT)
    assert coded != TEXT
    assert ciphers.decode_cipher(name, setting, coded) == TEXT


def test_known_values():
    assert ciphers.shift("ABC XYZ!", 3) == "DEF ABC!"
    assert ciphers.mirror("ABC XYZ") == "ZYX CBA"
    assert ciphers.reverse_words("WRITE IT DOWN.") == "ETIRW TI .NWOD"
    assert ciphers.rail_encode("WEAREDISCOVERED") == "WAEICVRDERDSOEE"
    assert ciphers.keyword("ATTACK AT DAWN", "LEMON") == "LXFOPV EF RNHR"
    assert ciphers.keyword("LXFOPV EF RNHR", "lemon", undo=True) == "ATTACK AT DAWN"


def test_a_blank_setting_changes_nothing():
    assert ciphers.decode_cipher("shift", {}, TEXT) == TEXT
    assert ciphers.decode_cipher("keyword", {"key": ""}, TEXT) == TEXT
    assert ciphers.decode_cipher("keyword", {"key": "12"}, TEXT) == TEXT


def test_letters_only_forgives_case_spacing_and_punctuation():
    assert ciphers.letters_only("Is anyone, there?") == ciphers.letters_only("ISANYONETHERE")
