"""Little flat drawings: a face, the room that fills with the things a life collects, and the picture of a finished day."""

SKINS = ("#f6d7c3", "#eabd9d", "#d69e78", "#b77b56", "#8d5a3b", "#5e3b2a")
HAIR_COLOURS = ("#2a211f", "#5a3b28", "#9a6a35", "#c9a13b", "#8b2f2f", "#c9c6c4")
TOPS = ("#5b7fbf", "#c96f6f", "#6e9e6a", "#8a6bbf", "#c59a4a", "#5f9ca3")
HAIR_NAMES = ("Short", "Curly", "Fringe", "Long", "Bun", "Cropped silver")
EXTRA_NAMES = ("Nothing", "Glasses", "Beanie", "Freckles")

HAIR = (
    '<path d="M18 27Q18 12 32 12T46 27Q40 19 32 20T18 27Z"/>',
    '<circle cx="21" cy="20" r="6"/><circle cx="28" cy="15" r="6.5"/><circle cx="37" cy="15" r="6.5"/><circle cx="43" cy="21" r="6"/>',
    '<path d="M17 30Q14 11 32 11T47 30L42 22Q32 27 22 22Z"/>',
    '<path d="M16 46Q12 12 32 11T48 46L43 44Q46 22 32 20T21 44Z"/>',
    '<circle cx="32" cy="10" r="6"/><path d="M18 27Q18 13 32 13T46 27Q39 20 32 20T18 27Z"/>',
    '<path d="M20 24Q21 14 32 14T44 24Q38 18 32 19T20 24Z"/>',
)


def face_bits(look, mood=60):
    hair_colour = HAIR_COLOURS[look["hair_colour"] % len(HAIR_COLOURS)]
    mouth = "M26 36Q32 42 38 36" if mood >= 65 else "M27 38Q32 40 37 38" if mood >= 35 else "M27 40Q32 36 37 40"
    out = ('<path d="M10 64Q12 46 32 46T54 64Z" fill="%s"/><ellipse cx="32" cy="29" rx="13.5" ry="15" fill="%s"/>'
           % (TOPS[look["top"] % len(TOPS)], SKINS[look["skin"] % len(SKINS)]))
    out += '<g fill="%s">%s</g>' % (hair_colour, HAIR[look["hair"] % len(HAIR)])
    out += ('<circle cx="27" cy="29" r="1.6" fill="#2a2230"/><circle cx="37" cy="29" r="1.6" fill="#2a2230"/>'
            '<path d="%s" fill="none" stroke="#2a2230" stroke-width="1.6" stroke-linecap="round"/>' % mouth)
    extra = look["extra"] % len(EXTRA_NAMES)
    if extra == 1:
        out += '<g fill="none" stroke="#2a2230" stroke-width="1.2"><circle cx="27" cy="29" r="4.2"/><circle cx="37" cy="29" r="4.2"/><path d="M31 29H33"/></g>'
    elif extra == 2:
        out += '<path d="M18 22Q19 8 32 8T46 22Z" fill="%s"/><rect x="17" y="19" width="30" height="5" rx="2.5" fill="#e8e2d4"/>' % TOPS[(look["top"] + 1) % len(TOPS)]
    elif extra == 3:
        out += '<g fill="#9a5a40"><circle cx="24" cy="33" r=".8"/><circle cx="26" cy="35" r=".8"/><circle cx="39" cy="33" r=".8"/><circle cx="37" cy="35" r=".8"/></g>'
    return out


def portrait(look, name, mood=60):
    return ('<svg class="us-face-svg" viewBox="0 0 64 64" role="img" aria-label="%s">%s</svg>'
            % (escape("Portrait of " + name), face_bits(look, mood)))


