"""Harbour views drawn as SVG from the live settlement: Lighthouse Night (R4-PI-1) and the cross-section (R4-PI-15)."""

import tide_runstate as runstate
from tide_almanac import planner_plan, project_plan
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
    marks = " ".join(name for name, on in (("coastline-grid--night", hget(state, "night")), ("coastline-grid--chart", hget(state, "chart"))) if on)
    grid.className = " ".join(part for part in (grid.className, marks) if part)
    for row in fogged_rows(state):
        for col in range(COASTLINE_COLS):
            tile = document.getElementById(f"coastline-tile-{row}-{col}")
            if tile is not None:
                tile.className += " coastline-fog"
                tile.title = f"Row {row + 1}: hidden by sea fog."


DECORATORS.append(decorate_coast)


# ---- R4-PI-19 harbour watch: the saved plan as a slow sunrise to sunset --------
_watch = {"on": False, "run": 0}
WATCH_SECONDS_PER_STEP = 6


def lapse_points():
    """The Season Planner's staged plan run on a copy of the town (nothing is spent)."""
    return project_plan(planner_plan, runstate.planner_length)


def lapse_line(point):
    start = "Now" if point["step"] == 0 else f"Planned season {point['step']}"
    return (f"{start}: {point['rows_dry']} rows dry, fishing yield {point['fish_yield'] * 100:.0f}%, "
            f"acidity {point['acidity']:.1f}, funds {point['funds']:.0f}.")


def watch_body(state):
    start = button("lapse", "toggle", "Stop watching" if _watch["on"] else "Watch the day", pressed=_watch["on"])
    empty = not any(any(season.values()) for season in planner_plan[: runstate.planner_length])
    hint = note("Your Season Planner plan is empty, so this shows the town just waiting.") if empty else ""
    if not _watch["on"]:
        return note("Stages a plan in the Season Planner, then watch it unfold slowly here. Nothing is spent.") + f'<div class="hb-row">{start}</div>' + hint
    points = lapse_points()
    total = len(points) * WATCH_SECONDS_PER_STEP
    lines = "".join(f'<li style="animation-delay:{i * WATCH_SECONDS_PER_STEP}s">{lapse_line(p)}</li>' for i, p in enumerate(points))
    rise = "".join(
        f'<span class="lapse-water" style="height:{max(6, 100 - p["rows_dry"] * 14)}%;animation-delay:{i * WATCH_SECONDS_PER_STEP}s"></span>'
        for i, p in enumerate(points))
    return (f'<div class="lapse-sky lapse-run-{_watch["run"] % 2}" style="animation-duration:{total}s" aria-hidden="true">'
            f'<span class="lapse-sun" style="animation-duration:{total}s"></span>{rise}</div>'
            f'<ol class="lapse-lines" aria-live="polite">{lines}</ol><div class="hb-row">{start}</div>' + hint)


def watch_act(state, name, arg):
    _watch["on"] = not _watch["on"]
    _watch["run"] += 1
    return "Watching the planned day." if _watch["on"] else "Stopped watching."


section("lapse", "views", "Harbour watch", "Your planned seasons pass from sunrise to sunset. Calm, and nothing to do.", watch_body, watch_act)


# ---- R4-PI-20 hand-drawn nautical chart look -----------------------------------
field("chart", False, c_bool)


def compass_rose_svg():
    points = "".join(
        f'<polygon points="50,{8 if a % 90 == 0 else 22} 56,44 50,50 44,44" transform="rotate({a} 50 50)" fill="{"#3b2f1e" if a % 90 == 0 else "#8a7657"}"/>'
        for a in range(0, 360, 45))
    letters = "".join(f'<text x="{x}" y="{y}" font-size="11" text-anchor="middle" fill="currentColor">{t}</text>'
                      for t, x, y in (("N", 50, 8), ("E", 96, 54), ("S", 50, 100), ("W", 5, 54)))
    return f'<svg viewBox="0 0 100 102" class="compass-rose" role="img" aria-label="A compass rose">{points}{letters}</svg>'


def chart_body(state):
    on = hget(state, "chart")
    return (compass_rose_svg() + note("Draws the coast like an old sea chart: ink, paper and hatched water. The same information, a different hand.")
            + f'<div class="hb-row">{button("chart", "toggle", "Chart look: on" if on else "Chart look: off", pressed=on)}</div>')


def chart_act(state, name, arg):
    hset(state, "chart", not hget(state, "chart"))
    return "Chart look on." if hget(state, "chart") else "Chart look off."


section("chart", "views", "Nautical chart", "A hand-drawn chart look for the coastline, with a compass rose.", chart_body, chart_act)
