"""Made for you: goals and records. R4-PN-1, three standing goals shown above the farm, in any order. They are worked out
from the farm itself, so nothing is saved and an old save shows them at once; a met goal is replaced by the next one.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_extras import ui_text
from champ_mine import STRIP
from champ_model import state
from champ_points import practice_score
from champ_rules import STAGE_BLOOMING, STAGE_RANK
from champ_stats import automated_plot_count


POINTS_STEP = 200
AUTOMATED_STEP = 10


def _blooming(plots):
    return sum(1 for p in plots if STAGE_RANK[p.stage] >= STAGE_RANK[STAGE_BLOOMING])


def week_goal():
    """The first week with a plot still below Blooming: (label, done, target)."""
    for row in state.rows:
        plots = state.row_plots(row.sequence)
        grown = _blooming(plots)
        if grown < len(plots):
            return f"Week {row.sequence} plots to Blooming", grown, len(plots)
    return "Every week at Blooming", len(state.plots), len(state.plots)


def standing_goals():
    """Always three (label, progress, target)."""
    score, automated, total = practice_score(), automated_plot_count(), len(state.plots)
    points = (score // POINTS_STEP + 1) * POINTS_STEP
    plots = min(total, (automated // AUTOMATED_STEP + 1) * AUTOMATED_STEP)
    return [week_goal(), (f"{points} practice points", score, points), (f"{plots} plots Automated", automated, plots)]


def _strip_goals(strip):
    box = ui_text("ul", "", "mine-goals")
    box.id = "mine-goals"
    box.setAttribute("aria-label", "Three standing goals")
    for label, done, target in standing_goals():
        item = ui_text("li", "")
        item.appendChild(ui_text("span", f"🎯 {label}"))
        item.appendChild(ui_text("span", f"{done}/{target}"))
        box.appendChild(item)
    strip.appendChild(box)
    return True


STRIP.append(_strip_goals)
