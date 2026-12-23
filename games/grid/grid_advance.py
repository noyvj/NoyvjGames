"""Advancing a round: the round animation (C-23), auto-advance, the round recap panel and their render.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

from js import document, setTimeout
from pyodide.ffi import create_proxy

import grid_runstate as runstate
from grid_announce import round_recap_text
from grid_callouts import _check_renewable_milestone
from grid_rules import BOSS_REWARD_FUNDS, BOSS_ROUND_INTERVAL, PLANT_LABEL, PLANT_TYPES, boss_for_round


# ---- C-23 round-advance animation ------------------------------------------------------------------------------------
# A short (under one second) picture after Advance Round: a sun that crosses its arc if the grid has solar, wind streaks if
# it has wind (one per few turbines, at most four), and the demand curve drawing itself. It only plays what the grid
# really has, never changes a number, and is purely decoration: it is hidden from screen readers (the round announcement
# says it all), switched off with the Settings checkbox, and not shown at all under Reduce motion (CSS).
ROUND_ANIMATION_MS = 900
ROUND_ANIMATION_WIDTH = 280
ROUND_ANIMATION_HEIGHT = 44
ROUND_ANIMATION_MAX_STREAKS = 4
ROUND_ANIMATION_POINTS = 10


def round_animation_parts():
    """What the animation would show for the grid as it stands: which scenes and how many streaks."""
    wind_units = runstate.state.plant_counts["wind"]
    return {
        "sun": runstate.state.plant_counts["solar"] > 0,
        "wind": wind_units > 0,
        "streaks": min(ROUND_ANIMATION_MAX_STREAKS, 1 + (wind_units - 1) // 3) if wind_units > 0 else 0,
        "curve": len(runstate.state.demand_history) >= 2,
    }


def round_animation_svg():
    parts = round_animation_parts()
    w, h = ROUND_ANIMATION_WIDTH, ROUND_ANIMATION_HEIGHT
    out = []
    if parts["sun"]:
        out.append(
            f'<path d="M 12 {h - 6} Q {w / 4} -18 {w / 2 - 20} {h - 6}" class="ra-arc" pathLength="1" />'
            f'<circle cx="12" cy="{h - 6}" r="5" class="ra-sun" />'
        )
    if parts["wind"]:
        for i in range(parts["streaks"]):
            y = 8 + i * 8
            out.append(
                f'<line x1="{w / 2 + 6}" y1="{y}" x2="{w / 2 + 46}" y2="{y}" class="ra-streak" '
                f'style="animation-delay:{i * 0.1:.1f}s" />'
            )
    if parts["curve"]:
        series = runstate.state.demand_history[-ROUND_ANIMATION_POINTS:]
        lo, hi = min(series), max(series)
        span = (hi - lo) or 1.0
        x0, x1 = w / 2 + 60, w - 6
        pts = " ".join(
            f"{x0 + (x1 - x0) * i / (len(series) - 1):.1f},{h - 6 - (h - 14) * (v - lo) / span:.1f}"
            for i, v in enumerate(series)
        )
        out.append(f'<polyline points="{pts}" class="ra-demand" pathLength="1" />')
    if not out:
        return ""
    return f'<svg viewBox="0 0 {w} {h}" class="round-animation-svg" aria-hidden="true" focusable="false">{"".join(out)}</svg>'


def _play_round_animation():
    """Shows the picture for ROUND_ANIMATION_MS. The last advance wins if two come close together."""
    box = document.getElementById("round-animation")
    svg = round_animation_svg() if runstate.prefs["round_animation"] else ""
    if not svg:
        box.hidden = True
        box.innerHTML = ""
        return
    runstate._round_animation_token += 1
    token = runstate._round_animation_token
    box.innerHTML = svg
    box.hidden = False

    def _hide(*args):
        if token == runstate._round_animation_token:
            box.hidden = True
            box.innerHTML = ""
        proxy.destroy()

    proxy = create_proxy(_hide)
    setTimeout(proxy, ROUND_ANIMATION_MS)


def render_round_animation_setting():
    document.getElementById("pref-round-animation").checked = runstate.prefs["round_animation"]
    if not runstate.prefs["round_animation"]:
        document.getElementById("round-animation").hidden = True


# GC-17 -- auto-advance: play up to AUTO_ADVANCE_ROUNDS rounds in one click,
# stopping early at the first disruption, aging breakdown or policy-lever
# offer, so there is always a pause at the moments that call for a decision.
# No builds, retires or maintenance happen in between (that is the point:
# "let it run"), and an open policy offer must be answered first.
AUTO_ADVANCE_ROUNDS = 5
STORM_PREP_WAITING = "A storm is close: prepare for it (or press Skip) in the Storm season panel first."


def auto_advance(max_rounds=AUTO_ADVANCE_ROUNDS, before_round=None, **rngs):
    """Advance up to max_rounds rounds. Returns (rounds_played, message). before_round, if given, is called with no
    arguments before each round (the autopilot builds there); rngs are passed straight to GridState.advance_round
    (tests use them)."""
    if runstate.state.policy_lever_available:
        return 0, "A policy lever is waiting for your decision first."
    if runstate.state.grant_offer is not None:
        return 0, "A grant offer is waiting for your decision first."
    if runstate.state.prep_pending():
        return 0, STORM_PREP_WAITING
    played = 0
    reason = f"Played all {max_rounds} rounds with nothing needing a decision."
    for _ in range(max_rounds):
        if before_round is not None:
            before_round()
        runstate.state.advance_round(**rngs)
        played += 1
        _check_renewable_milestone()
        if runstate.state.last_event is not None:
            reason = "Stopped: a disruption hit."
            break
        if runstate.state.last_aging_event is not None:
            reason = "Stopped: an aging breakdown took a plant offline."
            break
        if runstate.state.policy_lever_available:
            reason = "Stopped: a policy lever is on offer."
            break
        if runstate.state.grant_offer is not None:
            reason = "Stopped: a grant offer is waiting."
            break
        if runstate.state.prep_pending():
            reason = "Stopped: a storm is close. Prepare for it or skip."
            break
    return played, f"Auto-advanced {played} round(s). {reason}"


def render_auto_advance():
    button = document.getElementById("auto-advance-button")
    button.innerText = f"Auto-advance up to {AUTO_ADVANCE_ROUNDS} rounds"
    waiting = runstate.state.policy_lever_available or runstate.state.grant_offer is not None
    button.disabled = waiting or runstate.state.prep_pending()
    button.title = (
        "Answer the policy lever or grant on offer first."
        if waiting
        else STORM_PREP_WAITING if runstate.state.prep_pending()
        else "Plays rounds back to back with no building in between. Stops at the first disruption, "
        "aging breakdown or policy offer."
    )
    status = document.getElementById("auto-advance-status")
    status.innerText = runstate.auto_advance_message
    status.hidden = not runstate.auto_advance_message


def render_round_recap():
    summary, details = round_recap_text()
    document.getElementById("round-recap-summary").innerText = summary
    document.getElementById("round-recap-body").innerText = details


def scrub_lines(snapshot):
    r = snapshot["round"]
    demand = snapshot["demand"]
    funds = snapshot["funds"]
    plants = snapshot["plants"]
    disruption = snapshot["disruption"]
    aging_plant = snapshot["aging_plant"]
    weather_pct = snapshot["weather_pct"]

    fleet = ", ".join(f"{PLANT_LABEL[t]} {plants[t]}" for t in PLANT_TYPES if plants[t] > 0) or "no plants"

    disp_str = disruption if disruption else "none"
    if aging_plant:
        disp_str += f", aging breakdown of {PLANT_LABEL[aging_plant]}"

    if weather_pct is None:
        weather_str = "no variability this round"
    else:
        p = weather_pct
        direction = "above" if p > 0 else "below"
        weather_str = f"renewable output {abs(p):.0f}% {direction} nameplate"

    return f"Round {r}: demand {demand:g}, funds after the round {funds:.0f}. Fleet after the round: {fleet}. Disruption: {disp_str}. Weather: {weather_str}."


def render_scrubber():
    snapshots = runstate.state.round_snapshots
    n = len(snapshots)
    slider = document.getElementById("scrub-slider")
    slider.min = "1"
    slider.max = str(max(1, n))
    slider.value = str(max(1, n))
    document.getElementById("scrub-readout").innerText = scrub_lines(snapshots[-1]) if n else "No rounds played yet."


def on_scrub_input(event=None):
    snapshots = runstate.state.round_snapshots
    n = len(snapshots)
    if n == 0:
        return
    slider = document.getElementById("scrub-slider")
    try:
        i = int(float(slider.value))
    except (TypeError, ValueError):
        return
    i = max(1, min(n, i))
    document.getElementById("scrub-readout").innerText = scrub_lines(snapshots[i - 1])


# ---- GC-10 boss rounds ----------------------------------------------------------------------------------------------
# Opt-in (the "Boss rounds" toolbar button, off by default). Every 8th round is a named boss round (Heatwave, Polar
# Vortex, Dry Summer) shown one round ahead. Meeting all of its demand pays a funds bonus; falling short costs
# nothing. The numbers are in grid_rules.py (BOSS_ROUNDS), the engine in grid_state_round.py.
def boss_status_text():
    state = runstate.state
    if not state.boss_rounds_enabled:
        return ""
    boss = state.boss_this_round()
    if boss:
        text = (
            f"BOSS ROUND: {boss['name']}. {boss['preview']} Demand this round: {state.demand + state.boss_spike():g}. "
            f"Meet all of it to win {BOSS_REWARD_FUNDS} funds."
        )
    elif state.boss_next_round():
        nxt = state.boss_next_round()
        text = f"Next round is a boss round: {nxt['name']}. {nxt['preview']}"
    else:
        nxt = (state.round_number // BOSS_ROUND_INTERVAL + 1) * BOSS_ROUND_INTERVAL
        text = f"Next boss round: round {nxt} ({boss_for_round(nxt)['name']})."
    if state.last_boss_message:
        text += " " + state.last_boss_message
    return text


def render_boss():
    text = boss_status_text()
    display = document.getElementById("boss-display")
    display.innerText = text
    display.hidden = not text
    button = document.getElementById("boss-toggle-button")
    on = runstate.state.boss_rounds_enabled
    button.innerText = "Boss rounds: ON" if on else "Boss rounds: OFF"
    button.title = (
        f"Every {BOSS_ROUND_INTERVAL}th round is a named boss round, shown one round ahead. Meet all of its demand for "
        f"{BOSS_REWARD_FUNDS} funds; falling short costs nothing."
    )
    if on:
        button.classList.add("active")
    else:
        button.classList.remove("active")
