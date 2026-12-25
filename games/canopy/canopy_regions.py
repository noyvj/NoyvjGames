"""The Highland Grove and the Wetland Forest: unlocking, tides and floods, tooltips, stats and panels."""

from js import document
from pyodide.ffi import create_proxy

import canopy_runstate as runstate
from canopy_gridview import plot_display_color
from canopy_helpers import (
    _log_event, fmt_num, _el,
)
from canopy_plot import Plot
from canopy_rules import (
    ACCRUING_STATES, MATURITY_TICKS, RECOVERY_TICKS, REPLANTING, SPECIES_MANGROVE, STATE_LABEL, VALID_ACTIONS, BARE, STATE_ICON,
)
from canopy_valuation import standing_forest_value
from canopy_worldvars import (
    CHALLENGE_NO_HIGHLAND, HIGHLAND_COLS, HIGHLAND_UNLOCK_STANDING_VALUE_THRESHOLD, WETLAND_COLS, WETLAND_FLOOD_INTERVAL_TICKS, WETLAND_FLOOD_LOSS_MATURE, WETLAND_FLOOD_LOSS_YOUNG, WETLAND_FLOOD_SILT_TICKS, WETLAND_FLOOD_WARNING_TICKS, WETLAND_UNLOCK_STANDING_VALUE_THRESHOLD, BIOME_COLS, BIOME_KEYS, BIOME_ROWS, BIOMES, IUCN_WORDS,
)


# ===========================================================================
# Highland Grove -- B3's second, unlockable forest region (planning/
# TODO.md "Per-game: Canopy"). Reuses the Plot class and its clear/
# replant/accrue_tick() mechanics directly (same rules, same math); this
# section is the region-specific plumbing (its own grid, selection,
# income, and rendering) layered on top.
# ===========================================================================


def _maybe_unlock_highland():
    """Checked once per tick(). A sticky, one-way unlock -- once the main
    forest's standing value has ever crossed the threshold, Highland Grove
    stays unlocked even if that value later drops (e.g. the player clears
    plots afterward), matching this game's no-dead-end-states philosophy:
    unlocking a region is a permanent milestone, not a live gate that
    could lock back up mid-session."""
    if runstate.current_challenge == CHALLENGE_NO_HIGHLAND:
        return  # GB-17: the regions stay sealed
    if not runstate.highland_unlocked and standing_forest_value() >= HIGHLAND_UNLOCK_STANDING_VALUE_THRESHOLD:
        runstate.highland_unlocked = True
        _log_event("unlock", "Highland Grove unlocked", None)


def highland_plot_coordinate_label(index):
    """B4's coordinate-label convention, applied to Highland Grove's own
    (smaller) grid -- uses HIGHLAND_COLS, not GRID_COLS, so a Highland
    tile's letter wraps at the right width for its own 4-wide grid rather
    than the main forest's."""
    row, col = divmod(index, HIGHLAND_COLS)
    return f"{chr(ord('A') + col)}{row + 1}"


def highland_standing_value():
    return sum(plot.value for plot in runstate.highland_plots)


def _highland_tooltip_text(plot):
    """Highland Grove's own version of _plot_tooltip_text() -- same shape,
    but using highland_plot_coordinate_label() so the label matches this
    grid's own width."""
    soil_pct = round(plot.productivity_multiplier() * 100)
    label = f"{highland_plot_coordinate_label(plot.index)} · {STATE_LABEL[plot.state]} · value {plot.value:.1f} · soil {soil_pct}%"
    if plot.state == REPLANTING:
        label += f" · recovering in {plot.replant_ticks_remaining} ticks"
    return label


def render_highland_panel():
    state_el = document.getElementById("highland-selected-plot-state")
    clear_button = document.getElementById("highland-clear-button")
    replant_button = document.getElementById("highland-replant-button")

    if runstate.highland_selected_index is None:
        state_el.innerText = "No plot selected"
        clear_button.disabled = True
        replant_button.disabled = True
        return

    plot = runstate.highland_plots[runstate.highland_selected_index]
    detail = f"value {plot.value:.1f}"
    if plot.state == REPLANTING:
        detail = f"recovering in {plot.replant_ticks_remaining} ticks"
    state_el.innerText = (
        f"Plot {highland_plot_coordinate_label(runstate.highland_selected_index)}: {STATE_LABEL[plot.state]} ({detail})"
    )
    clear_button.disabled = "clear" not in VALID_ACTIONS[plot.state]
    replant_button.disabled = "replant" not in VALID_ACTIONS[plot.state]


