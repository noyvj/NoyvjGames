"""Puzzle shed, part 2: the salvage beach (R4-PI-17) and the harbour saboteur (R4-PI-18). Calm, no timers, no penalty."""

from tide_keep import button, has_keep, keep_add, keep_ids, note, section

# ---- R4-PI-17 salvage beach ---------------------------------------------------
BINS = ("Wood", "Glass", "Metal", "Cloth")
SALVAGE = (
    ("a split oar", "Wood"), ("a blue bottle", "Glass"), ("a bent anchor link", "Metal"), ("a faded flag", "Cloth"),
    ("a crate slat", "Wood"), ("a net float of green glass", "Glass"), ("a rusty kettle", "Metal"), ("a knotted sail scrap", "Cloth"),
    ("a carved tiller", "Wood"), ("a jam jar with a note inside", "Glass"), ("a brass porthole ring", "Metal"), ("a wool cap", "Cloth"),
    ("a plank from a skiff", "Wood"), ("a lamp chimney", "Glass"), ("a ship's bell clapper", "Metal"), ("an oilskin sleeve", "Cloth"),
    ("a barrel stave", "Wood"), ("a frosted sea-glass marble", "Glass"), ("a fishhook tin", "Metal"), ("a canvas bag", "Cloth"),
)


def salvage_left():
    return [item for item, _bin in SALVAGE if not has_keep("salvage", item)]


_salvage = {"message": ""}


def salvage_body(state):
    left = salvage_left()
    shelves = []
    for name in BINS:
        items = [i for i, b in SALVAGE if b == name and has_keep("salvage", i)]
        shelves.append(f'<p class="comparison-message"><strong>{name} shelf</strong>: {", ".join(items) or "empty"}</p>')
    if left:
        offer = note(f"On the sand: {left[0]}. Which shelf?") + '<div class="hb-row">' + "".join(
            button("salvage", "shelve", name, arg=name) for name in BINS) + "</div>"
    else:
        offer = note("The beach is clear. Every find has a home.")
    return offer + note(_salvage["message"]) + "".join(shelves) + note(f"Sorted: {len(SALVAGE) - len(left)} of {len(SALVAGE)}.")


def salvage_act(state, name, arg):
    left = salvage_left()
    if name != "shelve" or not left:
        return ""
    item = left[0]
    right = dict(SALVAGE)[item]
    if arg != right:
        _salvage["message"] = f"Look again: {item} is not {arg.lower()}."
        return _salvage["message"]
    keep_add("salvage", item)
    _salvage["message"] = f"You set {item} on the {right.lower()} shelf."
    return _salvage["message"]


section("salvage", "puzzles", "Salvage beach", "Sort what washed up onto the right shelf. Unhurried, and nothing is lost by guessing.", salvage_body, salvage_act)
