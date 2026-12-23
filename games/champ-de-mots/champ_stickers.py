"""'My stickers' (L-13): every memory sticker the player has written, with the word it belongs to, and a way to remove one.
Writing happens in the practice panel after a missed answer (champ_mnemonic.py); the phrasebook also shows each sticker.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_extras import register_extra, ui_button, ui_text
from champ_mnemonic import remove_sticker, stickers
from champ_model import state
from champ_phrasebook import phrasebook_entry_text


def sticker_rows():
    """(plot_id, the word and its meaning, the sticker text), in farm order."""
    order = {plot.plot_id: index for index, plot in enumerate(state.plots)}
    return [
        (plot_id, phrasebook_entry_text(state.plots_by_id[plot_id]), text)
        for plot_id, text in sorted(stickers.items(), key=lambda pair: order.get(pair[0], 0))
    ]


def _render_body(body):
    body.appendChild(ui_text(
        "p",
        "Your own memory hooks. After a missed answer the practice panel offers a sticker for that plot (with a starter "
        "built from the word in pieces); it shows up here and in your phrasebook. Stickers never change a plot's schedule.",
        "practice-note",
    ))
    rows = sticker_rows()
    if not rows:
        body.appendChild(ui_text("p", "No stickers yet. Miss a word once and the practice panel will offer to write one.", "row-blurb"))
        return
    body.appendChild(ui_text("p", f"Stickers written: {len(rows)}.", "dashboard-practice-row"))
    for plot_id, word, text in rows:
        row = ui_text("div", "", "phrasebook-row")
        row.appendChild(ui_text("span", f"{word}: {text}", "phrasebook-text"))
        remove = ui_button("Remove", lambda pid=plot_id: remove_sticker(pid), f"stickers-remove-{plot_id}-button",
                           "secondary phrasebook-remove")
        remove.setAttribute("aria-label", f"Remove the sticker for {word}")
        row.appendChild(remove)
        body.appendChild(row)


register_extra("stickers", "My stickers", "🏷️", _render_body)