def render_highland_stats():
    document.getElementById("highland-income-display").innerText = f"Harvested income: {fmt_num(runstate.highland_income)}"
    document.getElementById("highland-standing-value-display").innerText = (
        f"Standing grove value: {fmt_num(highland_standing_value())}"
    )


# ===========================================================================
# Wetland Forest -- B1's third region. Same shape as Highland Grove above
# (own grid, selection, income), plus the flood timer described at
# WETLAND_ROWS.
# ===========================================================================


def _maybe_unlock_wetland():
    if runstate.current_challenge == CHALLENGE_NO_HIGHLAND:
        return  # GB-17: the regions stay sealed
    if not runstate.wetland_unlocked and standing_forest_value() >= WETLAND_UNLOCK_STANDING_VALUE_THRESHOLD:
        runstate.wetland_unlocked = True
        runstate.wetland_flood_countdown = WETLAND_FLOOD_INTERVAL_TICKS
        _log_event("unlock", "Wetland Forest unlocked", None)


def wetland_plot_coordinate_label(index):
    row, col = divmod(index, WETLAND_COLS)
    return f"{chr(ord('A') + col)}{row + 1}"


def wetland_standing_value():
    return sum(plot.value for plot in runstate.wetland_plots)


# GB-24 (2026-10-09): tides. Every WETLAND_TIDE_HALF_TICKS the tide turns and the two halves of the wetland (a chessboard
# split) swap between under water and dry, so exactly half the plots are flooded at any moment. A bare dry plot takes a
# normal seedling, a bare flooded plot can only take a mangrove, which recovers fast and is immune to the big flood.
# Standing mangroves bring wetland wildlife into the Almanac. Pure function of the tick, so nothing is saved.
WETLAND_TIDE_HALF_TICKS = 6
MANGROVES_FOR_HERON = 3


