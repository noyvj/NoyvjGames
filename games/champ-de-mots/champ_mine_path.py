"""Made for you: R4-PN-23, path stones. A quest is nine questions, about three minutes; each finished quest lays one stone
on the road to the exam.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random

from champ_extras import ui_button, ui_text
from champ_mine import Run, register_tool, whole
from champ_mine_routines import hardness, questions_for
from champ_model import is_due, state
from champ_planner import exam_days_left


QUEST_SIZE = 9
STONES_SHOWN = 30
path = {"stones": 0}
path_run = Run("pathstones", "pathstones")


def quest_plots(rng):
    """Three that are due, three that give trouble and three more; a new farm starts at the beginning of the course."""
    planted = [p for p in state.plots if p.last_reviewed is not None]
    pool = planted if len(planted) >= QUEST_SIZE else state.plots[:30]
    due = [p for p in pool if is_due(p, state.current_day)]
    chosen = rng.sample(due, min(3, len(due)))
    chosen += [p for p in sorted(pool, key=hardness) if p not in chosen][:3]
    rest = [p for p in pool if p not in chosen]
    return chosen + rng.sample(rest, min(QUEST_SIZE - len(chosen), len(rest)))


def _lay_stone(run):
    path["stones"] += 1


def start_quest():
    rng = random.Random()
    return path_run.start(questions_for(quest_plots(rng), rng), _lay_stone)


def road():
    """The road as text: the newest stones, then the flag."""
    stones = path["stones"]
    earlier = "… " if stones > STONES_SHOWN else ""
    return earlier + "🪨" * min(stones, STONES_SHOWN) + " ⋯ 🏁"


def _save():
    return {"stones": path["stones"]} if path["stones"] else None


def _load(raw):
    path["stones"] = whole(raw.get("stones")) if isinstance(raw, dict) else 0
    path_run.clear()


def _render(body):
    stones = path["stones"]
    body.appendChild(ui_text("p", f"Stones laid: {stones}.", "status-line"))
    line = ui_text("p", road(), "mine-road")
    line.setAttribute("role", "img")
    line.setAttribute("aria-label", f"A road of {stones} stones leading to a flag")
    body.appendChild(line)
    days = exam_days_left()
    if days is not None and days >= 0:
        body.appendChild(ui_text("p", f"The flag is your exam, {days} day{'s' if days != 1 else ''} away.", "row-blurb"))
    else:
        body.appendChild(ui_text("p", "The flag is your exam. Set its date in the study planner to see how far off it "
                                 "is.", "row-blurb"))
    if not path_run.active:
        path_run.render(body)
        if path_run.done:
            body.appendChild(ui_text("p", f"Quest done: {path_run.right} of {len(path_run.items)} right. A new stone is "
                                     "down.", "status-line"))
        body.appendChild(ui_button("Start a three-minute quest", start_quest, "pathstones-start-button", "primary"))
        return
    path_run.render(body)


register_tool("path", "Path stones", "🪨", "Today", _render,
              note="Short quests that build a road. A right answer waters its plot; finishing lays the stone.",
              save=_save, load=_load)
