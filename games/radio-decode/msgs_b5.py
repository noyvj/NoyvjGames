"""Radio Decode, band 5: The Long Call (the keyword shift). The relief boat is coming, and Wren keys every message with a word from an earlier night.
Original fiction written for this game. "key_from" names the message that holds the key word."""


def _key(word, symbols=None):
    steps = (("keyword", {"key": word}),)
    return steps + (((symbols, {}),) if symbols else ())


BAND = {
    "name": "The Long Call",
    "blurb": "Every call is locked with a word you have already heard. The Logbook remembers, if you do not.",
    "positions": (20, 36, 53, 72, 90, 108, 127, 147, 169, 190),
    "messages": (
        {"id": "l01", "title": "Early boat", "layers": _key("LANTERN"), "key_from": "n04",
         "clue": "Wren: keyed. The word is what I keep by the door.",
         "plain": "The boat is early. It comes for me in nine days.",
         "after": "Not spring after all. Soon."},
        {"id": "l02", "title": "Glad, and not", "layers": _key("KETTLE"), "key_from": "d07",
         "clue": "Wren: keyed. The word is the thing that works again.",
         "plain": "I thought I would be glad. I am glad, and also I am not.",
         "after": "Both can be true. You leave them both in the Logbook."},
        {"id": "l03", "title": "Who keeps it", "layers": _key("HARBOUR"), "key_from": "s03",
         "clue": "Wren: keyed. The word is where the lights I miss are.",
         "plain": "Someone must keep the band. The mast will not mind who.",
         "after": "You look at your own radio for a while."},
        {"id": "l04", "title": "Packing", "layers": _key("PUFFIN"), "key_from": "c04",
         "clue": "Wren: keyed. The word is the bird that came first in Marta's log.",
         "plain": "I have packed the mug, the log and one candle stub.",
         "after": "Three things. It is not much to take from a whole winter."},
        {"id": "l05", "title": "The tapes", "layers": _key("CANDLE", "hex"), "key_from": "l04",
         "clue": "Wren: hex first, then keyed. The word is the little light I packed.",
         "plain": "I am leaving the tapes. Please listen to them kindly.",
         "after": "Marta's voice stays on the ridge, and now Wren's does too."},
        {"id": "l06", "title": "The pier", "layers": _key("MUG"), "key_from": "n08",
         "clue": "Wren: keyed. The word is the blue thing somebody left.",
         "plain": "I told my sister the truth. She will meet me at the pier.",
         "after": "Someone will be standing there when the boat comes in."},
        {"id": "l07", "title": "Noticed", "layers": _key("STAIRS"), "key_from": "c02",
         "clue": "Wren: keyed. The word is what the tapes were under.",
         "plain": "Nobody reads every message. You did. I noticed.",
         "after": "You never said a word, and you were heard."},
        {"id": "l08", "title": "Engine", "layers": _key("SPRING", "morse"), "key_from": "s09",
         "clue": "Wren: dots first, then keyed. The word is the season the boat was first due.",
         "plain": "The sea is flat tonight. I can hear the boat engine.",
         "after": "Faint, under the static, something is chugging."},
        {"id": "l09", "title": "Left lit", "layers": _key("LANTERN"), "key_from": "n04",
         "clue": "Wren: keyed. The first word I ever asked you to remember.",
         "plain": "I am leaving the lantern lit. It is yours if you want it.",
         "after": "You want it."},
        {"id": "l10", "title": "Signing off", "layers": _key("WREN"), "key_from": "n02",
         "clue": "Wren: keyed. The word is my own name.",
         "plain": "This is Wren, leaving the post, not the band. I will listen.",
         "after": "The band is yours now. You turn the knob a little, and wait, in case."},
    ),
}
