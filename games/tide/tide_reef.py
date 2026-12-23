"""GD-7 Reef Builder board: a 3 by 4 plot under the coastline where Reduction points plant corals (the rules are in
tide_model_extras.py)."""

import tide_runstate as runstate
from tide_model_extras import REEF_BLEACH_ACIDITY, REEF_BLEACHED, REEF_COLS, REEF_MAX_STAGE, REEF_TILES

STAGE_NAMES = {0: "empty", 1: "young coral (stage 1 of 3)", 2: "grown coral (stage 2 of 3)", 3: "mature coral (stage 3 of 3)",
               REEF_BLEACHED: "bleached coral (recovers when the water clears)"}
# A shape or letter per state, never colour alone: + empty, I II III growth stages, x bleached.
STAGE_MARKS = {0: "+", 1: "I", 2: "II", 3: "III", REEF_BLEACHED: "✖"}


def reef_tile_html(index):
    state = runstate.state
    tile = state.reef[index]
    can_plant = tile == 0 and state.reef_points_free() >= 1
    label = f"Reef tile {index + 1}: {STAGE_NAMES[tile]}."
    if tile == 0:
        label += " Plant a coral (1 reef point)." if can_plant else " No reef point free: invest in Reduction."
    disabled = "" if can_plant else ' aria-disabled="true"'  # stays focusable, so a keyboard user does not lose their place
    return (f'<button id="reef-tile-{index}" class="reef-tile reef-tile--{tile if tile >= 0 else "bleached"}" type="button" '
            f'data-action="reef-plant" data-arg="{index}" title="{label}" aria-label="{label}"{disabled}>{STAGE_MARKS[tile]}</button>')


def reef_board_html():
    state = runstate.state
    tiles = "".join(reef_tile_html(i) for i in range(REEF_TILES))
    warn = ""
    if state.acidity >= REEF_BLEACH_ACIDITY:
        warn = (f'<p class="comparison-message reef-warning">Acidity is {state.acidity:.1f}, at or above '
                f"{REEF_BLEACH_ACIDITY:.0f}: living corals bleach each season until it falls.</p>")
    return (
        f'<p class="comparison-message">{state.reef_text()}</p>{warn}'
        f'<div class="reef-grid" role="group" aria-label="Reef plot, {REEF_TILES // REEF_COLS} rows of {REEF_COLS} tiles">{tiles}</div>'
        f'<p class="comparison-message">Corals grow one stage a season up to stage {REEF_MAX_STAGE}. Healthy tiles lift the '
        f"fishing yield (more when side by side) and soften storm surge. Bleached tiles are never lost.</p>"
    )
