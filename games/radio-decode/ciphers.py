"""Radio Decode -- the encoders and decoders, all pure functions of their input.

Two kinds of decoder. A READING decoder (bits, hex, morse) turns each symbol into one character: the player reads the symbols with the letter table, so the
engine only needs the encoder and the table. A CIPHER decoder (shift, mirror, reverse, rail, keyword) takes letters and gives letters: the player picks it and
sets it, and the machine applies it. Names are the ids used in the message data, the bench and the save."""

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

MORSE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.", "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..",
    "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.", "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..", ".": ".-.-.-", ",": "--..--", "?": "..--..", "'": ".----.", "-": "-....-",
}
WORD_GAP = "/"

READING = ("bits", "hex", "morse")
CIPHERS = ("shift", "mirror", "reverse", "rail", "keyword")
DECODERS = READING + CIPHERS
MAX_KEY = 12


def encode_symbols(kind, text):
    """One token per character of `text` (which must be upper case): 8 bits, 2 hex digits, or a Morse sequence ("/" for a space)."""
    if kind == "bits":
        return [format(ord(c), "08b") for c in text]
    if kind == "hex":
        return [format(ord(c), "02X") for c in text]
    if kind == "morse":
        return [WORD_GAP if c == " " else MORSE[c] for c in text]
    raise ValueError("not a reading decoder: %r" % kind)


def decode_symbols(kind, tokens):
    """The text the tokens say: the inverse of encode_symbols (used by the proofs; in play the player does the reading)."""
    if kind == "bits":
        return "".join(chr(int(t, 2)) for t in tokens)
    if kind == "hex":
        return "".join(chr(int(t, 16)) for t in tokens)
    if kind == "morse":
        back = {code: c for c, code in MORSE.items()}
        return "".join(" " if t == WORD_GAP else back[t] for t in tokens)
    raise ValueError("not a reading decoder: %r" % kind)


def shift(text, n):
    """Move every letter n places along the alphabet, wrapping round; anything else stays."""
    return "".join(ALPHABET[(ALPHABET.index(c) + n) % 26] if c in ALPHABET else c for c in text)


def mirror(text):
    """Atbash: A and Z swap, B and Y swap, and so on. It is its own inverse."""
    return "".join(ALPHABET[25 - ALPHABET.index(c)] if c in ALPHABET else c for c in text)


def reverse_words(text):
    """Every word written backwards, the words kept in order. It is its own inverse."""
    return " ".join(word[::-1] for word in text.split(" "))


def _rail_order(length, rails):
    """The order the positions of a text are read in: rail by rail along the zigzag."""
    pattern = []
    cycle = 2 * (rails - 1)
    for i in range(length):
        step = i % cycle
        pattern.append(step if step < rails else cycle - step)
    return sorted(range(length), key=lambda i: (pattern[i], i))


def rail_encode(text, rails=2):
    return "".join(text[i] for i in _rail_order(len(text), rails))


def rail_decode(text, rails=2):
    out = [""] * len(text)
    for c, i in zip(text, _rail_order(len(text), rails)):
        out[i] = c
    return "".join(out)


def key_shifts(key):
    return [ALPHABET.index(c) for c in key.upper() if c in ALPHABET]


def keyword(text, key, undo=False):
    """Vigenere: each letter is shifted by the next letter of the key; spaces and punctuation do not use up a key letter. No key: nothing changes."""
    shifts = key_shifts(key)
    if not shifts:
        return text
    out, k = [], 0
    for c in text:
        if c in ALPHABET:
            n = shifts[k % len(shifts)]
            out.append(ALPHABET[(ALPHABET.index(c) + (-n if undo else n)) % 26])
            k += 1
        else:
            out.append(c)
    return "".join(out)


def encode_cipher(name, setting, text):
    if name == "shift":
        return shift(text, setting.get("shift", 0))
    if name == "mirror":
        return mirror(text)
    if name == "reverse":
        return reverse_words(text)
    if name == "rail":
        return rail_encode(text)
    if name == "keyword":
        return keyword(text, setting.get("key", ""))
    raise ValueError("not a cipher: %r" % name)


def decode_cipher(name, setting, text):
    """Apply a cipher decoder with the player's setting. A wrong or blank setting simply gives whatever it gives."""
    if name == "shift":
        return shift(text, -setting.get("shift", 0))
    if name == "mirror":
        return mirror(text)
    if name == "reverse":
        return reverse_words(text)
    if name == "rail":
        return rail_decode(text)
    if name == "keyword":
        return keyword(text, setting.get("key", ""), undo=True)
    raise ValueError("not a cipher: %r" % name)


def letters_only(text):
    """What a correct decode is compared on: case, spacing and punctuation are forgiven."""
    return "".join(c for c in text.upper() if c in ALPHABET)
