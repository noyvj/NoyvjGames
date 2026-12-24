"""The farm layout sandbox (L-11): place the decor bought in the Farm shop on any free square around a small picture of
your farm, and a farm card to screenshot or save as a picture. Cosmetic only: it reads the farm and changes no plot,
score or schedule. Placed decor is saved; buying a piece lets you place it as often as you like.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from html import escape

from js import document

from champ_extras import register_extra, ui_button, ui_text
from champ_model import state
from champ_rules import STAGE_ORDER, STAGE_SEED
from champ_watering import DECOR, DECOR_IDS, decor_info, decor_owned


GRID_COLS = 7
GRID_ROWS = 8
FIELD_COLS = range(1, 6)   # the farm itself fills columns 1-5 and rows 2-5; decor goes around it
FIELD_ROWS = range(2, 6)
STAGE_FILL = {"seed": "#8a6a4a", "sprout": "#9bbf6a", "budding": "#6faa4f", "blooming": "#d98fb0", "automated": "#e3b341"}
STAGE_WORD = {"seed": "not yet planted", "sprout": "sprouting", "budding": "budding", "blooming": "blooming",
              "automated": "automated"}
farm_layout = {}                     # "row,col" -> decor id (changed in place; saved)
editor = {"tool": "", "card": False, "message": ""}


def free_cells():
    return [(r, c) for r in range(GRID_ROWS) for c in range(GRID_COLS) if not (r in FIELD_ROWS and c in FIELD_COLS)]


FREE_KEYS = frozenset(f"{r},{c}" for r, c in free_cells())


def owned_decor():
    return [d for d in DECOR if d[0] in decor_owned]


def place(row, col):
    """Use the chosen tool on a square: put the chosen piece down, or clear the square with the remove tool."""
    key = f"{row},{col}"
    if key not in FREE_KEYS:
        return False
    tool = editor["tool"]
    if tool and tool in decor_owned:
        farm_layout[key] = tool
        return True
    if not tool and key in farm_layout:
        del farm_layout[key]
        return True
    editor["message"] = "Choose a piece first, or Remove."
    return False


def pick_tool(decor_id):
    if not decor_id or decor_id in decor_owned:
        editor["tool"] = decor_id
        editor["message"] = ""


def clear_layout():
    farm_layout.clear()


def week_stages():
    """For each week, how many of its plots stand at each growth stage."""
    weeks = []
    for row in state.rows:
        counts = dict.fromkeys(STAGE_ORDER, 0)
        for plot in state.row_plots(row.sequence):
            counts[plot.stage] += 1
        weeks.append([counts[stage] for stage in STAGE_ORDER])
    return weeks


def leading_stage(counts):
    """The stage most of a week's planted plots are at; 'seed' while nothing is planted."""
    planted = list(zip(STAGE_ORDER, counts))[1:]
    stage, number = max(planted, key=lambda pair: pair[1])
    return stage if number else STAGE_SEED


