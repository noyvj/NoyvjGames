"""Semester Map (CHMG-32): a drawn map with one town for each week. A right answer in a minigame on a week's words lights
a window in its town, one window per different minigame; the map lists the towns practised least and can start watering a
week. The counts are champ_growth.week_play (saved as "week_play"). This panel asks no questions of its own, so it has
nothing to add to the practice score: the minigames and the watering it starts already count there.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_catalog import CATALOG
from champ_extras import close_extra, register_extra, ui_button, ui_text
from champ_growth import MAP_GAMES, week_play
from champ_rules import PRACTICE_MODES
from champ_water_pool import WATER_ROW_MODE
from champ_wateropts import start_water_session


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

LEAST_SHOWN = 3
WINDOWS = 6
semmap = {"town": None}  # the week whose detail is open; changed in place only


def towns():
    """One row per week: {seq, label, games (different minigames), plays (right answers there)}."""
    rows = []
    for week in CATALOG["weeks"]:
        counts = week_play.get(week["sequence"], {})
        rows.append({"seq": week["sequence"], "label": f"{week['course']} wk {week['week']}",
                     "games": len(counts), "plays": sum(counts.values())})
    return rows


def least_practised(number=LEAST_SHOWN):
    return sorted(towns(), key=lambda t: (t["plays"], t["games"], t["seq"]))[:number]


def open_town(seq):
    semmap["town"] = None if semmap["town"] == seq else seq


def water_town(seq):
    close_extra("semmap")
    start_water_session(WATER_ROW_MODE, seq)


def _town_button(town):
    level = min(3, town["games"])
    button = ui_button("", lambda s=town["seq"]: open_town(s), f"semmap-town-{town['seq']}", f"semmap-town semmap-town--{level}")
    button.setAttribute("aria-label", f"{town['label']}: {town['games']} of {len(MAP_GAMES)} minigames played, "
                                      f"{town['plays']} right answers")
    button.setAttribute("aria-pressed", "true" if semmap["town"] == town["seq"] else "false")
    roof = ui_text("span", "", "semmap-roof")
    roof.setAttribute("aria-hidden", "true")
    button.appendChild(roof)
    house = ui_text("span", "", "semmap-house")
    house.setAttribute("aria-hidden", "true")
    for number in range(WINDOWS):
        house.appendChild(ui_text("i", "", "semmap-window semmap-window--lit" if number < town["games"] else "semmap-window"))
    button.appendChild(house)
    button.appendChild(ui_text("span", town["label"], "semmap-name"))
    return button


def _render_town(body, seq):
    town = next(t for t in towns() if t["seq"] == seq)
    card = ui_text("div", "", "semmap-card")
    card.id = "semmap-card"
    card.appendChild(ui_text("h3", town["label"], "semmap-card-title"))
    counts = week_play.get(seq, {})
    if not counts:
        card.appendChild(ui_text("p", "No minigame has lit this town yet.", "practice-note"))
    for mode, count in sorted(counts.items(), key=lambda pair: -pair[1]):
        card.appendChild(ui_text("p", f"{PRACTICE_MODES.get(mode, mode)}: {count} right", "dashboard-practice-row"))
    card.appendChild(ui_button("💧 Water this week", lambda: water_town(seq), "semmap-water-button", "primary"))
    body.appendChild(card)


def _render_body(body):
    rows = towns()
    lit = sum(1 for town in rows if town["plays"])
    summary = ui_text("p", f"{lit} of {len(rows)} towns lit. A right minigame answer on a week's words lights a window in "
                           "its town.", "practice-note")
    summary.id = "semmap-summary"
    body.appendChild(summary)
    least = ui_text("div", "", "semmap-least")
    least.appendChild(ui_text("p", "Practised least:", "practice-context"))
    for town in least_practised():
        least.appendChild(ui_button(f"{town['label']} ({town['plays']})", lambda s=town["seq"]: semmap.update(town=s),
                                    f"semmap-least-{town['seq']}"))
    body.appendChild(least)
    if semmap["town"] is not None:
        _render_town(body, semmap["town"])
    land = ui_text("div", "", "semmap-land")
    for town in rows:
        land.appendChild(_town_button(town))
    body.appendChild(land)


register_extra(
    "semmap", "Semester Map", "🗺️", _render_body, growth_note="",
    on_close=lambda: semmap.update(town=None),
)
