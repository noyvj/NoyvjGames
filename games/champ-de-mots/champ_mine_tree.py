"""Made for you: R4-PN-19, the French skill tree. Four branches, the areas the arcade games cover; each levels up at 5, 15
and 30 grown plots in its weeks. It only reads the farm: nothing is spent and nothing is ever refunded.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_extras import ui_text
from champ_mine import register_tool
from champ_model import state
from champ_rules import STAGE_SEED


TREE_LEVELS = (5, 15, 30)
# (key, name, picture, first week, last week, colour); the same week ranges as the arcade games
BRANCHES = (
    ("basics", "Greetings and basics", "👋", 1, 11, "#5aa06a"),
    ("verbs", "Verbs", "🏁", 12, 15, "#5a86d0"),
    ("boutique", "Boutique", "👗", 16, 18, "#c06aa0"),
    ("cafe", "Café", "☕", 19, 23, "#c8883a"),
)


def tree_grown(branch):
    """(grown plots, how many of them are grammar rules) in this branch's weeks."""
    low, high = branch[3], branch[4]
    plots = [p for p in state.plots if low <= p.sequence <= high and p.stage != STAGE_SEED]
    return len(plots), sum(1 for p in plots if p.is_grammar_rule)


def tree_level(count):
    return sum(1 for needed in TREE_LEVELS if count >= needed)


def total_levels():
    return sum(tree_level(tree_grown(branch)[0]) for branch in BRANCHES)


def tree_svg():
    """A trunk with four boughs; each bough carries three buds that fill as its levels are reached."""
    parts = ['<path d="M150 250 V120" stroke="#8a5a32" stroke-width="14" stroke-linecap="round" fill="none"/>']
    for number, branch in enumerate(BRANCHES):
        side = -1 if number % 2 == 0 else 1
        start = 200 - 40 * number
        reached = tree_level(tree_grown(branch)[0])
        buds = [(150 + side * 42 * step, start - 14 * step) for step in (1, 2, 3)]
        parts.append(f'<path d="M150 {start} L{buds[-1][0]} {buds[-1][1]}" stroke="#8a5a32" stroke-width="6" '
                     'stroke-linecap="round" fill="none"/>')
        for step, (x, y) in enumerate(buds, start=1):
            fill = branch[5] if step <= reached else "#ece6da"
            parts.append(f'<circle cx="{x}" cy="{y}" r="11" fill="{fill}" stroke="#4a3520" stroke-width="2"/>')
        parts.append(f'<text x="{buds[-1][0]}" y="{buds[-1][1] - 16}" font-size="15" text-anchor="middle">{branch[2]}</text>')
    return ('<svg viewBox="0 0 300 260" width="100%" role="img" aria-label="French skill tree, '
            f'{total_levels()} of {len(BRANCHES) * len(TREE_LEVELS)} levels" xmlns="http://www.w3.org/2000/svg">'
            + "".join(parts) + "</svg>")


def _render(body):
    body.appendChild(ui_text("p", f"Levels grown: {total_levels()} of {len(BRANCHES) * len(TREE_LEVELS)}.", "status-line"))
    art = ui_text("div", "", "mine-tree")
    art.innerHTML = tree_svg()
    body.appendChild(art)
    for branch in BRANCHES:
        key, name, picture, low, high, _colour = branch
        count, grammar = tree_grown(branch)
        reached = tree_level(count)
        if reached < len(TREE_LEVELS):
            ahead = f"{count} of {TREE_LEVELS[reached]} grown plots for level {reached + 1}"
        else:
            ahead = f"fully grown, {count} grown plots"
        line = ui_text("p", f"{picture} {name} (weeks {low} to {high}): level {reached}. {ahead}; "
                       f"{count - grammar} words and {grammar} grammar.", "dashboard-practice-row")
        line.id = f"tree-{key}"
        body.appendChild(line)


register_tool("tree", "French skill tree", "🌳", "Collections", _render,
              note="Plant and grow plots and the tree grows by itself. Nothing is spent, so there is no wrong choice.",
              label=lambda: f"🌳 French skill tree: {total_levels()} of {len(BRANCHES) * len(TREE_LEVELS)}")