def escape(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


# Each thing that can live in a room: drawn in a 40 by 40 square whose bottom is the floor (or shelf) it sits on.
THINGS = {
    "curtains": '<path d="M2 2H38V6H2Z" fill="#6a4f7a"/><path d="M4 6Q12 22 5 38H16Q12 20 16 6Z" fill="#8a6b9e"/><path d="M36 6Q28 22 35 38H24Q28 20 24 6Z" fill="#8a6b9e"/>',
    "lamp": '<rect x="18" y="14" width="4" height="22" fill="#6b5a4a"/><ellipse cx="20" cy="37" rx="10" ry="3" fill="#6b5a4a"/><path d="M8 16Q20 -4 32 16Z" fill="#f2b95c"/>',
    "mattress": '<rect x="1" y="24" width="38" height="12" rx="4" fill="#d8d3e8"/><rect x="3" y="19" width="13" height="8" rx="4" fill="#fff"/><rect x="2" y="36" width="4" height="4" fill="#5a4636"/><rect x="34" y="36" width="4" height="4" fill="#5a4636"/>',
    "kettle": '<path d="M10 38Q8 18 20 18T30 38Z" fill="#c96f6f"/><path d="M29 26L37 20L31 32Z" fill="#c96f6f"/><path d="M13 20Q20 8 27 20" fill="none" stroke="#5a4636" stroke-width="3"/>',
    "desklamp": '<path d="M10 37H26M18 37L14 24L26 12" fill="none" stroke="#5f6f86" stroke-width="3"/><path d="M22 8L34 14L28 22Z" fill="#8fb7c9"/>',
    "bookshelf": '<rect x="6" y="2" width="28" height="36" fill="#7a5a3f"/><g fill="#d8b45a"><rect x="9" y="5" width="4" height="12"/><rect x="19" y="21" width="5" height="13"/></g><g fill="#7fa8c9"><rect x="14" y="7" width="4" height="10"/><rect x="25" y="21" width="4" height="13"/></g><path d="M6 19H34" stroke="#5a4130" stroke-width="3"/>',
    "dogbed": '<ellipse cx="20" cy="34" rx="18" ry="6" fill="#8a6b9e"/><ellipse cx="20" cy="28" rx="10" ry="7" fill="#c89560"/><circle cx="29" cy="24" r="6" fill="#c89560"/><path d="M33 20L36 27L31 26Z" fill="#8a5f38"/><circle cx="30" cy="23" r="1" fill="#2a2230"/>',
    "record": '<rect x="4" y="22" width="32" height="15" rx="2" fill="#6f4a3a"/><circle cx="17" cy="22" r="10" fill="#1e1b24"/><circle cx="17" cy="22" r="3" fill="#d9707a"/><path d="M33 14L24 22" stroke="#cfd3de" stroke-width="2"/>',
    "blanket": '<path d="M3 38Q6 20 20 22T37 38Z" fill="#b86e6e"/><path d="M8 32H32M12 26H28" stroke="#e7b7a0" stroke-width="2"/>',
    "mug": '<rect x="12" y="22" width="14" height="16" rx="3" fill="#6fa3a8"/><path d="M26 26Q34 28 26 34" fill="none" stroke="#6fa3a8" stroke-width="3"/><path d="M16 18Q13 13 18 9M23 18Q20 13 25 9" fill="none" stroke="#b9c0d8" stroke-width="1.5"/>',
    "photo": '<rect x="6" y="8" width="28" height="22" fill="#c9a45c"/><rect x="9" y="11" width="22" height="16" fill="#a8c8e0"/><path d="M9 27L17 18L24 27Z" fill="#6e9e6a"/>',
    "cactus": '<path d="M12 28H28L25 39H15Z" fill="#b86a4a"/><rect x="17" y="10" width="7" height="18" rx="3.5" fill="#6e9e6a"/><rect x="24" y="16" width="5" height="8" rx="2.5" fill="#6e9e6a"/>',
    "lights": '<path d="M2 8Q20 22 38 8" fill="none" stroke="#7b7488" stroke-width="1.5"/><g fill="#ffd56b"><circle cx="7" cy="14" r="3"/><circle cx="16" cy="18" r="3"/><circle cx="25" cy="18" r="3"/><circle cx="33" cy="14" r="3"/></g>',
    "bear": '<circle cx="20" cy="31" r="8" fill="#b98a5a"/><circle cx="20" cy="18" r="7" fill="#b98a5a"/><circle cx="14" cy="12" r="3" fill="#b98a5a"/><circle cx="26" cy="12" r="3" fill="#b98a5a"/><circle cx="17" cy="18" r="1" fill="#2a2230"/><circle cx="23" cy="18" r="1" fill="#2a2230"/>',
    "calendar": '<rect x="8" y="6" width="24" height="28" rx="2" fill="#eee7da"/><rect x="8" y="6" width="24" height="7" fill="#d9707a"/><g fill="#5f6478"><rect x="12" y="17" width="4" height="4"/><rect x="19" y="17" width="4" height="4"/><rect x="12" y="25" width="4" height="4"/></g>',
    "plant": '<path d="M13 29H27L25 39H15Z" fill="#b86a4a"/><path d="M20 30Q6 24 9 12Q20 16 20 30ZM20 30Q34 22 30 8Q18 14 20 30Z" fill="#6e9e6a"/>',
    "radio": '<rect x="4" y="18" width="32" height="20" rx="4" fill="#8f6b50"/><circle cx="13" cy="28" r="6" fill="#d8cbb4"/><path d="M23 24H32M23 29H32" stroke="#d8cbb4" stroke-width="2"/><path d="M28 18L36 6" stroke="#b9bfd0" stroke-width="1.5"/>',
    "teapot": '<ellipse cx="20" cy="29" rx="12" ry="9" fill="#7f9bbf"/><path d="M31 26L39 20L33 32Z" fill="#7f9bbf"/><path d="M9 24Q1 28 10 34" fill="none" stroke="#7f9bbf" stroke-width="3"/><circle cx="20" cy="19" r="2.5" fill="#d8cbb4"/>',
}

PETS = {
    "none": "",
    "cat": '<ellipse cx="20" cy="33" rx="10" ry="7" fill="#8d8698"/><circle cx="29" cy="25" r="6" fill="#8d8698"/><path d="M24 22L25 15L29 20ZM30 20L35 16L34 23Z" fill="#8d8698"/><path d="M11 33Q2 28 7 20" fill="none" stroke="#8d8698" stroke-width="3"/>',
    "dog": '<ellipse cx="18" cy="31" rx="11" ry="7" fill="#c89560"/><circle cx="29" cy="24" r="7" fill="#c89560"/><path d="M33 20L37 29L31 27Z" fill="#8a5f38"/><path d="M11 36V40M25 36V40M8 28L3 22" stroke="#c89560" stroke-width="3"/>',
    "fish": '<circle cx="20" cy="26" r="13" fill="#a8d3e6" opacity=".7"/><path d="M14 27Q20 20 27 27Q20 34 14 27ZM27 27L32 22V32Z" fill="#f08a4b"/>',
    "bird": '<path d="M8 38H32" stroke="#7a5a3f" stroke-width="3"/><ellipse cx="20" cy="28" rx="8" ry="9" fill="#e3c14f"/><path d="M27 24L34 27L27 29Z" fill="#c96f3f"/><circle cx="23" cy="24" r="1.2" fill="#2a2230"/>',
}

# Where the six chosen things go, and the upgrades' fixed spots.
SLOTS = ((8, 108), (52, 108), (96, 66), (168, 62), (232, 108), (272, 108))

SKY = {"sunny": ("#9fd0f0", "#ffe08a"), "soft": ("#c2c6e4", "#fff1c9"), "rain": ("#77809c", "#c3c8da"), "night": ("#27315c", "#f3f0d0"),
       "winter": ("#b9cbe0", "#fff6da")}


def thing(name, x, y, size=40):
    scale = size / 40.0
    return '<g transform="translate(%s %s) scale(%s)">%s</g>' % (x, y, round(scale, 3), THINGS[name])


# The snapping grid for rearranging the room: eight columns, five rows.
COLS, ROWS = 8, 5


def spot(col, row):
    return (4 + col * 40, 8 + row * 31)


def slot_cell(index):
    """The grid cell nearest to where the nth thing hangs or stands before anything is moved."""
    x, y = SLOTS[index]
    y = y - 2 if y < 100 else y - 6
    return (max(0, min(COLS - 1, round((x - 4) / 40.0))), max(0, min(ROWS - 1, round((y - 8) / 31.0))))


def room(look, name, placed, pet="none", sky="soft", mood=60, stars=0, owned=(), spots=None, notes=None):
    back, light = SKY[sky]
    spots = spots or {}
    out = ['<svg class="us-room" viewBox="0 0 320 170" role="%s" aria-label="%s">'
           % ("group" if notes is not None else "img", escape(room_words(name, placed, pet, sky))),
           '<rect width="320" height="170" class="us-wall"/><rect y="138" width="320" height="32" class="us-floor"/>',
           '<rect x="122" y="14" width="56" height="50" rx="4" fill="%s" class="us-frame"/>' % back]
    if sky == "rain":
        out.append('<g stroke="%s" stroke-width="1.5">' % light + "".join(
            '<path d="M%d %dl-4 9"/>' % (x, y) for x, y in ((136, 20), (152, 30), (168, 22), (142, 44), (164, 46))) + "</g>")
    else:
        out.append('<circle cx="162" cy="30" r="9" fill="%s"/>' % light)
    out.append('<path d="M150 14V64M122 39H178" class="us-frame" fill="none"/>')
    if "curtains" in owned:
        out.append(thing("curtains", 112, 8, 76))
    for index, (slot, item) in enumerate(zip(SLOTS, placed)):
        x, y = slot[0], slot[1] - 2 if slot[1] < 100 else slot[1] - 6
        col, row = slot_cell(index)
        if item in spots:
            col, row = spots[item]
            x, y = spot(col, row)
        if notes is None:
            out.append(thing(item, x, y, 36))
            continue
        out.append('<g class="us-thing" tabindex="0" data-item="%s" data-col="%d" data-row="%d" data-x="%d" data-y="%d" '
                   'data-note="%s" role="button" aria-label="%s">%s<rect x="%d" y="%d" width="36" height="36" class="us-thing-hit"/></g>'
                   % (item, col, row, x, y, escape(notes.get(item, "")), escape(ITEM_NAMES[item] + ". Arrow keys move it."),
                      thing(item, x, y, 36), x, y))
    out.append('<g transform="translate(128 74) scale(1)">%s</g>' % face_bits(look, mood))
    if pet in PETS and PETS[pet]:
        out.append('<g transform="translate(196 122)">%s</g>' % PETS[pet])
    for i in range(stars):
        out.append('<text x="%d" y="28" class="us-star">\u2605</text>' % (16 + i * 22))
    out.append("</svg>")
    return "".join(out)


ITEM_NAMES = {"curtains": "blackout curtains", "lamp": "sunrise lamp", "mattress": "a better mattress", "kettle": "a kettle",
              "desklamp": "a desk lamp", "bookshelf": "a bookshelf", "dogbed": "a dog in a dog bed", "record": "a record player",
              "blanket": "a soft blanket", "mug": "a favourite mug", "photo": "a photo", "cactus": "a small cactus", "lights": "fairy lights",
              "bear": "an old teddy bear", "calendar": "a wall calendar", "plant": "a leafy plant", "radio": "a radio", "teapot": "a teapot"}

SKY_WORDS = {"sunny": "bright sky", "soft": "soft sky", "rain": "rain outside", "night": "night outside", "winter": "pale winter light"}


def room_words(name, placed, pet, sky):
    things = ", ".join(ITEM_NAMES[i] for i in placed) or "a bare corner waiting for things"
    extra = "" if pet == "none" else " A %s keeps them company." % pet
    return "%s at home with %s, and %s in the window.%s" % (name, things, SKY_WORDS[sky], extra)
