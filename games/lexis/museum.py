"""Lexis -- Glyph Museum: a collector's wall showing all signs and filling in meanings as they are confirmed."""

from pulse import PULSE
from compound import COMPONENTS
from bridge import MARKERS
from answers import PLACE_KEYS, is_right, tally_truth, turning_truth
from tally_scenes import DIGIT_ORDER


def get_museum_data(state):
    """Return a list of museum entries for the given game state."""
    items = []

    # Planet 1: Pulse words
    for word in PULSE.words:
        guess = state.notebook.entries.get(word.form) or ""
        confirmed = guess == word.meaning
        items.append({
            "planet": "pulse",
            "form": word.form,
            "meaning": word.meaning,
            "confirmed": confirmed,
        })

    # Planet 2: Compound components
    for letter, (meaning, slot) in COMPONENTS.items():
        guess = state.compound_notebook.entries.get(letter) or ""
        confirmed = guess == meaning
        items.append({
            "planet": "compound",
            "form": letter,
            "meaning": meaning,
            "confirmed": confirmed,
        })

    # Planet 3: Bridge markers
    for letter, meaning in MARKERS.items():
        guess = state.bridge_notebook.entries.get(letter) or ""
        confirmed = guess == meaning
        items.append({
            "planet": "bridge",
            "form": letter,
            "meaning": meaning,
            "confirmed": confirmed,
        })

    # Planets 4 and 5 hang their cases only once they are in range, named by position, never by code letter.
    if state.contact.get("bridge"):
        for number, letter in enumerate(DIGIT_ORDER, start=1):
            meaning = tally_truth(letter)
            items.append({"planet": "tally", "form": f"sign {number}", "meaning": meaning,
                          "confirmed": is_right(state.tally_notebook.entries.get(letter), meaning)})
    if state.contact.get("tally"):
        for key in PLACE_KEYS:
            meaning = turning_truth(key)
            place = "in front" if key[1] == "1" else "behind"
            items.append({"planet": "turning", "form": f"shape {'rsv'.index(key[0]) + 1} {place}", "meaning": meaning,
                          "confirmed": is_right(state.turning_notebook.entries.get(key), meaning)})

    return items
