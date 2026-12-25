"""R4-PG-29 the haunted substation: ten odd reports, three instruments and an ordinary cause for every one. Nothing
jumps out, nothing is timed and a wrong guess only sends you back to the readings. All invented."""

from grid_book import book_count, book_get, book_set
from grid_deck import btn, panel, para

INSTRUMENTS = (("heat", "Thermal camera"), ("meter", "Meter logger"), ("sound", "Microphone"))
# (title, report, {instrument: reading}, causes (the first is right), why)
CASES = (
    ("The humming fence", "The night guard says the fence sings.",
     {"heat": "The fence is cold, like the air.", "meter": "Load rose at 9 pm and stayed up.",
      "sound": "A steady 100 hertz hum from the transformer yard, not the fence."},
     ("Transformer hum carried by the fence panels", "Someone humming", "A loose bird box"),
     "A transformer core hums at twice the mains frequency, and thin panels pick it up."),
    ("The warm cabinet", "An empty cabinet is warm to the touch every morning.",
     {"heat": "One bright spot: a small block at the back.", "meter": "A tiny constant draw, day and night.",
      "sound": "Silence."},
     ("A heater that stops damp, still wired in", "Sunlight through the wall", "Something sleeping inside"),
     "Cabinets often carry a little anti-condensation heater."),
    ("The blinking yard light", "The yard light blinks three times, then waits, then three times.",
     {"heat": "The lamp head is very hot.", "meter": "Current drops and returns on a regular beat.",
      "sound": "A soft click before each blink."},
     ("An overheating lamp tripping its own cut-out", "A signal from the hills", "A faulty clock"),
     "The cut-out opens when the lamp is too hot and closes as it cools."),
    ("Footsteps at three", "Slow footsteps on the control room roof at about three.",
     {"heat": "The metal roof is losing heat fast.", "meter": "Nothing changes.",
      "sound": "Ticks and knocks, further apart as the night goes on."},
     ("The roof sheets creaking as they cool", "A cat on patrol", "A person on the roof"),
     "Metal shrinks as it cools and moves in little jerks."),
    ("The meter that runs backwards", "A feeder shows power flowing the wrong way at noon.",
     {"heat": "All joints are normal.", "meter": "Flow turns negative only while the sun is out.",
      "sound": "Nothing unusual."},
     ("Rooftop solar on that street sending power back", "A meter wired backwards all day", "A leak to the ground"),
     "When roofs make more than the street uses, the surplus flows back up the line."),
    ("The smell of spring rain", "A sharp, rainy smell by the old switch on dry days.",
     {"heat": "One terminal is a little warmer than its neighbours.", "meter": "Small spikes of noise.",
      "sound": "A faint crackle."},
     ("A small electrical discharge making ozone", "A spilled bottle of cleaner", "Rain under the floor"),
     "A spark in air makes ozone, which smells sharp and clean. Report it: it needs tightening."),
    ("The singing wire", "The line whistles on some evenings and not others.",
     {"heat": "Nothing to see.", "meter": "No change in load.", "sound": "The pitch rises when the wind gusts."},
     ("Wind setting the wire vibrating", "Voltage rising and falling", "A kettle in the office"),
     "Wind passing a wire sheds eddies that shake it at a pitch set by wind speed."),
    ("The door that opens", "The store room door is found open each Monday.",
     {"heat": "A cold draught at the gap.", "meter": "The ventilation fan starts early on Mondays.",
      "sound": "A whoosh, then a thud."},
     ("The fan's pressure change pushing a weak latch", "A forgetful colleague", "The building settling"),
     "The fan drops the air pressure in the corridor and the tired latch gives way."),
    ("The glow by the pond", "A faint green glow near the drain after dark.",
     {"heat": "The same temperature as the ground.", "meter": "The exit sign circuit is live.",
      "sound": "Frogs."},
     ("The green exit sign reflected in standing water", "Glowing algae", "A buried cable on fire"),
     "Standing water is a mirror, and the sign is the only green thing lit."),
    ("The voice in the radio", "The handheld radio whispers numbers in the middle of the yard.",
     {"heat": "Normal.", "meter": "Normal.", "sound": "A weather station reading out figures, very faintly."},
     ("A distant automatic weather broadcast breaking through", "A recording left playing", "A voice with no source"),
     "Radios can pick up strong or oddly placed broadcasts, and some stations read numbers all night."),
)

_play = {"case": 0, "used": set(), "note": ""}


def shown_causes(index):
    causes = CASES[index][3]
    turn = index % 3
    return [(i, causes[i]) for i in [(turn + k) % len(causes) for k in range(len(causes))]]


def _open(index):
    _play.update(case=index, used=set(), note="")


def haunt_body():
    index = _play["case"]
    title, report, readings, causes, why = CASES[index]
    out = para(f"A quiet old substation with a reputation. Explain each report. Solved {book_count('haunt:')} of "
               f"{len(CASES)}.")
    out += "".join(btn("haunt-open", f"{n + 1}{' ✔' if book_get(f'haunt:{n}') else ''}", n, pressed=n == index)
                   for n in range(len(CASES)))
    out += f"<h4>Case {index + 1}: {title}</h4>" + para(report)
    for key, name in INSTRUMENTS:
        out += btn("haunt-use", name, key, pressed=key in _play["used"]) + " "
    for key, name in INSTRUMENTS:
        if key in _play["used"]:
            out += para(f"{name}: {readings[key]}", "status-line")
    out += "<p>What is it?</p>"
    for number, cause in shown_causes(index):
        out += '<div class="deck-row">' + btn("haunt-answer", cause, number, disabled=not _play["used"]) + "</div>"
    if book_get(f"haunt:{index}"):
        out += para(f"Explained: {causes[0]}. {why}", "callout")
    elif _play["note"]:
        out += para(_play["note"], "callout")
    return out


def _use(arg, value):
    if arg in CASES[_play["case"]][2]:
        _play["used"].add(arg)


def _answer(arg, value):
    if not _play["used"]:
        return False
    if arg == "0":
        book_set(f"haunt:{_play['case']}", 1)
        _play["note"] = ""
    else:
        _play["note"] = "That does not fit every reading. Look again, maybe with another instrument."
    return True


panel("haunt-panel", "deck-play", "The haunted substation", haunt_body,
      actions={"haunt-open": lambda arg, value: _open(int(arg) % len(CASES)), "haunt-use": _use,
               "haunt-answer": _answer})
