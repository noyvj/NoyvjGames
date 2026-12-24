"""Circuit Playground -- the "About" page: what the game is, how it works, the real facts behind the parts (each source named on screen
with the date it was read) and what the game will never do.

Lowfield Station is invented and the parts are simplified. Every fact below was read live from the named page on the date given and is
reworded here, never copied. A fact with no source would be left out."""

DATE_READ = "2026-12-24"

FRAMING = ("Circuit Playground is a game, not an electronics course. Lowfield Station is invented, and the parts are simplified: wires are "
           "perfect, a lamp is a fixed resistance, an LED drops a fixed voltage and nothing ever really burns. The numbers on the bench are "
           "worked out by the game from those rules. These are some real things behind the parts.")

FACTS = (
    {
        "id": "e12", "heading": "Why those resistor values",
        "fact": "Resistors are made in series of preferred values, set out in the standard IEC 60063. The E12 series has twelve values in every "
                "factor of ten: 1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8 and 8.2.",
        "tie_in": "The resistor list on the bench is the E12 series from 10 \u03a9 to 82 k\u03a9, with 100 k\u03a9 added at the top.",
        "source": {"title": "E series of preferred numbers", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/E_series_of_preferred_numbers"},
    },
    {
        "id": "colours", "heading": "Colour bands",
        "fact": "Many resistors wear their value as coloured bands: black 0, brown 1, red 2, orange 3, yellow 4, green 5, blue 6, violet 7, "
                "grey 8, white 9. On a four-band part the first two bands are digits, the third says how many zeros, and a fourth gives the tolerance.",
        "tie_in": "Pick a resistor on the board and its card names the first three bands.",
        "source": {"title": "Electronic color code", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Electronic_color_code"},
    },
    {
        "id": "led", "heading": "LEDs and resistors",
        "fact": "A lit red LED drops roughly 1.7 to 2.0 volts, violet ones about 2.8 to 4.0 volts. That drop barely changes with current, so a "
                "small rise in supply voltage raises the current a lot, and a series resistor is used to hold it down.",
        "tie_in": "The bench uses one fixed drop for each colour (1.8, 2.0, 2.1 and 3.0 V) and warns above 25 mA.",
        "source": {"title": "LED circuit", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/LED_circuit"},
    },
    {
        "id": "cells", "heading": "Battery voltages",
        "fact": "An alkaline AA cell is nominally 1.5 volts. The small rectangular 9-volt battery, in its alkaline form, is six cells together.",
        "tie_in": "Two 1.5 V batteries in a row make 3 V, as the Stack the cells job shows.",
        "source": {"title": "List of battery sizes", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/List_of_battery_sizes"},
    },
)

PLEDGE = (
    "No timer, no energy, no waiting and no clock: a capacitor only moves when you press Step.",
    "Nothing breaks and nothing is lost. A short or an overload is shown in words; Undo and Clear are free.",
    "No randomness: the same board always reads the same, and every job has a stored board that is checked to pass.",
    "Hints are free and only come when you ask, and a job finished with a hint still counts.",
    "No ads inside the game, no purchases and no leaderboards. Sound is off unless you turn it on, and nothing is told by sound or colour alone.",
)

HOW = (
    "Press a part in the drawer to put it on the board, then click one end and another to wire them, or drag from end to end.",
    "The circuit is worked out at once. Every end shows its voltage and every part its current; click a part for the rest.",
    "Capacitors charge and empty a Step at a time. One Step is half a second of circuit time.",
    "Workbench jobs are optional. Each finishes by itself when every line of its list is ticked.",
    "Discoveries are named circuits the bench recognises whenever you build one, job or not.",
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "facts": [dict(f) for f in FACTS], "inspiration": [],
            "pledge_heading": "What this game will never do", "pledge": list(PLEDGE), "how_heading": "How it works", "how": list(HOW)}
