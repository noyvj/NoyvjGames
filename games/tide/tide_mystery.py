"""R4-PI-10: harbour mysteries. Six short cases: read three tide-log entries and name the cause. Every right cause is a
real natural thing with a named source (Wikipedia, read 2026-12-26); a wrong guess only lets you try again. The town,
the people and the log entries are invented."""

from tide_keep import button, has_keep, keep_add, keep_ids, note, section

WIKI = "https://en.wikipedia.org/wiki/"
# id, title, three log entries, (cause id, label, why it does not fit -- "" for the right one) x3, explanation, article
MYSTERY_CASES = (
    ("sparks", "Lights in the wake",
     ("21:40. Black night, no moon. Short blue flashes wherever the oars dip.",
      "21:55. The water is dark until something moves it. A thrown pebble makes a ring of sparks.",
      "22:30. The flashes stop as soon as the boats tie up and the water lies still."),
     (("moon", "Moonlight broken up by the ripples", "The log says there was no moon."),
      ("plankton", "Tiny plankton that flash when the water is disturbed", ""),
      ("milky", "A milky sea of glowing bacteria", "This light only comes when the water is moved, then stops.")),
     "Some dinoflagellates give a brief blue flash when stimulated, usually by mechanical disturbance such as a boat, "
     "swimming or waves.", "Dinoflagellate"),
    ("milk", "The sea that stayed pale",
     ("Night 1. The sea glows pale and even, as far as the watch can see.",
      "Night 2. No flashes. Calm water, and the glow does not care whether it is touched.",
      "Night 6. Still there. The keeper says it looks like snow lit from underneath."),
     (("milky", "A milky sea: glowing bacteria over a huge area", ""),
      ("plankton", "Flashing plankton in the wake of a passing fleet", "Nothing flashed, and no touch was needed."),
      ("lamps", "Lamps from a fishing fleet under the horizon", "The light came from the water itself, across all of it.")),
     "Milky seas are large areas of sea with a steady, even glow that can last for days or weeks. They come from "
     "luminous bacteria rather than the flashing algae.", "Milky_seas_effect"),
    ("held", "The boat that would not move",
     ("After a week of rain the river is running hard into the inlet.",
      "Flat calm. Dov's small boat crawls, though the oars and sail are working.",
      "A bucket from the surface tastes nearly fresh; one lowered deep tastes salt."),
     (("weed", "Weed wrapped round the keel", "Nothing was found on the hull, and the buckets point to the water itself."),
      ("tide", "A strong tide pushing straight against the boat", "The water is flat calm and no current was seen."),
      ("dead", "Dead water: fresh water lying on top of salt water", "")),
     "Dead water happens where a layer of fresh or brackish water rests on denser salt water. The boat's energy goes "
     "into waves at the boundary underneath, and it can slow almost to a standstill.", "Dead_water"),
    ("adrift", "The empty boat",
     ("The moon was full last night.",
      "At dawn the Marigold is out past the wall, empty, her rope still looped and unbroken.",
      "The high-water mark on the steps is higher than at any time this fortnight."),
     (("theft", "Someone borrowed her and swam home", "The rope loop was not untied or cut, and nobody saw a thing."),
      ("spring", "A spring tide lifted the loop over the top of the post", ""),
      ("seal", "A seal pushed her off", "A seal cannot lift a rope loop off a post, and the steps show the water rose.")),
     "Around new and full moon the Sun and Moon pull together and the tidal range is at its largest: spring tides, "
     "with higher high water.", "Tide"),
    ("slosh", "The harbour that breathed",
     ("No swell outside. The wind dropped an hour ago after blowing all day.",
      "Inside the harbour the water rises and falls a hand's width every few minutes, again and again.",
      "A sharp drop in the barometer was noted at noon."),
     (("seiche", "A seiche: the whole basin of water rocking", ""),
      ("wake", "The wake of a passing ship", "A wake passes once. This kept coming back on a steady beat."),
      ("spring", "The spring tide coming in", "A tide takes hours, not minutes.")),
     "A seiche is a standing wave in an enclosed or partly enclosed body of water, often set off by wind and changes "
     "in air pressure. Harbours and bays are prone to small ones.", "Seiche"),
    ("tall", "The ship on the skyline",
     ("A warm, still afternoon over very cold water.",
      "A ship on the horizon grows tall towers, with a second copy of it upside down above.",
      "An hour later the same ship ties up, small and ordinary."),
     (("fog", "Sea fog hiding the hull", "Fog hides things; it does not stack an upside-down copy."),
      ("giant", "A much larger ship passing behind it", "Only one ship was seen, and it was an ordinary size."),
      ("mirage", "A Fata Morgana mirage", "")),
     "A Fata Morgana is a complex mirage low over the horizon. When warmer air rests on colder air, light bends and a "
     "distant boat can show as stretched, stacked and upside-down images.", "Fata_Morgana_(mirage)"),
)
_ui = {"case": 0, "said": ""}


def case_by_id(case_id):
    return next(c for c in MYSTERY_CASES if c[0] == case_id)


def right_cause(case):
    return next(cause for cause, _label, why in case[3] if not why)


def mystery_body(state):
    case_id, title, log, causes, fact, page = MYSTERY_CASES[_ui["case"]]
    solved = has_keep("mysteries", case_id)
    tabs = "".join(button("mystery", "case", ("\u2713 " if has_keep("mysteries", c[0]) else "") + str(i + 1), arg=i,
                          pressed=i == _ui["case"], title=f"Case {i + 1}: {c[1]}") for i, c in enumerate(MYSTERY_CASES))
    entries = "".join(f"<li>{line}</li>" for line in log)
    out = (f'<div class="hb-row" role="group" aria-label="Case">{tabs}</div>'
           f'<p class="comparison-message"><strong>{title}</strong></p><ul class="mystery-log">{entries}</ul>')
    if solved:
        label = next(l for c, l, _w in causes if c == right_cause(MYSTERY_CASES[_ui["case"]]))
        out += note(f"\u2713 Solved: {label}.") + note(fact) + note(
            f'Source: <a href="{WIKI}{page}" target="_blank" rel="noopener">Wikipedia: {page.replace("_", " ")}</a> '
            "(CC BY-SA), read 2026-12-26.")
    else:
        out += '<div class="hb-row" role="group" aria-label="Possible causes">' + "".join(
            button("mystery", "guess", label, arg=cause) for cause, label, _why in causes) + "</div>"
        if _ui["said"]:
            out += note(_ui["said"], "reef-warning")
    return out + note(f"Cases solved: {len(keep_ids('mysteries'))} of {len(MYSTERY_CASES)}.")


def mystery_act(state, name, arg):
    if name == "case":
        if not arg.isdigit() or int(arg) >= len(MYSTERY_CASES):
            return ""
        _ui.update(case=int(arg), said="")
        return f"Case {int(arg) + 1}: {MYSTERY_CASES[int(arg)][1]}."
    case = MYSTERY_CASES[_ui["case"]]
    cause = next((c for c in case[3] if c[0] == arg), None)
    if name != "guess" or cause is None:
        return ""
    if cause[2]:
        _ui["said"] = f"Not that one. {cause[2]} Try again."
        return _ui["said"]
    _ui["said"] = ""
    keep_add("mysteries", case[0])
    return f"Solved. {case[4]}"


section("mystery", "puzzles", "Harbour mysteries", "Lights under water, an empty boat. Read the tide log and name the cause.",
        mystery_body, mystery_act)
