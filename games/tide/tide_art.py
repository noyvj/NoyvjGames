"""Harbour views drawn as SVG from the live settlement: Lighthouse Night (R4-PI-1) and the cross-section (R4-PI-15)."""

from tide_harbour import DECORATORS
from tide_rules import COASTLINE_COLS, COASTLINE_ROWS
from tide_keep import button, c_bool, field, hget, hset, note, section

field("night", False, c_bool)


def water_blue(acidity):
    """The night water turns a stranger, brighter blue as acid builds: a plain mix of two colours."""
    mix = max(0.0, min(1.0, acidity / 30.0))
    calm, strange = (14, 36, 68), (28, 190, 255)
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * mix) for a, b in zip(calm, strange))


def night_words(acidity):
    if acidity < 5:
        return "The water is an ordinary deep navy."
    if acidity < 15:
        return "The water has taken a faint, odd blue glow."
    return "The water glows a cold, unnatural blue. Something has changed down there."


def night_svg(state):
    glow = water_blue(state.acidity)
    sea = 96 - min(34, state.sea_level * 0.45)  # the waterline climbs as the sea rises
    stars = "".join(f'<circle cx="{x}" cy="{y}" r="1" fill="#cfd8ff"/>' for x, y in
                    ((18, 14), (52, 30), (88, 9), (131, 22), (176, 12), (214, 34), (247, 8), (292, 26)))
    houses = "".join(
        f'<polygon points="{x},{sea - 2} {x},{sea - 16} {x + 9},{sea - 24} {x + 18},{sea - 16} {x + 18},{sea - 2}" fill="#1a2238"/>'
        f'<rect x="{x + 6}" y="{sea - 12}" width="6" height="6" fill="#ffd27a"/>'
        for x in (26, 52, 82))
    return (
        f'<svg viewBox="0 0 320 170" class="night-scene" role="img" aria-label="A dark low-poly harbour at night. {night_words(state.acidity)}">'
        '<rect width="320" height="170" fill="#070b16"/>' + stars +
        '<polygon class="night-beam" points="256,48 20,10 20,62" fill="#fff3c4" fill-opacity="0.16"/>'
        '<polygon points="200,100 232,72 262,84 320,66 320,120 200,120" fill="#121a2b"/>'
        '<polygon points="232,72 262,84 250,120 215,120" fill="#18223a"/>'
        '<polygon points="248,82 252,44 262,44 266,82" fill="#d8dbe6"/><polygon points="248,70 266,66 266,74 248,78" fill="#8b3b3b"/>'
        '<polygon points="249,44 257,36 265,44" fill="#3a4766"/><circle cx="257" cy="48" r="4" fill="#fff3c4"/>'
        '<polygon points="0,104 40,88 96,98 150,110 0,120" fill="#0f1728"/>' + houses +
        f'<polygon points="0,{sea} 70,{sea - 3} 140,{sea + 2} 230,{sea - 2} 320,{sea + 1} 320,170 0,170" fill="{glow}" fill-opacity="0.82"/>'
        f'<polygon points="30,{sea + 24} 90,{sea + 18} 70,{sea + 40}" fill="#ffffff" fill-opacity="0.06"/>'
        f'<polygon points="180,{sea + 30} 250,{sea + 22} 225,{sea + 52}" fill="#ffffff" fill-opacity="0.05"/>'
        "</svg>")


def night_body(state):
    on = hget(state, "night")
    return (night_svg(state) + note(night_words(state.acidity))
            + f'<div class="hb-row">{button("night", "toggle", "Night coastline: on" if on else "Night coastline: off", pressed=on)}</div>')


def night_act(state, name, arg):
    hset(state, "night", not hget(state, "night"))
    return "Night coastline on." if hget(state, "night") else "Night coastline off."


section("night", "views", "Lighthouse Night", "The harbour after dark, with the lighthouse turning. The water shows what the acid is doing.", night_body, night_act)


# ---- R4-PI-6 sea fog ----------------------------------------------------------
BUOYS_PER_ROW = 3
field("fog", False, c_bool)


def fogged_rows(state):
    """Seaward rows still hidden: one row clears for every BUOYS_PER_ROW buoys; a protected lighthouse clears all."""
    if not hget(state, "fog") or state.heritage.get("lighthouse") == "protected":
        return []
    lifted = len(state.harbour.get("buoys", [])) // BUOYS_PER_ROW
    return list(range(2 + lifted, COASTLINE_ROWS))


def fog_body(state):
    on = hget(state, "fog")
    hidden = fogged_rows(state)
    if not on:
        status = "Fog is off."
    elif hidden:
        status = (f"Rows {hidden[0] + 1} to {hidden[-1] + 1} are hidden. A row clears for every {BUOYS_PER_ROW} buoys, "
                  "and a protected lighthouse clears the lot.")
    else:
        status = "The fog has lifted."
    return (note(status) + note("Fog only hides the picture. The sea rises the same either way.")
            + f'<div class="hb-row">{button("fog", "toggle", "Sea fog: on" if on else "Sea fog: off", pressed=on)}</div>')


def fog_act(state, name, arg):
    hset(state, "fog", not hget(state, "fog"))
    return "Sea fog on." if hget(state, "fog") else "Sea fog off."


section("fog", "views", "Sea fog", "Foggy water hides the distant rows until buoys or the lighthouse reveal them.", fog_body, fog_act)


def decorate_coast(state):
    """Marks the coastline scene for the night look (and, later, fog and the chart look)."""
    from js import document  # noqa: PLC0415
    grid = document.getElementById("coastline-grid")
    if grid is None:
        return
    marks = "coastline-grid--night" if hget(state, "night") else ""
    grid.className = " ".join(part for part in (grid.className, marks) if part)
    for row in fogged_rows(state):
        for col in range(COASTLINE_COLS):
            tile = document.getElementById(f"coastline-tile-{row}-{col}")
            if tile is not None:
                tile.className += " coastline-fog"
                tile.title = f"Row {row + 1}: hidden by sea fog."


DECORATORS.append(decorate_coast)
