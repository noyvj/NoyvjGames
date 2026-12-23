"""Radio Decode -- the toolkit: every decoder's name, its one-line help and the card the Toolkit shelf fills in once a message has been filed with it.
Decoders are handed over, never discovered. The worked example on each card is computed with the real ciphers, so it cannot be wrong."""

import ciphers

# id, name, one line for the bench, the longer "how it works" for the card, the setting used in the worked example
CARDS = (
    ("bits", "Bits to letters", "Each group of eight ones and zeros is one letter. Read each group with the letter table.",
     "Each of the eight places is worth a number: 128, 64, 32, 16, 8, 4, 2, 1. Add up the places that hold a 1. A is 65, B is 66, and so on up to Z at 90.", {}),
    ("hex", "Hex to letters", "Each pair of characters is one letter, written in sixteens. Read each pair with the letter table.",
     "Hex counts in sixteens: the digits run 0 to 9 and then A to F. The first digit counts sixteens and the second counts ones, so 41 is 65, which is the letter A.", {}),
    ("morse", "Morse", "Short and long marks, one group for each letter, with / between words.",
     "Each letter is its own run of dots and dashes. The most common letters are the shortest: E is one dot and T is one dash.", {}),
    ("shift", "Shift wheel", "Every letter moved the same number of places. Turn the wheel until words appear.",
     "Also called a Caesar cipher. The sender moved each letter forward by the same number; the wheel moves each one back. Past Z it starts again at A.", {"shift": 3}),
    ("mirror", "Mirror alphabet", "The alphabet read backwards: A and Z swap, B and Y swap.",
     "Also called Atbash. There is nothing to set, and doing it twice gives back what you started with.", {}),
    ("reverse", "Word reverse", "Each word is written backwards. The words stay in order.",
     "Read every word from its last letter to its first. There is nothing to set.", {}),
    ("rail", "Rail fence (2 rails)", "The letters were written zigzag on two rails, then read rail by rail.",
     "The top rail holds the 1st, 3rd, 5th letter and so on; the bottom rail holds the rest. The signal sends the top rail first. Nothing to set.", {}),
    ("keyword", "Keyword shift", "Each letter is moved by the next letter of a key word. The key was said in an earlier message.",
     "Also called a Vigenere cipher. The key repeats over the letters: A moves nothing, B one place, C two places, and so on. Spaces do not use up a key letter.",
     {"key": "TEA"}),
    ("twostep", "Two-step", "Two decoders in a row: the second works on what the first gives.",
     "Some calls were coded twice. Choose a first step, then a second step. If the signal is in symbols, the first step is the one that reads them.", {}),
)
IDS = tuple(c[0] for c in CARDS)
BY_ID = {c[0]: c for c in CARDS}
EXAMPLE_WORD = "STAY ON"


def name_of(decoder_id):
    return BY_ID[decoder_id][1] if decoder_id in BY_ID else ""


def line_of(decoder_id):
    return BY_ID[decoder_id][2] if decoder_id in BY_ID else ""


def example(decoder_id):
    """-> "signal  reads as  plaintext" for the card."""
    setting = BY_ID[decoder_id][4]
    if decoder_id in ciphers.READING:
        word = "HI"
        return "%s reads as %s" % (" ".join(ciphers.encode_symbols(decoder_id, word)), word)
    if decoder_id == "twostep":
        coded = ciphers.encode_symbols("hex", ciphers.mirror("HI"))
        return "%s reads as %s with Hex, then %s with the mirror" % (" ".join(coded), ciphers.mirror("HI"), "HI")
    coded = ciphers.encode_cipher(decoder_id, setting, EXAMPLE_WORD)
    note = " (shift 3)" if decoder_id == "shift" else (" (key TEA)" if decoder_id == "keyword" else "")
    return "%s reads as %s%s" % (coded, EXAMPLE_WORD, note)


def decoders_used(filed_steps):
    """The card ids used by filed messages. `filed_steps` is one list of decoder names per filed message; a list of two is also a Two-step."""
    used = set()
    for names in filed_steps:
        used |= set(names)
        if len(names) > 1:
            used.add("twostep")
    return [i for i in IDS if i in used]


def shelf(used):
    out = []
    for decoder_id, name, line, how, _setting in CARDS:
        filled = decoder_id in used
        out.append({"id": decoder_id, "name": name, "line": line, "filled": filled, "how": how if filled else "",
                    "example": example(decoder_id) if filled else ""})
    return out
