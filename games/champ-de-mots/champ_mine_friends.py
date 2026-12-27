"""Made for you: playing with a friend, with no server and no chat. R4-PN-13, two-person translation (a short code gives
two people the same ten words: one sees French, the other English). R4-PN-14, cheer cards (a preset French cheer as a
code a friend pastes into their own farm).
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from js import document

from champ_extras import ui_button, ui_text
from champ_mine import STRIP, Run, choice_question, new_rng, register_tool, whole
from champ_model import state


def text_field(body, field_id, label, value=""):
    field = document.createElement("input")
    field.id = field_id
    field.setAttribute("type", "text")
    field.setAttribute("autocomplete", "off")
    field.setAttribute("aria-label", label)
    field.setAttribute("placeholder", label)
    field.value = value
    body.appendChild(field)
    return field


# --- R4-PN-13: two-person translation ---------------------------------------

CODE_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
DUET_SIZE = 10
duet = {"code": "", "seat": None, "note": "", "together": 0}
duet_run = Run("duet", "duet")


def make_code(rng=None):
    """DUET-<weeks covered>-<five letters>; the weeks follow how far this farm has been planted."""
    rng = rng or new_rng()
    planted = [p.sequence for p in state.plots if p.last_reviewed is not None]
    weeks = max(2, max(planted, default=2))
    return f"DUET-{weeks:02d}-" + "".join(rng.choice(CODE_LETTERS) for _ in range(5))


def read_code(text):
    """The tidied code and its number of weeks, or None."""
    parts = str(text).strip().upper().split("-")
    if len(parts) != 3 or parts[0] != "DUET" or not parts[1].isdecimal() or len(parts[1]) > 2 or len(parts[2]) != 5:
        return None
    if any(letter not in CODE_LETTERS for letter in parts[2]):
        return None
    weeks = int(parts[1])
    if not 1 <= weeks <= 99:
        return None
    return f"DUET-{weeks:02d}-{parts[2]}", weeks


def duet_words(code):
    """The same ten [(plot_id, french, english)] for everyone holding this code."""
    read = read_code(code)
    if read is None:
        return []
    pool, seen = [], set()
    for plot in state.plots:
        if plot.topic_type != "vocab" or plot.sequence > read[1]:
            continue
        french, english = plot.items[0].get("fr", ""), plot.items[0].get("en", "")
        if french and english and french not in seen and english not in seen:
            seen.update((french, english))
            pool.append((plot.plot_id, french, english))
    return new_rng(read[0]).sample(pool, min(DUET_SIZE, len(pool)))


def duet_questions(code, seat):
    words = duet_words(code)
    mine, theirs = (1, 2) if seat == "fr" else (2, 1)
    rng = new_rng(f"{code}-{seat}")
    items = []
    for word in words:
        others = [w[theirs] for w in words if w is not word]
        choices = rng.sample(others, min(3, len(others))) + [word[theirs]]
        rng.shuffle(choices)
        instruction = "Tell your partner, then pick the " + ("English" if seat == "fr" else "French")
        items.append((choice_question("Two-person translation", instruction, word[mine], choices, word[theirs]), word[0]))
    return items


def _duet_done(run):
    duet["together"] += 1


def take_seat(seat, code):
    read = read_code(code)
    if read is None:
        duet["note"] = "That is not a duet code. It looks like DUET-04-ABCDE."
        return False
    duet.update({"code": read[0], "seat": seat, "note": ""})
    return duet_run.start(duet_questions(read[0], seat), _duet_done)


def _new_code():
    duet.update({"code": make_code(), "seat": None, "note": ""})
    duet_run.clear()


def _leave_duet():
    duet.update({"seat": None, "note": ""})
    duet_run.clear()


def _render_duet(body):
    body.appendChild(ui_text("p", f"Duets finished: {duet['together']}.", "status-line"))
    if duet_run.active or duet_run.done:
        side = "French" if duet["seat"] == "fr" else "English"
        body.appendChild(ui_text("p", f"Code {duet['code']} · you see the {side}.", "practice-note"))
        duet_run.render(body)
        if duet_run.done:
            body.appendChild(ui_text("p", f"{duet_run.right} of {len(duet_run.items)} right. Merci, partenaire.",
                                     "status-line"))
            body.appendChild(ui_button("Another duet", _leave_duet, "duet-again-button"))
        return
    body.appendChild(ui_text("p", "1. One of you makes a code and sends it in any app. 2. You both enter it. 3. One takes "
                             "the French seat and one the English seat. You see the same ten words in the same order, so "
                             "talk each one out, then each answer on your own screen.", "row-blurb"))
    body.appendChild(ui_button("Make a new code", _new_code, "duet-new-button"))
    field = text_field(body, "duet-code", "Duet code", duet["code"])
    body.appendChild(ui_button("Sit in the French seat", lambda: take_seat("fr", field.value), "duet-fr-button",
                               "primary"))
    body.appendChild(ui_button("Sit in the English seat", lambda: take_seat("en", field.value), "duet-en-button",
                               "primary"))
    if duet["note"]:
        body.appendChild(ui_text("p", duet["note"], "status-line"))


def _save_duet():
    return {"together": duet["together"]} if duet["together"] else None


def _load_duet(raw):
    duet.update({"code": "", "seat": None, "note": "",
                 "together": whole(raw.get("together")) if isinstance(raw, dict) else 0})
    duet_run.clear()


register_tool("duet", "Two-person translation", "👥", "Looks and friends", _render_duet,
              note="A co-op practice for two, talked out in any app. A right answer waters that word's plot on the farm "
                   "of whoever answers.", save=_save_duet, load=_load_duet)


# --- R4-PN-14: cheer cards --------------------------------------------------

CHEERS = (
    ("Bravo !", "Well done!", "👏"), ("Courage !", "Hang in there!", "💪"),
    ("Continue comme ça !", "Keep it up!", "🌱"), ("Bonne chance !", "Good luck!", "🍀"),
    ("Félicitations !", "Congratulations!", "🎉"), ("Bien joué !", "Nicely played!", "⭐"),
    ("Chapeau !", "Hats off!", "🎩"), ("Quel beau champ !", "What a lovely field!", "🌻"),
)
SHELF = 5
cheers = {"got": [], "note": "", "code": ""}  # got: cheer numbers, newest last


def cheer_code(number):
    return f"CHEER-{number + 1}"


def add_cheer(text):
    parts = str(text).strip().upper().split("-")
    number = int(parts[1]) - 1 if len(parts) == 2 and parts[0] == "CHEER" and parts[1].isdecimal() and len(parts[1]) < 3 else -1
    if not 0 <= number < len(CHEERS):
        cheers["note"] = "That is not a cheer code. It looks like CHEER-1."
        return False
    cheers["got"] = (cheers["got"] + [number])[-SHELF:]
    cheers["note"] = f"Pinned to your farm: {CHEERS[number][0]}"
    return True


def clear_cheers():
    cheers.update({"got": [], "note": "Cards taken down."})


def _strip_cheers(strip):
    if not cheers["got"]:
        return False
    box = ui_text("div", "", "mine-cheers")
    box.id = "mine-cheers"
    for number in cheers["got"]:
        french, english, icon = CHEERS[number]
        card = ui_text("span", f"{icon} {french}", "mine-cheer")
        card.setAttribute("title", english)
        box.appendChild(card)
    strip.appendChild(box)
    return True


def _choose(number):
    cheers.update({"code": cheer_code(number), "note": f"Send this code to your friend: {cheer_code(number)}"})


def _render_cheers(body):
    body.appendChild(ui_text("p", "Send a cheer: pick one, then send its code in any app.", "practice-context"))
    for number, (french, english, icon) in enumerate(CHEERS):
        body.appendChild(ui_button(f"{icon} {french} ({english})", lambda n=number: _choose(n),
                                   f"cheer-send-{number}-button"))
    body.appendChild(ui_text("p", "Got a code from a friend?", "practice-context"))
    field = text_field(body, "cheer-code", "Cheer code")
    body.appendChild(ui_button("Pin it to my farm", lambda: add_cheer(field.value), "cheer-add-button", "primary"))
    if cheers["note"]:
        note = ui_text("p", cheers["note"], "status-line")
        note.id = "cheer-note"
        note.setAttribute("role", "status")
        body.appendChild(note)
    if cheers["got"]:
        body.appendChild(ui_button("Take my cards down", clear_cheers, "cheer-clear-button"))


def _save_cheers():
    return list(cheers["got"]) if cheers["got"] else None


def _load_cheers(raw):
    got = raw if isinstance(raw, list) else []
    cheers.update({"got": [n for n in got if type(n) is int and 0 <= n < len(CHEERS)][-SHELF:], "note": "", "code": ""})


STRIP.append(_strip_cheers)
register_tool("cheers", "Cheer cards", "💌", "Looks and friends", _render_cheers,
              note="A small French cheer for a friend's farm. Preset words only, so there is no chat.",
              save=_save_cheers, load=_load_cheers)