def wetland_tide_high(tick=None):
    tick = runstate.forest_tick if tick is None else tick
    return (tick // WETLAND_TIDE_HALF_TICKS) % 2 == 1


def wetland_plot_flooded(index, tick=None):
    row, col = divmod(index, WETLAND_COLS)
    return (row + col) % 2 == (1 if wetland_tide_high(tick) else 0)


def wetland_ticks_to_tide_turn(tick=None):
    tick = runstate.forest_tick if tick is None else tick
    return WETLAND_TIDE_HALF_TICKS - (tick % WETLAND_TIDE_HALF_TICKS)


def wetland_tide_text():
    flooded = ", ".join(wetland_plot_label_safe(i) for i in range(len(runstate.wetland_plots)) if wetland_plot_flooded(i))
    turn = wetland_ticks_to_tide_turn()
    return (f"Tide: {'high' if wetland_tide_high() else 'low'}, turning in {turn} tick{'s' if turn != 1 else ''}. "
            f"Under water now: {flooded or 'none'}. Plant mangroves on flooded plots and seedlings on dry ones.")


def wetland_plot_label_safe(index):
    return wetland_plot_coordinate_label(index)


def standing_mangroves():
    return [p for p in runstate.wetland_plots if p.state in ACCRUING_STATES and p.species == SPECIES_MANGROVE]


def wetland_wildlife_entries():
    """Almanac entries for the tidal wildlife a mangrove stand attracts: (icon, name, found, hint)."""
    found_heron = "heron" in wetland_wildlife_found or len(standing_mangroves()) >= MANGROVES_FOR_HERON
    found_crab = "crab" in wetland_wildlife_found or any(p.ticks_intact >= MATURITY_TICKS for p in standing_mangroves())
    return [("\U0001F9A9", "Tidal heron", found_heron, ""), ("\U0001F980", "Mangrove crab", found_crab, "")]


def note_wetland_wildlife():
    """Remembers wildlife once found (a later flood or clear does not take it back out of the Almanac)."""
    for _icon, name, found, _hint in wetland_wildlife_entries():
        if found:
            wetland_wildlife_found.add("heron" if "heron" in name else "crab")


wetland_wildlife_found = set()


def wetland_flood_loss_fraction(plot):
    """Share of a standing plot's value the next flood would strip: mature
    plots (a full MATURITY_TICKS intact) hold the water back far better
    than young ones. 0.0 for a plot holding no standing value."""
    if plot.state not in ACCRUING_STATES or plot.species == SPECIES_MANGROVE:  # GB-24: mangroves hold the water back
        return 0.0
    return WETLAND_FLOOD_LOSS_MATURE if plot.ticks_intact >= MATURITY_TICKS else WETLAND_FLOOD_LOSS_YOUNG


def wetland_flood_warning_active():
    return runstate.wetland_unlocked and runstate.wetland_flood_countdown <= WETLAND_FLOOD_WARNING_TICKS


def apply_wetland_flood():
    """Sweeps every wetland plot once. Returns the total value stripped."""
    lost = 0.0
    for plot in runstate.wetland_plots:
        if plot.state in ACCRUING_STATES:
            loss = plot.value * wetland_flood_loss_fraction(plot)
            plot.value -= loss
            lost += loss
        elif plot.state == REPLANTING:
            plot.replant_ticks_remaining = min(
                RECOVERY_TICKS, plot.replant_ticks_remaining + WETLAND_FLOOD_SILT_TICKS
            )
    runstate.wetland_floods_survived += 1
    runstate.wetland_flood_value_lost += lost
    _log_event("flood", f"Wetland flood: {lost:.1f} standing value swept away", None)
    return lost


def _advance_wetland_tick():
    """One tick of the wetland: grow/recover every plot, then run the flood
    timer. Only called once the region is unlocked."""
    for plot in runstate.wetland_plots:
        plot.accrue_tick()
        plot.advance_recovery()
    if runstate.quiet_grove:  # R4-PC-3: the tide holds back
        return
    runstate.wetland_flood_countdown -= 1
    if runstate.wetland_flood_countdown <= 0:
        apply_wetland_flood()
        runstate.wetland_flood_countdown = WETLAND_FLOOD_INTERVAL_TICKS


def _wetland_tooltip_text(plot):
    soil_pct = round(plot.productivity_multiplier() * 100)
    label = f"{wetland_plot_coordinate_label(plot.index)} · {STATE_LABEL[plot.state]} · value {plot.value:.1f} · soil {soil_pct}%"
    if plot.state == REPLANTING:
        label += f" · recovering in {plot.replant_ticks_remaining} ticks"
    loss = wetland_flood_loss_fraction(plot)
    if loss:
        label += f" · flood would cost {round(loss * 100)}%"
    if plot.species == SPECIES_MANGROVE:
        label += " · mangrove (flood-proof)"
    label += " · under water now" if wetland_plot_flooded(plot.index) else " · dry now"
    return label


def render_wetland_panel():
    state_el = document.getElementById("wetland-selected-plot-state")
    clear_button = document.getElementById("wetland-clear-button")
    replant_button = document.getElementById("wetland-replant-button")

    mangrove_button = document.getElementById("wetland-mangrove-button")  # GB-24
    if runstate.wetland_selected_index is None:
        state_el.innerText = "No plot selected"
        clear_button.disabled = True
        replant_button.disabled = True
        if mangrove_button is not None:
            mangrove_button.disabled = True
        return

    plot = runstate.wetland_plots[runstate.wetland_selected_index]
    detail = f"value {plot.value:.1f}"
    if plot.state == REPLANTING:
        detail = f"recovering in {plot.replant_ticks_remaining} ticks"
    state_el.innerText = (
        f"Plot {wetland_plot_coordinate_label(runstate.wetland_selected_index)}: {STATE_LABEL[plot.state]} ({detail})"
    )
    clear_button.disabled = "clear" not in VALID_ACTIONS[plot.state]
    flooded = wetland_plot_flooded(runstate.wetland_selected_index)
    replant_button.disabled = "replant" not in VALID_ACTIONS[plot.state] or flooded
    replant_button.title = "Under water: only a mangrove can be planted now" if flooded else "Replant with a normal seedling (dry plots only)"
    if mangrove_button is not None:
        mangrove_button.disabled = "replant" not in VALID_ACTIONS[plot.state] or not flooded
        mangrove_button.title = "Plant a mangrove (flooded plots only)" if flooded else "Dry now: wait for the tide to turn to plant a mangrove here"


def wetland_flood_status_text():
    if wetland_flood_warning_active():
        return f"🌊 Flood warning — water arrives in {runstate.wetland_flood_countdown} ticks. Young plots (highlighted) would lose {round(WETLAND_FLOOD_LOSS_YOUNG * 100)}%."
    return f"Next flood in {runstate.wetland_flood_countdown} ticks · floods survived: {runstate.wetland_floods_survived}"


def render_wetland_stats():
    document.getElementById("wetland-income-display").innerText = f"Harvested income: {fmt_num(runstate.wetland_income)}"
    document.getElementById("wetland-standing-value-display").innerText = (
        f"Standing wetland value: {fmt_num(wetland_standing_value())}"
    )
    document.getElementById("wetland-flood-status").innerText = wetland_flood_status_text() + " " + wetland_tide_text()


# ===========================================================================
# R4-CA-4: the Boreal Forest and the Tropical Rainforest (constants: BIOMES in canopy_worldvars). Both regions live
# in `biome_state` (changed in place, never rebound): key -> {"unlocked", "plots", "selected", "income", "wildlife"}.
# No hazard and no timer: the only thing that changes a plot is the player or the plain tick.
# ===========================================================================


def _fresh_biome(key):
    return {"unlocked": False, "plots": [Plot(i, region=key) for i in range(BIOME_ROWS * BIOME_COLS)],
            "selected": None, "income": 0.0, "wildlife": set()}


biome_state = {key: _fresh_biome(key) for key in BIOME_KEYS}


def reset_biomes():
    """Both regions back to fresh and locked (a new session, or a save that never reached them)."""
    for key in BIOME_KEYS:
        biome_state[key] = _fresh_biome(key)


def _apply_biome_map(key):
    """The map a region opens with: plots regrowing by themselves (fire in the boreal, a fallow field in the
    tropics) and bare farmland that waits for a replant. Fire and farming never harm the soil here."""
    spec = BIOMES[key]
    for index in spec["regrowing"]:
        plot = biome_state[key]["plots"][index]
        plot.state = REPLANTING
        plot.replant_ticks_remaining = plot.replant_ticks_total = spec["regrowth_ticks"]
    for index in spec["farmland"]:
        biome_state[key]["plots"][index].state = BARE


def _maybe_unlock_biome(key):
    """Sticky, like the Wetland Forest: once the main forest's standing value reaches the region's threshold."""
    biome = biome_state[key]
    if biome["unlocked"] or runstate.current_challenge == CHALLENGE_NO_HIGHLAND:
        return False
    if standing_forest_value() < BIOMES[key]["unlock"]:
        return False
    biome["unlocked"] = True
    _apply_biome_map(key)
    _log_event("unlock", f"{BIOMES[key]['title']} unlocked", None)
    return True


def biome_standing_value(key):
    return sum(plot.value for plot in biome_state[key]["plots"])


def biome_old_stands(key):
    """Standing plots that have stood long enough to shelter wildlife (BIOMES[key]["wildlife_ticks"])."""
    need = BIOMES[key]["wildlife_ticks"]
    return sum(1 for p in biome_state[key]["plots"] if p.state in ACCRUING_STATES and p.ticks_intact >= need)


def biome_wildlife_need(key, number):
    """Old stands needed for the `number`-th species (1-based): spread evenly, all of them for the last one."""
    plots = len(biome_state[key]["plots"])
    return -(-number * plots // len(BIOMES[key]["wildlife"]))


def note_biome_wildlife(key):
    """Marks every species the region's old stands now shelter as seen (never unseen). Returns the new names."""
    biome = biome_state[key]
    old = biome_old_stands(key)
    new = []
    for number, (name, _code) in enumerate(BIOMES[key]["wildlife"], start=1):
        if name not in biome["wildlife"] and old >= biome_wildlife_need(key, number):
            biome["wildlife"].add(name)
            new.append(name)
            _log_event("wildlife", f"Seen in the {BIOMES[key]['title']}: {name}", None)
    return new


def advance_biomes():
    """One tick of both regions (called from tick()): unlock check, growth, regrowth, wildlife."""
    for key in BIOME_KEYS:
        _maybe_unlock_biome(key)
        if not biome_state[key]["unlocked"]:
            continue
        for plot in biome_state[key]["plots"]:
            plot.accrue_tick()
            plot.advance_recovery()
        note_biome_wildlife(key)


def biome_select(key, index):
    biome = biome_state[key]
    biome["selected"] = index if 0 <= index < len(biome["plots"]) else None


def biome_clear(key):
    """Clears the selected plot of an open region; returns the payout or None."""
    biome = biome_state[key]
    if not biome["unlocked"] or biome["selected"] is None:
        return None
    payout = biome["plots"][biome["selected"]].clear()
    if payout is not None:
        biome["income"] += payout
    return payout


def biome_replant(key):
    biome = biome_state[key]
    if not biome["unlocked"] or biome["selected"] is None:
        return False
    return biome["plots"][biome["selected"]].replant()


def biome_coordinate_label(index):
    row, col = divmod(index, BIOME_COLS)
    return f"{chr(ord('A') + col)}{row + 1}"


def biome_tooltip_text(key, plot):
    label = f"{biome_coordinate_label(plot.index)} · {STATE_LABEL[plot.state]} · value {plot.value:.1f}"
    if plot.state == REPLANTING:
        label += f" · growing back, {plot.replant_ticks_remaining} ticks to go"
    elif plot.state == BARE:
        label += " · bare: replant it to bring the forest back"
    else:
        need = BIOMES[key]["wildlife_ticks"]
        label += " · old enough for wildlife" if plot.ticks_intact >= need else f" · stood {plot.ticks_intact} of {need} ticks"
    return label


def biome_wildlife_text(key):
    spec, seen = BIOMES[key], biome_state[key]["wildlife"]
    found = [f"{name} ({IUCN_WORDS.get(code, code)})" for name, code in spec["wildlife"] if name in seen]
    text = f"Wildlife seen: {', '.join(found)}." if found else "Wildlife seen: none yet."
    if len(found) < len(spec["wildlife"]):
        need = biome_wildlife_need(key, len(found) + 1)
        text += (f" The next one comes with {need} stands of {spec['wildlife_ticks']}+ ticks"
                 f" (now {biome_old_stands(key)}).")
    return text + " Status: IUCN Red List via GBIF."


_biome_proxies = {}  # R4-CA-4: (key, name) -> proxy; the buttons' proxies live as long as the page, tiles' are swapped


def _biome_el(tag, element_id=None, class_name="", text=""):
    element = document.createElement(tag)
    if element_id:
        element.id = element_id
    element.className = class_name
    element.innerText = text
    return element


def _build_biome_section(container, key, on_action):
    """Builds one region's markup once (index.html only holds the empty #biome-regions)."""
    spec = BIOMES[key]
    container.appendChild(_biome_el("p", f"{key}-lock-banner", "section highland-lock-banner"))
    section = _biome_el("div", f"{key}-section", f"section highland-section biome-section biome-section--{key}")
    section.hidden = True
    section.appendChild(_biome_el("h2", None, "highland-heading", f"{spec['icon']} {spec['title']}"))
    section.appendChild(_biome_el("p", None, "biome-blurb", spec["blurb"]))
    section.appendChild(_biome_el("p", f"{key}-cause", "biome-cause", spec["cause"]))
    section.appendChild(_biome_el("div", f"{key}-plot-grid", "plot-grid highland-plot-grid"))
    section.appendChild(_biome_el("p", f"{key}-stats", "income-display"))
    section.appendChild(_biome_el("p", f"{key}-wildlife", "biome-wildlife"))
    section.appendChild(_biome_el("p", f"{key}-selected-plot-state", "selected-plot-state", "No plot selected"))
    row = _biome_el("div", None, "action-buttons")
    for action, label in (("clear", "Clear"), ("replant", "Replant")):
        button = _biome_el("button", f"{key}-{action}-button", "secondary", label)
        button.disabled = True
        proxy = create_proxy(lambda event, k=key, a=action: on_action(k, a))
        _biome_proxies[(key, action)] = proxy
        button.addEventListener("click", proxy)
        row.appendChild(button)
    section.appendChild(row)
    container.appendChild(section)


def _render_biome_grid(key, on_action):
    biome = biome_state[key]
    grid = document.getElementById(f"{key}-plot-grid")
    grid.innerHTML = ""
    grid.setAttribute("data-cols", str(BIOME_COLS))
    grid.style.gridTemplateColumns = f"repeat({BIOME_COLS}, 1fr)"
    for plot in biome["plots"]:
        tile = _biome_el("button", f"{key}-plot-{plot.index}", f"plot-tile plot-{plot.state}", STATE_ICON[plot.state])
        if plot.index == biome["selected"]:
            tile.className += " plot-selected"
        tile.title = STATE_LABEL[plot.state]
        tile.style.backgroundColor = plot_display_color(plot)
        tile.setAttribute("aria-label", biome_tooltip_text(key, plot))
        tile.setAttribute("data-tooltip", biome_tooltip_text(key, plot))
        old = _biome_proxies.pop((key, plot.index), None)
        if old is not None:
            old.destroy()
        proxy = create_proxy(lambda event, k=key, i=plot.index: on_action(k, "select", i))
        _biome_proxies[(key, plot.index)] = proxy
        tile.addEventListener("click", proxy)
        grid.appendChild(tile)


def _biome_teased(key):
    """A locked region's banner shows once the region before it is open (the wetland, then the boreal)."""
    after = BIOMES[key]["after"]
    if after == "wetland":
        return runstate.wetland_unlocked
    return biome_state[after]["unlocked"]


def render_biome_sections(on_action):
    """R4-CA-4: draws both regions into #biome-regions. `on_action(key, action, index=None)` is the renderer's
    biome_action (it redraws, so it cannot live in this module)."""
    container = _el("biome-regions")
    if container is None:
        return
    for key in BIOME_KEYS:
        if _el(f"{key}-section") is None:
            _build_biome_section(container, key, on_action)
        spec, biome = BIOMES[key], biome_state[key]
        banner, section = document.getElementById(f"{key}-lock-banner"), document.getElementById(f"{key}-section")
        sealed = runstate.current_challenge == CHALLENGE_NO_HIGHLAND
        banner.hidden = biome["unlocked"] or sealed or not _biome_teased(key)
        section.hidden = not biome["unlocked"]
        if not biome["unlocked"]:
            progress = min(standing_forest_value(), spec["unlock"])
            banner.innerText = (f"{spec['icon']} {spec['title']} is locked: reach {spec['unlock']:.0f} standing forest "
                                f"value in your main forest to open it ({progress:.0f}/{spec['unlock']:.0f}).")
            continue
        _render_biome_grid(key, on_action)
        document.getElementById(f"{key}-stats").innerText = (
            f"Harvested income: {fmt_num(biome['income'])} · Standing value: {fmt_num(biome_standing_value(key))}")
        document.getElementById(f"{key}-wildlife").innerText = biome_wildlife_text(key)
        state_el = document.getElementById(f"{key}-selected-plot-state")
        clear_button = document.getElementById(f"{key}-clear-button")
        replant_button = document.getElementById(f"{key}-replant-button")
        if biome["selected"] is None:
            state_el.innerText = "No plot selected"
            clear_button.disabled = replant_button.disabled = True
            continue
        plot = biome["plots"][biome["selected"]]
        state_el.innerText = f"Plot {biome_tooltip_text(key, plot)}"
        clear_button.disabled = "clear" not in VALID_ACTIONS[plot.state]
        replant_button.disabled = "replant" not in VALID_ACTIONS[plot.state]
