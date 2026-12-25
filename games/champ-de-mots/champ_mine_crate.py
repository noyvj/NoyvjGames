"""Made for you: R4-PN-26, unpack the crate. Items come out of a moving box one at a time; choose the right French label
(article and all) and the item takes its place in the room. A right label waters that word's plot. Nothing is timed.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random

from champ_extras import ui_button, ui_text
from champ_mine import register_tool, water_words
from champ_points import record_practice


# room -> (name, wall, floor, [(picture, label, wrong-article label, plot's catalog French, English)])
ROOMS = {
    "bedroom": ("Bedroom", "#46557a", "#6b4a2f", (
        ("🧳", "une valise", "un valise", "une valise", "a suitcase"),
        ("🖼️", "une affiche", "un affiche", "une affiche", "a poster"),
        ("📷", "une photo", "un photo", "une photo", "a photo"),
        ("📕", "un livre", "une livre", "un livre", "a book"),
        ("👔", "une chemise", "un chemise", "une chemise", "a shirt"),
        ("🧥", "un manteau", "une manteau", "un manteau", "a coat"),
        ("👗", "une robe", "un robe", "une robe", "a dress"),
        ("🧦", "des chaussettes", "une chaussettes", "des chaussettes", "socks"),
        ("👞", "des chaussures", "un chaussures", "des chaussures", "shoes"),
        ("🎩", "un chapeau", "une chapeau", "un chapeau", "a hat"),
    )),
    "bathroom": ("Bathroom", "#3d7472", "#8b93a3", (
        ("🪥", "une brosse à dents", "un brosse à dents", "une brosse à dents", "a toothbrush"),
        ("🦷", "du dentifrice", "de la dentifrice", "du dentifrice", "toothpaste"),
        ("🛁", "une serviette de bain", "un serviette de bain", "une serviette (de bain)", "a bath towel"),
        ("🧴", "du shampooing", "de la shampooing", "du shampooing", "shampoo"),
        ("💨", "un sèche-cheveux", "une sèche-cheveux", "un sèche-cheveux", "a hair-dryer"),
    )),
    "kitchen": ("Kitchen", "#8a6a45", "#4f4a45", (
        ("🍞", "du pain", "de la pain", "du pain / du pain grillé", "bread"),
        ("🍓", "de la confiture", "du confiture", "de la confiture", "jam"),
        ("🧈", "du beurre", "de la beurre", "du beurre", "butter"),
        ("🥛", "du lait", "de la lait", "du lait", "milk"),
        ("🧀", "du fromage", "de la fromage", "du fromage", "cheese"),
        ("🍎", "une pomme", "un pomme", "une pomme", "an apple"),
        ("🍌", "une banane", "un banane", "une banane", "a banana"),
        ("🧂", "du sel", "de la sel", "du sel", "salt"),
        ("🍚", "du riz", "de la riz", "du riz", "rice"),
        ("🥕", "une carotte", "un carotte", "une carotte", "a carrot"),
    )),
}
crate = {"room": "bedroom", "placed": {}, "note": "", "rooms_done": []}


def order(room):
    """The order things come out of the box: mixed, and the same each time."""
    indices = list(range(len(ROOMS[room][3])))
    random.Random(room).shuffle(indices)
    return indices


def placed(room):
    return crate["placed"].get(room, [])


def next_item(room):
    return next((i for i in order(room) if i not in placed(room)), None)


def choices_for(room, index):
    items = ROOMS[room][3]
    rng = random.Random(f"{room}-{index}")
    others = rng.sample([item[1] for i, item in enumerate(items) if i != index], 2)
    found = [items[index][1], items[index][2], *others]
    rng.shuffle(found)
    return found


def label(text):
    room = crate["room"]
    index = next_item(room)
    if index is None:
        return None
    _picture, right, _wrong, catalog, english = ROOMS[room][3][index]
    if text != right:
        record_practice("crate", False)
        crate["note"] = f"Not “{text}”. It is {english}: check the word and its article."
        return False
    record_practice("crate", True)
    water_words([catalog], "crate")
    crate["placed"][room] = placed(room) + [index]
    crate["note"] = f"{right}: {english}. In it goes."
    if next_item(room) is None:
        if room not in crate["rooms_done"]:
            crate["rooms_done"].append(room)
        crate["note"] += " The box is empty."
    return True


def choose_room(room):
    if room in ROOMS:
        crate.update({"room": room, "note": ""})


def pack_again():
    crate["placed"].pop(crate["room"], None)
    crate["note"] = ""


def room_svg(room):
    _name, wall, floor, items = ROOMS[room]
    parts = [f'<rect width="300" height="200" fill="{wall}"/>', f'<rect y="160" width="300" height="40" fill="{floor}"/>',
             '<rect x="232" y="14" width="54" height="46" rx="3" fill="#cfe6ff" stroke="#f3efe4" stroke-width="4"/>',
             '<path d="M259 14 V60 M232 37 H286" stroke="#f3efe4" stroke-width="2"/>']
    parts += [f'<rect x="12" y="{y}" width="208" height="5" fill="#c99a63"/>' for y in (62, 112)]
    spots = [(34 + 40 * (n % 5), 56 + 50 * (n // 5)) for n in range(10)]
    for spot, index in enumerate(placed(room)):
        x, y = spots[spot % len(spots)]
        parts.append(f'<text x="{x}" y="{y}" font-size="26" text-anchor="middle">{items[index][0]}</text>')
    left = len(items) - len(placed(room))
    if left:
        parts.append('<path d="M232 126 H288 V168 H232 Z" fill="#b98a4a" stroke="#7a5a2c" stroke-width="2"/>'
                     '<path d="M232 126 L222 114 M288 126 L298 114" stroke="#b98a4a" stroke-width="5"/>'
                     f'<text x="260" y="153" font-size="16" text-anchor="middle" fill="#3a2a10">{left}</text>')
    return (f'<svg viewBox="0 0 300 200" width="100%" role="img" aria-label="{ROOMS[room][0]} with '
            f'{len(placed(room))} of {len(items)} things unpacked" xmlns="http://www.w3.org/2000/svg">'
            + "".join(parts) + "</svg>")


def _render(body):
    body.appendChild(ui_text("p", f"Rooms unpacked: {len(crate['rooms_done'])} of {len(ROOMS)}.", "status-line"))
    for key, (name, _wall, _floor, items) in ROOMS.items():
        button = ui_button(f"{name} ({len(placed(key))}/{len(items)})", lambda k=key: choose_room(k),
                           f"crate-room-{key}-button")
        button.setAttribute("aria-pressed", "true" if key == crate["room"] else "false")
        body.appendChild(button)
    room = crate["room"]
    art = ui_text("div", "", "mine-room")
    art.innerHTML = room_svg(room)
    body.appendChild(art)
    if crate["note"]:
        note = ui_text("p", crate["note"], "status-line")
        note.id = "crate-note"
        note.setAttribute("role", "status")
        body.appendChild(note)
    index = next_item(room)
    if index is None:
        items = ROOMS[room][3]
        body.appendChild(ui_text("p", " · ".join(items[i][1] for i in order(room)), "row-blurb"))
        body.appendChild(ui_button("Pack it up and unpack again", pack_again, "crate-again-button"))
        return
    picture, *_rest, english = ROOMS[room][3][index]
    body.appendChild(ui_text("p", f"Out of the box: {picture} ({english}). Which label is it?", "practice-prompt"))
    for number, text in enumerate(choices_for(room, index)):
        button = ui_button(text, lambda t=text: label(t), f"crate-choice-{number}", "choice")
        button.setAttribute("lang", "fr")
        body.appendChild(button)


def _save():
    if not crate["placed"] and not crate["rooms_done"]:
        return None
    return {"placed": {room: list(found) for room, found in crate["placed"].items()},
            "rooms_done": list(crate["rooms_done"])}


def _load(raw):
    raw = raw if isinstance(raw, dict) else {}
    saved, done = raw.get("placed"), raw.get("rooms_done")
    crate.update({"room": "bedroom", "note": "", "placed": {}})
    for room, found in (saved.items() if isinstance(saved, dict) else ()):
        if room in ROOMS and isinstance(found, list):
            kept = [i for i in order(room) if i in found]
            if kept:
                crate["placed"][room] = kept
    crate["rooms_done"] = [room for room in ROOMS if isinstance(done, list) and room in done]


register_tool("crate", "Unpack the crate", "📦", "Games", _render,
              note="Moving-in day. Label each thing as it comes out of the box and it takes its place in the room.",
              save=_save, load=_load)