def farm_card_svg(day=None, weeks=None, layout=None, title="Le Champ de Mots"):
    """The farm card: a self-contained picture (no outside fonts or files) of a layout and a few numbers. With no
    arguments it draws your own farm; a visit passes another farm's numbers (already checked)."""
    day = state.current_day if day is None else day
    weeks = week_stages() if weeks is None else weeks
    layout = farm_layout if layout is None else layout
    cell, pad, top = 48, 16, 56
    width, height = GRID_COLS * cell + pad * 2, top + GRID_ROWS * cell + 62
    automated = sum(counts[-1] for counts in weeks)
    planted = sum(sum(counts[1:]) for counts in weeks)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-label="Farm card: day {day + 1}, {planted} plots planted, {automated} automated, '
        f'{len(layout)} pieces of decor" font-family="sans-serif">',
        f'<rect width="{width}" height="{height}" rx="12" fill="#f6f1de"/>',
        f'<text x="{pad}" y="34" font-size="22" font-weight="bold" fill="#2f4a1c">{escape(title)}</text>',
        f'<text x="{width - pad}" y="34" font-size="14" text-anchor="end" fill="#3b2a14">Day {day + 1}</text>',
        f'<rect x="{pad}" y="{top}" width="{GRID_COLS * cell}" height="{GRID_ROWS * cell}" rx="8" fill="#cfe3b0"/>',
    ]
    field_w, field_h = len(FIELD_COLS) * cell, len(FIELD_ROWS) * cell
    fx, fy = pad + FIELD_COLS[0] * cell, top + FIELD_ROWS[0] * cell
    parts.append(f'<rect x="{fx}" y="{fy}" width="{field_w}" height="{field_h}" rx="6" fill="#b98f64"/>')
    per_row = 6
    tile_w, tile_h = (field_w - 8) / per_row, (field_h - 8) / 4
    for index, counts in enumerate(weeks):
        x, y = fx + 4 + (index % per_row) * tile_w, fy + 4 + (index // per_row) * tile_h
        fill = STAGE_FILL[leading_stage(counts)]
        parts.append(f'<rect x="{x + 1:.1f}" y="{y + 1:.1f}" width="{tile_w - 2:.1f}" height="{tile_h - 2:.1f}" rx="4" fill="{fill}"/>')
        parts.append(f'<text x="{x + tile_w / 2:.1f}" y="{y + tile_h / 2 + 4:.1f}" font-size="11" text-anchor="middle" '
                     f'fill="#1d1208">{index + 1}</text>')
    for key, decor_id in sorted(layout.items()):
        row, col = (int(n) for n in key.split(","))
        parts.append(f'<text x="{pad + col * cell + cell / 2:.0f}" y="{top + row * cell + cell / 2 + 10:.0f}" font-size="28" '
                     f'text-anchor="middle">{decor_info(decor_id)[3]}</text>')
    parts.append(f'<text x="{pad}" y="{height - 34}" font-size="14" fill="#3b2a14">{planted} plots planted, {automated} automated</text>')
    parts.append(f'<text x="{pad}" y="{height - 14}" font-size="12" fill="#3b2a14">The numbered squares are the course weeks.</text>')
    parts.append("</svg>")
    return "".join(parts)


def download_card():
    try:
        from js import window  # noqa: PLC0415 -- Pyodide-only
    except ImportError:
        return False
    hook = getattr(window, "championSvgImage", None)
    if hook is None:
        return False
    hook(farm_card_svg(), "le-champ-de-mots-farm.png")
    return True


def _cell_button(row, col):
    decor_id = farm_layout.get(f"{row},{col}")
    name = decor_info(decor_id)[1] if decor_id else "empty"
    button = ui_button(decor_info(decor_id)[3] if decor_id else "", lambda r=row, c=col: place(r, c), f"layout-cell-{row}-{col}",
                       "layout-cell")
    button.setAttribute("aria-label", f"Row {row + 1}, column {col + 1}: {escape(name, quote=False)}")
    button.setAttribute("data-touch-exempt", "true")
    button.style.gridRow = str(row + 1)
    button.style.gridColumn = str(col + 1)
    return button


def _draw_field():
    field = document.createElement("div")
    field.className = "layout-farm"
    field.style.gridRow = f"{FIELD_ROWS[0] + 1} / {FIELD_ROWS[-1] + 2}"
    field.style.gridColumn = f"{FIELD_COLS[0] + 1} / {FIELD_COLS[-1] + 2}"
    field.setAttribute("role", "img")
    weeks = week_stages()
    field.setAttribute("aria-label", "Your farm, week by week: " + "; ".join(
        f"week {i + 1} {STAGE_WORD[leading_stage(c)]}" for i, c in enumerate(weeks)))
    for index, counts in enumerate(weeks):
        stage = leading_stage(counts)
        tile = ui_text("span", str(index + 1), f"layout-week layout-week--{stage}")
        tile.title = f"Week {index + 1}: {STAGE_WORD[stage]}"
        field.appendChild(tile)
    return field


def _render_body(body):
    body.appendChild(ui_text(
        "p", "Make the farm yours. Buy decor in the Farm shop with watering coins, choose a piece, then press any square "
        "around the farm. One purchase can be placed as often as you like. It is only for looking at.", "practice-note"))
    pieces = owned_decor()
    if not pieces:
        body.appendChild(ui_text("p", f"You have no decor yet ({len(DECOR)} pieces wait in the Farm shop).", "status-line"))
    else:
        tools = document.createElement("div")
        tools.className = "layout-tools"
        for decor_id, name, _price, icon in pieces:
            button = ui_button(f"{icon} {name}", lambda d=decor_id: pick_tool(d), f"layout-tool-{decor_id}-button")
            button.setAttribute("aria-pressed", "true" if editor["tool"] == decor_id else "false")
            tools.appendChild(button)
        remove = ui_button("Remove", lambda: pick_tool(""), "layout-tool-remove-button")
        remove.setAttribute("aria-pressed", "false" if editor["tool"] else "true")
        tools.appendChild(remove)
        body.appendChild(tools)
    body.appendChild(ui_text("p", f"Decor collected: {len(pieces)} of {len(DECOR)}. Placed: {len(farm_layout)}.",
                             "dashboard-practice-row"))
    if editor["message"]:
        body.appendChild(ui_text("p", editor["message"], "status-line"))
    grid = document.createElement("div")
    grid.className = "layout-grid"
    grid.appendChild(_draw_field())
    for row, col in free_cells():
        grid.appendChild(_cell_button(row, col))
    body.appendChild(grid)
    if farm_layout:
        body.appendChild(ui_button("Clear the layout", clear_layout, "layout-clear-button"))
    toggle = ui_button("Hide farm card" if editor["card"] else "Show farm card",
                       lambda: editor.update(card=not editor["card"]), "layout-card-button")
    body.appendChild(toggle)
    if editor["card"]:
        card = document.createElement("div")
        card.className = "layout-card"
        card.id = "layout-card"
        card.innerHTML = farm_card_svg()
        body.appendChild(card)
        body.appendChild(ui_button("Save as a picture", download_card, "layout-download-button"))


# --- save -----------------------------------------------------------------


def load_layout(raw):
    farm_layout.clear()
    editor.update({"tool": "", "card": False, "message": ""})
    if not isinstance(raw, dict):
        return
    for key, decor_id in raw.items():
        if key in FREE_KEYS and isinstance(decor_id, str) and decor_id in DECOR_IDS and decor_id in decor_owned:
            farm_layout[key] = decor_id


register_extra("layout", "Farm layout", "🪴", _render_body, growth_note="")  # decoration, not practice
