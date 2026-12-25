"""Made for you: collections. R4-PN-2, the greenhouse: every Automated plot is a small low-poly potted plant on a shelf,
one shelf per course week (it only reads the farm, so a plant is never lost). R4-PN-12, jars of beaten words: a word that
once became stubborn and is later got right three days running goes into a jar. R4-PN-25, rule cards: each grammar topic
hands over a one-card rule once you reach its week.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import zlib

from champ_extras import ui_button, ui_text
from champ_leech import LEECH_THRESHOLD, leech_plots
from champ_mine import STRIP, known_plots, plot_english, plot_french, register_tool, show_tool, strip_button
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


def _pick_plant(plot_id):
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
        button = ui_button("", lambda pid=plot.plot_id: _pick_plant(pid), f"greenhouse-plant-{plot.plot_id}", "mine-plant")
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


# --- R4-PN-12: jars of beaten words -----------------------------------------

JAR_STREAK = 3
jars = {"stubborn": [], "jarred": []}  # plot ids, changed in place


def watch_stubborn(plot_id, correct):
    """state.on_review_listeners: remember words that turn stubborn, and jar them once they are beaten."""
    plot = state.plots_by_id[plot_id]
    if not correct:
        if plot.fail_run >= LEECH_THRESHOLD and plot_id not in jars["stubborn"]:
            jars["stubborn"].append(plot_id)
    elif plot_id in jars["stubborn"] and plot.correct_streak >= JAR_STREAK and plot_id not in jars["jarred"]:
        jars["jarred"].append(plot_id)


def _note_present_stubborn():
    for plot in leech_plots():
        if plot.plot_id not in jars["stubborn"]:
            jars["stubborn"].append(plot.plot_id)


def jar_svg():
    return ('<svg viewBox="0 0 30 36" width="30" height="36" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">'
            '<rect x="7" y="2" width="16" height="6" rx="2" fill="#b98a4a"/>'
            '<path d="M6 9 H24 L26 14 V32 Q26 35 23 35 H7 Q4 35 4 32 V14 Z" fill="rgba(160,215,235,0.35)" stroke="#8fc3d6" stroke-width="1.5"/>'
            '<circle cx="11" cy="27" r="4" fill="#e8c34a"/><circle cx="19" cy="29" r="4" fill="#e8798a"/>'
            '<circle cx="16" cy="21" r="4" fill="#5aa06a"/></svg>')


def _render_jars(body):
    _note_present_stubborn()
    waiting = [i for i in jars["stubborn"] if i not in jars["jarred"]]
    body.appendChild(ui_text("p", f"Jars on the shelf: {len(jars['jarred'])}. Stubborn words still to beat: {len(waiting)}.",
                             "status-line"))
    if not jars["jarred"]:
        body.appendChild(ui_text("p", "The shelf is empty for now. A jar appears when a word that was once stubborn (four "
                                 f"misses in a row) is later right {JAR_STREAK} farm days running.", "row-blurb"))
    shelf = ui_text("div", "", "mine-jars")
    shelf.setAttribute("role", "list")
    for plot_id in jars["jarred"]:
        plot = state.plots_by_id[plot_id]
        jar = ui_text("div", "", "mine-jar")
        jar.setAttribute("role", "listitem")
        art = ui_text("span", "")
        art.innerHTML = jar_svg()
        jar.appendChild(art)
        jar.appendChild(ui_text("p", f"{plot_french(plot)}: {plot_english(plot)}"))
        shelf.appendChild(jar)
    body.appendChild(shelf)


def _save_jars():
    return {key: list(ids) for key, ids in jars.items()} if jars["stubborn"] else None


def _load_jars(raw):
    raw = raw if isinstance(raw, dict) else {}
    jars["stubborn"][:] = known_plots(raw.get("stubborn"))
    jars["jarred"][:] = [i for i in known_plots(raw.get("jarred")) if i in jars["stubborn"]]


state.on_review_listeners.append(watch_stubborn)
register_tool("jars", "Jars of beaten words", "🫙", "Collections", _render_jars,
              note="Your hardest wins, one jar each. Nothing ever leaves a jar.", save=_save_jars, load=_load_jars)


# --- R4-PN-25: handed rule cards --------------------------------------------

CARD_EXAMPLES = 2
cards = {"seen": [], "open": None}  # grammar plot ids already taken; the card being read


def handed_cards():
    """The grammar plots of every week you have reached (week 1 and any week with a planted plot), in course order.
    Every row of the farm is open from the start, so "reaching" a week means planting something in it."""
    reached = {p.sequence for p in state.plots if p.last_reviewed is not None} | {state.plots[0].sequence}
    return [p for p in state.plots if p.is_grammar_rule and p.sequence in reached]


def new_cards():
    return [p for p in handed_cards() if p.plot_id not in cards["seen"]]


def take_card(plot_id):
    if plot_id not in cards["seen"]:
        cards["seen"].append(plot_id)
    cards["open"] = plot_id


def take_all_cards():
    for plot in new_cards():
        cards["seen"].append(plot.plot_id)


def _open_card(plot_id):
    take_card(plot_id)
    show_tool("cards")


def _strip_card(strip):
    waiting = new_cards()
    if not waiting:
        return False
    card = waiting[0]
    box = ui_text("div", "", "mine-handed")
    box.id = "mine-handed"
    box.appendChild(ui_text("p", f"🃏 A rule card for you: {card.topic_title}"))
    strip_button(box, "Read it", lambda: _open_card(card.plot_id), "card-read-button")
    if len(waiting) > 1:
        strip_button(box, f"Put all {len(waiting)} in my deck", take_all_cards, "card-all-button")
    else:
        strip_button(box, "Put it in my deck", take_all_cards, "card-all-button")
    strip.appendChild(box)
    return True


def _render_cards(body):
    found = handed_cards()
    body.appendChild(ui_text("p", f"Cards handed to you: {len(found)} of {sum(p.is_grammar_rule for p in state.plots)}.",
                             "status-line"))
    for plot in reversed(found):
        opened = cards["open"] == plot.plot_id
        button = ui_button(f"{'▾' if opened else '▸'} {plot.topic_title}",
                           lambda i=plot.plot_id, o=opened: _toggle_card(i, o), f"card-{plot.plot_id}-button")
        button.setAttribute("aria-expanded", "true" if opened else "false")
        body.appendChild(button)
        if not opened:
            continue
        card = ui_text("div", "", "mine-card")
        card.id = "mine-card"
        card.appendChild(ui_text("p", plot.rule or "No written rule here: the examples are the pattern.", "mine-answer"))
        for item in plot.items[:CARD_EXAMPLES]:
            example = ui_text("p", f"{item['fr']}: {item['en']}")
            card.appendChild(example)
        body.appendChild(card)


def _toggle_card(plot_id, opened):
    if opened:
        cards["open"] = None
    else:
        take_card(plot_id)


def _save_cards():
    return list(cards["seen"]) if cards["seen"] else None


def _load_cards(raw):
    cards.update({"seen": known_plots(raw), "open": None})


STRIP.append(_strip_card)
register_tool("cards", "Rule cards", "🃏", "Collections", _render_cards,
              note="One card for each grammar topic, handed to you when you plant something in its week. Latest week first.",
              save=_save_cards, load=_load_cards)
