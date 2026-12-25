"""Made for you: collections. R4-PN-2, the greenhouse: every Automated plot is a small low-poly potted plant on a shelf,
one shelf per course week. It only reads the farm, so nothing is saved and a plant is never lost (a stage never goes down).
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import zlib

from champ_extras import ui_button, ui_text
from champ_mine import plot_english, plot_french, register_tool
from champ_model import state
from champ_rules import STAGE_AUTOMATED


LEAF = (("#3f8f55", "#2c6a3f"), ("#5aa06a", "#3c7a4a"), ("#2f7d73", "#205a53"), ("#7b9a3e", "#57702a"))
BLOOM = (("#e8798a", "#b9485f"), ("#e8c34a", "#b08a1c"), ("#9a86e0", "#6a55b0"), ("#e99a52", "#b56a25"))
POT = (("#b5653d", "#8a4526"), ("#6d7f99", "#4c5a70"), ("#8d6a9a", "#664a72"))
SHAPES = ("succulent", "pine", "tulip", "broadleaf")
greenhouse = {"shelf": 0, "plant": None}


def _poly(points, fill):
    return f'<polygon points="{points}" fill="{fill}"/>'


def plant_look(plot_id):
    """(shape, leaf, bloom, pot) picked by the plot's id, so a plant looks the same on every visit."""
    seed = zlib.crc32(plot_id.encode("utf-8"))
    return SHAPES[seed % 4], LEAF[(seed >> 3) % len(LEAF)], BLOOM[(seed >> 7) % len(BLOOM)], POT[(seed >> 11) % len(POT)]


def plant_svg(plot_id):
    shape, leaf, bloom, pot = plant_look(plot_id)
    light, dark = leaf
    if shape == "succulent":
        parts = [_poly("20,40 8,28 16,30", dark), _poly("20,40 32,28 24,30", light), _poly("20,40 13,20 21,28", light),
                 _poly("20,40 27,20 19,28", dark), _poly("20,40 18,14 25,27", bloom[0]), _poly("20,40 18,14 16,29", bloom[1])]
    elif shape == "pine":
        parts = [_poly("20,6 12,20 20,20", light), _poly("20,6 28,20 20,20", dark), _poly("20,14 8,31 20,31", light),
                 _poly("20,14 32,31 20,31", dark), _poly("18,31 22,31 22,40 18,40", "#7a5230")]
    elif shape == "tulip":
        parts = [_poly("19,20 21,20 21,40 19,40", dark), _poly("19,36 7,24 15,26", light), _poly("21,36 33,24 25,26", dark),
                 _poly("12,9 20,14 20,24 13,20", bloom[0]), _poly("28,9 20,14 20,24 27,20", bloom[1]),
                 _poly("20,5 16,14 24,14", bloom[0])]
    else:
        parts = [_poly("19,22 21,22 21,40 19,40", dark), _poly("20,24 6,18 12,9 20,16", light),
                 _poly("20,24 34,18 28,9 20,16", dark), _poly("20,32 8,32 13,24", dark), _poly("20,32 32,32 27,24", light),
                 _poly("20,16 15,7 20,2 25,7", bloom[0])]
    parts += [_poly("10,40 30,40 30,44 10,44", pot[0]), _poly("12,44 20,44 20,58 15,58", pot[0]),
              _poly("20,44 28,44 25,58 20,58", pot[1])]
    return ('<svg viewBox="0 0 40 60" width="40" height="60" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">'
            + "".join(parts) + "</svg>")


def shelves():
    """[(row, [its Automated plots])] for the weeks that have at least one."""
    found = []
    for row in state.rows:
        plots = [p for p in state.row_plots(row.sequence) if p.stage == STAGE_AUTOMATED]
        if plots:
            found.append((row, plots))
    return found


def _step(by, count):
    greenhouse.update({"shelf": (greenhouse["shelf"] + by) % count, "plant": None})


def _pick(plot_id):
    greenhouse["plant"] = plot_id


def _render_greenhouse(body):
    found = shelves()
    total = sum(len(plots) for _row, plots in found)
    body.appendChild(ui_text("p", f"Plants on the shelves: {total} of {len(state.plots)}.", "status-line"))
    if not found:
        body.appendChild(ui_text("p", "The greenhouse is dark and quiet. A plot moves in when it reaches Automated, which "
                                 "takes correct answers spread over a couple of weeks of farm days.", "row-blurb"))
        return
    index = greenhouse["shelf"] % len(found)
    row, plots = found[index]
    room = ui_text("div", "", "mine-greenhouse")
    room.appendChild(ui_text("p", f"Shelf {index + 1} of {len(found)}: week {row.sequence}, {row.chapter_label}",
                             "mine-shelf-title"))
    shelf = ui_text("div", "", "mine-shelf")
    for plot in plots:
        button = ui_button("", lambda pid=plot.plot_id: _pick(pid), f"greenhouse-plant-{plot.plot_id}", "mine-plant")
        button.innerHTML = plant_svg(plot.plot_id)
        button.setAttribute("aria-label", f"{plot_french(plot)}: {plot_english(plot)}")
        button.title = plot_french(plot)
        shelf.appendChild(button)
    room.appendChild(shelf)
    picked = state.plots_by_id.get(greenhouse["plant"])
    if picked is not None and picked in plots:
        line = ui_text("p", f"{plot_french(picked)}: {plot_english(picked)}", "mine-plant-tag")
        line.id = "greenhouse-tag"
        line.setAttribute("role", "status")
        room.appendChild(line)
    body.appendChild(room)
    if len(found) > 1:
        body.appendChild(ui_button("← Previous shelf", lambda: _step(-1, len(found)), "greenhouse-previous-button"))
        body.appendChild(ui_button("Next shelf →", lambda: _step(1, len(found)), "greenhouse-next-button"))


register_tool("greenhouse", "Greenhouse", "🪴", "Collections", _render_greenhouse,
              note="Every Automated plot grows here as a potted plant. Tap a plant to read its word.",
              on_open=lambda: greenhouse.update({"plant": None}))
