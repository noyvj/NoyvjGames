"""R4-PI-25: the boatyard. Six old boats, four parts each, sorted from a shelf by one plain rule. A restored boat joins
the shelf with its last captain's quiet log. Boats, captains and logs are invented; nothing is timed or lost."""

from tide_keep import button, has_keep, keep_add, keep_ids, note, section

NEEDS = ("plank", "mast", "rudder", "sail")
# (id, name, rule in words, (attribute, test, value), {need: ((words, value) x2)}, captain's log)
YARD_BOATS = (
    ("teal", "The Teal", "Wood parts in oak or larch only, and a canvas sail.", ("in", ("oak", "larch", "canvas")),
     {"plank": (("Oak plank", "oak"), ("Pine plank", "pine")), "mast": (("Elm mast", "elm"), ("Larch mast", "larch")),
      "rudder": (("Oak rudder", "oak"), ("Beech rudder", "beech")), "sail": (("Nylon sail", "nylon"), ("Canvas sail", "canvas"))},
     "Captain Ede: Caught little today. Sat a while with the lamp out and did not mind."),
    ("osprey", "The Osprey", "Nothing longer than 4 metres.", ("max", 4),
     {"plank": (("Plank, 5 m long", 5), ("Plank, 3 m long", 3)), "mast": (("Mast, 4 m long", 4), ("Mast, 6 m long", 6)),
      "rudder": (("Rudder, 2 m long", 2), ("Rudder, 5 m long", 5)), "sail": (("Sail on a 7 m yard", 7), ("Sail on a 3 m yard", 3))},
     "Captain Roe: Left the last of the bread for the gulls. They did not argue about it, for once."),
    ("lark", "The Lark", "Every part must carry the blue stamp.", ("is", "blue"),
     {"plank": (("Plank with a blue stamp", "blue"), ("Plank with a red stamp", "red")),
      "mast": (("Mast with no stamp", "none"), ("Mast with a blue stamp", "blue")),
      "rudder": (("Rudder with a blue stamp", "blue"), ("Rudder with a green stamp", "green")),
      "sail": (("Sail with a red stamp", "red"), ("Sail with a blue stamp", "blue"))},
     "Captain Imi: Blue is my sister's colour. I only ever said it was the chandler's."),
    ("dunlin", "The Dunlin", "Nothing heavier than 30 kilos.", ("max", 30),
     {"plank": (("Plank, 28 kg", 28), ("Plank, 41 kg", 41)), "mast": (("Mast, 45 kg", 45), ("Mast, 30 kg", 30)),
      "rudder": (("Rudder, 33 kg", 33), ("Rudder, 19 kg", 19)), "sail": (("Sail, 12 kg", 12), ("Sail, 36 kg, soaked", 36))},
     "Captain Sal: Kept her light so she would answer when I asked. She mostly did."),
    ("curlew", "The Curlew", "Only parts made in 1911, her own year, or earlier.", ("max", 1911),
     {"plank": (("Plank dated 1909", 1909), ("Plank dated 1932", 1932)), "mast": (("Mast dated 1950", 1950), ("Mast dated 1896", 1896)),
      "rudder": (("Rudder dated 1911", 1911), ("Rudder dated 1912", 1912)), "sail": (("Sail dated 1920", 1920), ("Sail dated 1904", 1904))},
     "Captain Penn: My father's boat, then mine. I talk to him at the tiller. The fish have heard worse."),
    ("puffin", "The Puffin", "No iron: every fitting must be copper or bronze.", ("in", ("copper", "bronze")),
     {"plank": (("Plank with copper nails", "copper"), ("Plank with iron nails", "iron")),
      "mast": (("Mast with an iron band", "iron"), ("Mast with a bronze band", "bronze")),
      "rudder": (("Rudder on bronze hinges", "bronze"), ("Rudder on iron hinges", "iron")),
      "sail": (("Sail with iron rings", "iron"), ("Sail with copper rings", "copper"))},
     "Captain Ruta: Last trip. Tied her well. Whoever comes next, she likes to be spoken to gently."),
)
_ui = {"boat": 0, "fitted": {}, "said": ""}


def passes(rule, value):
    kind, limit = rule
    if kind == "max":
        return value <= limit
    return value == limit if kind == "is" else value in limit


def answer(boat):
    """{need: index} of the one fitting part for each need (a test proves there is exactly one)."""
    return {need: [i for i, (_w, value) in enumerate(boat[4][need]) if passes(boat[3], value)][0] for need in NEEDS}


def yard_body(state):
    index = _ui["boat"]
    boat_id, name, rule, _rule, parts, log = YARD_BOATS[index]
    done = has_keep("boatyard", boat_id)
    tabs = "".join(button("boatyard", "boat", ("\u2713 " if has_keep("boatyard", b[0]) else "") + b[1].split()[-1], arg=i,
                          pressed=i == index, title=f"Boat {i + 1}: {b[1]}") for i, b in enumerate(YARD_BOATS))
    out = f'<div class="hb-row" role="group" aria-label="Boat">{tabs}</div>' + note(f"<strong>{name}</strong>. {rule}")
    if done:
        out += note("\u2713 Restored and on the shelf.") + note(f"<em>{log}</em>")
    else:
        for need in NEEDS:
            buttons = "".join(
                button("boatyard", "fit", words, arg=f"{need}.{i}", pressed=_ui["fitted"].get(need) == i)
                for i, (words, _value) in enumerate(parts[need]))
            out += f'<div class="hb-row" role="group" aria-label="{need.capitalize()}">{buttons}</div>'
        out += note(f"Fitted: {len(_ui['fitted'])} of {len(NEEDS)} parts.")
        out += f'<div class="hb-row">{button("boatyard", "check", "Check the boat", off=len(_ui["fitted"]) < len(NEEDS))}</div>'
    if _ui["said"]:
        out += note(_ui["said"])
    shelf = "".join(f'<span class="jar">\u26f5 {b[1]}</span>' if has_keep("boatyard", b[0])
                    else '<span class="jar jar--empty">\u25cc Empty berth</span>' for b in YARD_BOATS)
    return out + f'<div class="jar-shelf">{shelf}</div>' + note(f"Boats on the shelf: {len(keep_ids('boatyard'))} of {len(YARD_BOATS)}.")


def yard_act(state, name, arg):
    if name == "boat" and arg.isdigit() and int(arg) < len(YARD_BOATS):
        _ui.update(boat=int(arg), fitted={}, said="")
        return f"{YARD_BOATS[int(arg)][1]}."
    boat = YARD_BOATS[_ui["boat"]]
    if name == "fit":
        need, _, number = arg.partition(".")
        if need not in NEEDS or number not in ("0", "1"):
            return ""
        number = int(number)
        _ui["said"] = ""
        if _ui["fitted"].get(need) == number:
            del _ui["fitted"][need]
            return f"{need.capitalize()} taken out."
        _ui["fitted"][need] = number
        return f"{boat[4][need][number][0]} fitted."
    if name != "check" or len(_ui["fitted"]) < len(NEEDS):
        return ""
    wrong = [need for need in NEEDS if not passes(boat[3], boat[4][need][_ui["fitted"][need]][1])]
    if wrong:
        _ui["said"] = f"Not yet: the {' and the '.join(wrong)} break{'s' if len(wrong) == 1 else ''} the rule. Swap and try again."
        return _ui["said"]
    keep_add("boatyard", boat[0])
    _ui.update(fitted={}, said="")
    return f"{boat[1]} is restored. {boat[5]}"


section("boatyard", "shelves", "Boatyard", "Sort parts from the shelf to restore old boats. Each has a last captain's log.",
        yard_body, yard_act)
