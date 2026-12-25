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

# ---- R4-PI-18 harbour saboteur ----------------------------------------------------
BOATS = ("Kittiwake", "Marigold", "Sea Holly", "Puffin")
DAYS = 4
CASES = 8


def case_records(case):
    """(culprit, rows) where rows[boat] = [(crates declared, ice blocks bought, fuel cans)] per day. Fixed by the case number."""
    culprit = (case * 7 + 3) % len(BOATS)
    bad_day = (case * 5 + 1) % DAYS
    extra = 3 + case % 4
    rows = []
    for b in range(len(BOATS)):
        days = []
        for d in range(DAYS):
            crates = 4 + (case * 3 + b * 5 + d * 7) % 9
            trips = 1 + (case + b + d) % 2
            ice, fuel = 2 * crates, 3 * trips
            if b == culprit and (d == bad_day or (case >= 4 and d == (bad_day + 2) % DAYS)):
                ice += 2 * extra
            days.append((crates, ice, fuel))
        rows.append(days)
    return culprit, rows


_sab = {"case": 0, "answer": None}


def saboteur_body(state):
    case = _sab["case"]
    culprit, rows = case_records(case)
    head = "".join(f'<th scope="col">Day {d + 1}</th>' for d in range(DAYS))
    body = "".join(
        f'<tr><th scope="row">{BOATS[b]}</th>' + "".join(f"<td>{c} crates<br>{i} ice<br>{f} fuel</td>" for c, i, f in days) + "</tr>"
        for b, days in enumerate(rows))
    cases = "".join(button("saboteur", "case", (("\u2713 " if has_keep("saboteur", str(n)) else "")) + str(n + 1), arg=n, pressed=n == case)
                    for n in range(CASES))
    picks = "".join(button("saboteur", "name", BOATS[b], arg=b) for b in range(len(BOATS)))
    answer = _sab["answer"]
    result = ""
    if answer is not None:
        result = note(f"Right: {BOATS[culprit]} bought ice for fish it never declared." if answer == culprit
                      else f"Not {BOATS[answer]}: its ice always matches its crates. Check again.")
    return (f'<div class="hb-row" role="group" aria-label="Case">{cases}</div>'
            + note("Harbour rule: an honest boat buys 2 ice blocks for every crate it declares. Fuel only tells you how far it went.")
            + f'<div class="hb-scroll"><table class="hb-table"><thead><tr><th scope="col">Boat</th>{head}</tr></thead><tbody>{body}</tbody></table></div>'
            + note("Who is landing fish off the books?") + f'<div class="hb-row">{picks}</div>' + result
            + note(f"Cases solved: {len(keep_ids('saboteur'))} of {CASES}."))


def saboteur_act(state, name, arg):
    if not arg.isdigit():
        return ""
    number = int(arg)
    if name == "case" and number < CASES:
        _sab.update(case=number, answer=None)
        return f"Case {number + 1}."
    if name == "name" and number < len(BOATS):
        _sab["answer"] = number
        culprit, _rows = case_records(_sab["case"])
        if number == culprit:
            keep_add("saboteur", str(_sab["case"]))
            return "Case solved."
        return f"Not {BOATS[number]}."
    return ""


section("saboteur", "puzzles", "Harbour saboteur", "One boat is secretly overfishing. The catch records give it away.", saboteur_body, saboteur_act)
