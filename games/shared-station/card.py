"""Shared Station -- the Station Card and the wave, two short codes carried inside a link. No server, no account.

    KSTN-QUIET.HERON-0123456789AB-20261224-XYZ     lit rooms as 60 bits, a date and a check
    KSWV-QUIET.HERON-07-XYZ                        wave number 7 from Quiet Heron

The name is two words from closed lists, so a code can never carry free text. Decoding only reads; a decoded card is
unverified (anyone can make any pattern of lights) and the page says so. The check is a weighted sum modulo a prime, so
every single changed character is caught."""

import datetime
import re

import deeds

B32 = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"      # Crockford base 32
ADJECTIVES = ("Amber", "Quiet", "Copper", "Silver", "Gentle", "Tidal", "Northern", "Mossy", "Lantern", "Drifting", "Patient", "Bright")
NOUNS = ("Heron", "Kettle", "Otter", "Finch", "Comet", "Willow", "Anchor", "Moth", "Pebble", "Sparrow", "Harbour", "Fern")
MASK_CHARS = 12           # 12 * 5 bits = the 60 rooms
MAX_LENGTH = 300          # a whole link may be pasted
WAVE_COUNT = 12
PRIME = 32749

CARD_RE = re.compile(r"^KSTN-([A-Z]+)\.([A-Z]+)-([0-9A-Z]{12})-([0-9]{8})-([0-9A-Z]{3})$")
WAVE_RE = re.compile(r"^KSWV-([A-Z]+)\.([A-Z]+)-([0-9]{2})-([0-9A-Z]{3})$")


class CardError(ValueError):
    pass


def check(text):
    value = sum((i + 1) * ord(c) for i, c in enumerate(text)) % PRIME
    return B32[value >> 10] + B32[(value >> 5) & 31] + B32[value & 31]


def valid_name(name):
    return (isinstance(name, (list, tuple)) and len(name) == 2
            and all(isinstance(i, int) and not isinstance(i, bool) for i in name)
            and 0 <= name[0] < len(ADJECTIVES) and 0 <= name[1] < len(NOUNS))


def name_text(name):
    return "%s %s" % (ADJECTIVES[name[0]], NOUNS[name[1]])


def _name_code(name):
    return "%s.%s" % (ADJECTIVES[name[0]].upper(), NOUNS[name[1]].upper())


def _name_from(adjective, noun):
    upper_a = [w.upper() for w in ADJECTIVES]
    upper_n = [w.upper() for w in NOUNS]
    if adjective not in upper_a or noun not in upper_n:
        raise CardError("That code has a name this station does not use.")
    return [upper_a.index(adjective), upper_n.index(noun)]


def mask_of(lit):
    return sum(1 << i for i, room in enumerate(deeds.ORDER) if room in lit)


def rooms_of(mask):
    return {room for i, room in enumerate(deeds.ORDER) if mask >> i & 1}


def encode_card(name, lit, date):
    if not valid_name(name):
        raise CardError("Choose a name for the card first.")
    if not _valid_date(date):
        raise CardError("That date is not a real day.")
    mask = mask_of(lit)
    packed = "".join(B32[(mask >> (5 * k)) & 31] for k in reversed(range(MASK_CHARS)))
    body = "KSTN-%s-%s-%s" % (_name_code(name), packed, date)
    return body + "-" + check(body)


def encode_wave(name, wave):
    if not valid_name(name) or not (isinstance(wave, int) and 1 <= wave <= WAVE_COUNT):
        raise CardError("That wave cannot be sent.")
    body = "KSWV-%s-%02d" % (_name_code(name), wave)
    return body + "-" + check(body)


def _valid_date(date):
    if not (isinstance(date, str) and len(date) == 8 and date.isdigit()):
        return False
    try:
        datetime.date(int(date[:4]), int(date[4:6]), int(date[6:]))
    except ValueError:
        return False
    return True


def clean(text, marker):
    """The code inside whatever was pasted: a bare code, or a link carrying it after `#card=` or `#wave=`."""
    if not isinstance(text, str) or len(text) > MAX_LENGTH:
        raise CardError("That is too long to be a station code.")
    text = text.strip()
    if marker in text:
        text = text.split(marker, 1)[1]
    return text.strip().upper()


def decode_card(text):
    code = clean(text, "#card=")
    match = CARD_RE.match(code)
    if not match:
        raise CardError("That is not a Station Card. A card starts with KSTN- and has no gaps.")
    adjective, noun, packed, date, got = match.groups()
    if got != check(code[:-4]):
        raise CardError("That card does not add up: a character may be missing or mistyped.")
    if any(c not in B32 for c in packed) or not _valid_date(date):
        raise CardError("That card does not hold a station.")
    mask = 0
    for c in packed:
        mask = mask * 32 + B32.index(c)
    return {"code": code, "name": _name_from(adjective, noun), "lit": rooms_of(mask), "date": date}


def decode_wave(text):
    code = clean(text, "#wave=")
    match = WAVE_RE.match(code)
    if not match:
        raise CardError("That is not a wave. A wave starts with KSWV- and has no gaps.")
    adjective, noun, wave, got = match.groups()
    if got != check(code[:-4]):
        raise CardError("That wave does not add up: a character may be missing or mistyped.")
    if not 1 <= int(wave) <= WAVE_COUNT:
        raise CardError("There is no wave with that number.")
    return {"name": _name_from(adjective, noun), "wave": int(wave)}
