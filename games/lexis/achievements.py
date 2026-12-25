"""Lexis -- achievements (the hub-wide framework: a static manifest `achievements.json` plus
`achievements_earned` in the save). Everything is computed from the state, never stored separately, so a
loaded save and a played one can never disagree. All are reachable without luck and none is hidden
(easy to 100%)."""

import levels
from answers import PLACE_KEYS, is_right, tally_truth, turning_truth
from bridge import MARKERS
from compound import COMPONENTS
from senders import CASES, flag
from tally import DIGITS

ACHIEVEMENTS = (
    ("first_signal", "First Signal", "Send a signal the station understands.", "A spark in the dark, the first hello."),
    ("lamp_keeper", "Lamp Keeper", "Light all seven lamps on planet 1.", "Seven eyes open, the station wakes."),
    ("first_words", "First Words", "Write your first notebook entry.", "The first guess takes root in silent soil."),
    ("learning_from_static", "Learning From Static", "Send a signal the station cannot understand, and keep going.", "When words turn to noise, patience speaks louder."),
    ("sharp_ear", "Sharp Ear", "Check three or more notebook entries and have every one right.", "Three guesses, one truth, and a quiet mind."),
    ("first_contact", "First Contact", "Make contact with planet 1.", "The bridge is built, the voice is heard."),
    ("unseen_sign", "Never Shown", "Send a sign on planet 2 that no transmission ever showed you.", "A shape never shown, yet understood."),
    ("second_contact", "Second Contact", "Make contact with planet 2.", "Two worlds speak, the ship listens."),
    ("full_glossary", "Full Glossary", "Have every part of planet 2's signs written down correctly.", "Every part named, the puzzle completes."),
    ("patient_listener", "Patient Listener", "Receive every transmission on both planets.", "Six scenes and four more, all received."),
    ("third_contact", "Third Contact", "Make contact with planet 3.", "Three planets answered, the journey deepens."),
    ("markers_known", "Small Signs", "Have all three of planet 3's small signs written down correctly.", "Three small signs, three big changes."),
    ("fourth_contact", "Fourth Contact", "Make contact with planet 4.", "A wall of light says you were heard."),
    ("five_signs", "Five Signs", "Have all five of planet 4's number signs written down correctly.", "Five marks, and every amount between."),
    ("fifth_contact", "Fifth Contact", "Make contact with planet 5.", "The farthest voice answers last."),
    ("both_places", "Both Places", "Have all six of planet 5's shape meanings written down correctly.", "Stand in front, stand behind, be twice yourself."),
    ("who_is_calling", "Who Is Calling", "Name both senders on the Evidence board.", "Two callers with no mouths, and you know them both."),
)

SCENES_PULSE = 6            # the standard curriculum; levels.py has the other contact settings
SCENES_COMPOUND = 4
SHOWN_GLYPHS = {"ko", "mo", "mu", "to"}


def earned(state, station, tray):
    """The ids earned right now, in manifest order."""
    got = set()
    if state.spoken or state.compound_spoken or state.bridge_spoken:
        if state.flags.get("understood"):
            got.add("first_signal")
    if station.lamps == 7 or state.flags.get("all_lamps"):
        got.add("lamp_keeper")
    if state.notebook.entries or state.compound_notebook.entries:
        got.add("first_words")
    if state.flags.get("misunderstood"):
        got.add("learning_from_static")
    if state.flags.get("perfect_check"):
        got.add("sharp_ear")
    if state.contact.get("pulse"):
        got.add("first_contact")
    if state.flags.get("understood_unseen"):        # a one-way flag: the spoken list is a rolling window
        got.add("unseen_sign")
    if state.contact.get("compound"):
        got.add("second_contact")
    if all(state.compound_notebook.entries.get(code) == meaning for code, (meaning, _s) in COMPONENTS.items()):
        got.add("full_glossary")
    if state.contact.get("bridge"):
        got.add("third_contact")
    if all(state.bridge_notebook.entries.get(letter) == role for letter, role in MARKERS.items()):
        got.add("markers_known")
    if state.flags.get("heard_all") or levels.heard_all(state):
        got.add("patient_listener")
    if state.contact.get("tally"):
        got.add("fourth_contact")
    if state.contact.get("turning"):
        got.add("fifth_contact")
    if _all_right(getattr(state, "tally_notebook", None), DIGITS, tally_truth):
        got.add("five_signs")
    if _all_right(getattr(state, "turning_notebook", None), PLACE_KEYS, turning_truth):
        got.add("both_places")
    if all(state.flags.get(flag(case)) for case in CASES):
        got.add("who_is_calling")
    return [a[0] for a in ACHIEVEMENTS if a[0] in got]


def _all_right(notebook, forms, truth):
    return notebook is not None and all(is_right(notebook.entries.get(f), truth(f)) for f in forms)


def view(state, station, tray):
    have = set(earned(state, station, tray))
    return [{"id": i, "label": label, "description": desc, "riddle": riddle, "earned": i in have} for i, label, desc, riddle in ACHIEVEMENTS]
