"""Made for you: R4-PN-11, the grammar rule board. Change the word tiles of a French sentence until it says what the gate
asks; a sentence that agrees with itself and matches opens the gate and waters that grammar plot. Hand-written.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from pyodide.ffi import create_proxy

import champ_extras
from champ_extras import ui_button, ui_text
from champ_mine import register_tool, water_words
from champ_points import record_practice


# (what the gate asks, what the scene must show, tiles, grammar plot). A tile is a fixed word, or
# (the options, the index it starts on, the right index, {option: picture})
GATE_LEVELS = (
    ("The cats are sleeping.", "🐈🐈 💤", (
        (("Le", "La", "Les"), 0, 2, {}), (("chat", "chats"), 0, 1, {"chat": "🐈", "chats": "🐈🐈"}),
        (("dort", "dorment"), 0, 1, {"dort": "💤", "dorment": "💤"})), "fren151-w1-grammar001"),
    ("The flowers are red.", "🌹🌹 🔴", (
        (("La", "Le", "Les"), 0, 2, {}), (("fleur", "fleurs"), 0, 1, {"fleur": "🌹", "fleurs": "🌹🌹"}),
        (("est", "sont"), 0, 1, {}), (("rouge", "rouges"), 0, 1, {"rouge": "🔴", "rouges": "🔴"})),
     "fren151-w11-grammar001"),
    ("The house is small.", "🏠 🤏", (
        (("Le", "La", "Les"), 0, 1, {}), (("sac", "maison"), 0, 1, {"sac": "🎒", "maison": "🏠"}),
        (("est", "sont"), 0, 0, {}),
        (("petit", "petite", "petits"), 0, 1, {"petit": "🤏", "petite": "🤏", "petits": "🤏"})),
     "fren151-w11-grammar001"),
    ("I do not eat bread.", "🚫🍞", (
        "Je", (("(nothing)", "ne"), 0, 1, {}), "mange", (("(nothing)", "pas"), 0, 1, {"pas": "🚫"}),
        (("du", "de", "des"), 0, 1, {}), (("pain",), 0, 0, {"pain": "🍞"})), "fren151-w5-grammar003"),
    ("I am drinking some water.", "🥤 💧", (
        "Je", (("mange", "bois"), 0, 1, {"mange": "🍽️", "bois": "🥤"}), (("du", "de la", "de l'", "des"), 0, 2, {}),
        (("lait", "eau"), 0, 1, {"lait": "🥛", "eau": "💧"})), "fren152-w9-grammar001"),
    ("This man is tall.", "👉👨 📏", (
        (("Ce", "Cet", "Cette", "Ces"), 0, 1, {"Ce": "👉", "Cet": "👉", "Cette": "👉", "Ces": "👉👉"}),
        (("garçon", "homme"), 0, 1, {"garçon": "👦", "homme": "👨"}), (("est", "sont"), 0, 0, {}),
        (("grand", "grande"), 0, 0, {"grand": "📏", "grande": "📏"})), "fren152-w6-grammar003"),
    ("These shoes are black.", "👞👞 ⚫", (
        (("Ce", "Cette", "Ces"), 0, 2, {}),
        (("chapeau", "chaussure", "chaussures"), 0, 2, {"chapeau": "🎩", "chaussure": "👞", "chaussures": "👞👞"}),
        (("est", "sont"), 0, 1, {}),
        (("noir", "noire", "noirs", "noires"), 0, 3, {"noir": "⚫", "noire": "⚫", "noirs": "⚫", "noires": "⚫"})),
     "fren152-w6-grammar003"),
    ("I am going to the beach.", "🚶 🏖️", (
        "Je", "vais", (("au", "à la", "à l'", "aux"), 0, 1, {}),
        (("cinéma", "plage"), 0, 1, {"cinéma": "🚶 🎬", "plage": "🚶 🏖️"})), "fren151-w7-grammar004"),
    ("We are going to school.", "🚶🚶 🏫", (
        (("Je vais", "Nous allons"), 0, 1, {"Je vais": "🚶", "Nous allons": "🚶🚶"}),
        (("au", "à la", "à l'", "aux"), 0, 2, {}),
        (("parc", "école"), 0, 1, {"parc": "🌳", "école": "🏫"})), "fren151-w7-grammar004"),
    ("It is my friend (a woman).", "🙋 👩‍🤝", (
        "C'est", (("mon", "ma", "mes"), 0, 0, {"mon": "🙋", "ma": "🙋", "mes": "🙋"}),
        (("père", "amie"), 0, 1, {"père": "👨", "amie": "👩‍🤝"})), "fren151-w9-grammar001"),
    ("She went to Paris.", "👩 🗼", (
        (("Il", "Elle", "Ils"), 0, 1, {"Il": "👨", "Elle": "👩", "Ils": "👨👨"}), (("a", "est", "sont"), 0, 1, {}),
        (("allé", "allée", "allés"), 0, 1, {}), (("à Paris",), 0, 0, {"à Paris": "🗼"})), "fren152-w13-grammar001"),
    ("The girls have arrived.", "👧👧 🏁", (
        (("Le", "La", "Les"), 0, 2, {}),
        (("garçon", "fille", "filles"), 0, 2, {"garçon": "👦", "fille": "👧", "filles": "👧👧"}),
        (("a", "est", "sont"), 0, 2, {}),
        (("arrivé", "arrivée", "arrivés", "arrivées"), 0, 3,
         {"arrivé": "🏁", "arrivée": "🏁", "arrivés": "🏁", "arrivées": "🏁"})), "fren152-w13-grammar001"),
)
gates = {"level": 0, "choice": [], "open": [], "note": "", "tried": set()}


def _tiles(level):
    return GATE_LEVELS[level][2]


def open_level(level):
    if not 0 <= level < len(GATE_LEVELS):
        return False
    gates.update({"level": level, "note": "",
                  "choice": [None if isinstance(t, str) else t[1] for t in _tiles(level)]})
    return True


def slide(tile, step=1):
    """Turn a changeable tile to its next (or previous) word."""
    tiles = _tiles(gates["level"])
    if not 0 <= tile < len(tiles) or isinstance(tiles[tile], str):
        return False
    gates["choice"][tile] = (gates["choice"][tile] + step) % len(tiles[tile][0])
    gates["note"] = ""
    return True


def words_now():
    return [t if isinstance(t, str) else t[0][gates["choice"][i]] for i, t in enumerate(_tiles(gates["level"]))]


def sentence():
    text = " ".join(w for w in words_now() if w != "(nothing)").replace("l' ", "l'")
    return text[:1].upper() + text[1:] + "."


def scene():
    parts = [t[3].get(w, "") for t, w in zip(_tiles(gates["level"]), words_now()) if not isinstance(t, str)]
    return " ".join(p for p in parts if p) or "·"


def is_right():
    return all(isinstance(t, str) or gates["choice"][i] == t[2] for i, t in enumerate(_tiles(gates["level"])))


def check_gate():
    level = gates["level"]
    if is_right():
        if level not in gates["open"]:
            gates["open"].append(level)
            record_practice("gates", True)
        water_words([GATE_LEVELS[level][3]], "gates")
        gates["note"] = f"The gate swings open. {sentence()}"
        return True
    attempt = (level, tuple(gates["choice"]))
    if attempt not in gates["tried"]:
        gates["tried"].add(attempt)
        record_practice("gates", False)
    gates["note"] = "The gate stays shut. Check that every word agrees with the others, and that it says what is asked."
    return False


def _save():
    return {"open": sorted(gates["open"])} if gates["open"] else None


def _load(raw):
    opened = raw.get("open") if isinstance(raw, dict) else None
    gates["open"] = [n for n in range(len(GATE_LEVELS)) if isinstance(opened, list) and n in opened]
    gates.update({"tried": set(), "note": "", "choice": []})


def _first_shut():
    return next((n for n in range(len(GATE_LEVELS)) if n not in gates["open"]), 0)


def _keys(tile):
    def handler(event):
        step = {"ArrowRight": 1, "ArrowUp": 1, "ArrowLeft": -1, "ArrowDown": -1}.get(str(event.key))
        if step is not None:
            event.preventDefault()
            slide(tile, step)
            champ_extras.render()
    return handler


def _render(body):
    body.appendChild(ui_text("p", f"Gates open: {len(gates['open'])} of {len(GATE_LEVELS)}.", "status-line"))
    if not gates["choice"]:
        open_level(_first_shut())
    level = gates["level"]
    asked, target, tiles, _plot = GATE_LEVELS[level]
    is_open = level in gates["open"] and is_right()
    body.appendChild(ui_text("p", f"Gate {level + 1}: make it say “{asked}” {'🔓' if is_open else '🔒'}",
                             "practice-prompt"))
    world = ui_text("p", f"Your words show: {scene()}   ·   The gate wants: {target}", "mine-scene")
    world.id = "gates-scene"
    body.appendChild(world)
    row = ui_text("div", "", "mine-tiles")
    for index, tile in enumerate(tiles):
        if isinstance(tile, str):
            row.appendChild(ui_text("span", tile, "mine-tile mine-tile--fixed"))
            continue
        word = tile[0][gates["choice"][index]]
        button = ui_button(f"{word} ⇅" if len(tile[0]) > 1 else word, lambda i=index: slide(i), f"gates-tile-{index}",
                           "mine-tile")
        button.setAttribute("aria-label", f"Tile {index + 1}: {word}. Press for the next word, or use the arrow keys.")
        proxy = create_proxy(_keys(index))
        button.addEventListener("keydown", proxy)
        if champ_extras._BUILDING:
            champ_extras._PROXIES[champ_extras._BUILDING[-1]].append(proxy)
        row.appendChild(button)
    body.appendChild(row)
    body.appendChild(ui_button("Try the gate", check_gate, "gates-check-button", "primary"))
    if gates["note"]:
        note = ui_text("p", gates["note"], "status-line")
        note.id = "gates-note"
        note.setAttribute("role", "status")
        body.appendChild(note)
    count = len(GATE_LEVELS)
    body.appendChild(ui_button("← Previous gate", lambda: open_level((level - 1) % count), "gates-previous-button"))
    body.appendChild(ui_button("Next gate →", lambda: open_level((level + 1) % count), "gates-next-button"))


register_tool("gates", "Grammar rule board", "🚪", "Games", _render,
              note="Tap a tile to change its word. The whole sentence has to agree and say what the gate asks.",
              save=_save, load=_load)
