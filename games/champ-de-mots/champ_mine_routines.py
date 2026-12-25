"""Made for you: routines. R4-PN-5, Bedtime ten: the same ten questions in the same order every night, ending by itself,
with each night's count kept so the steady growth shows.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random
import zlib

from champ_extras import ui_button, ui_text
from champ_mine import Run, known_plots, plot_french, plot_question, register_tool, today_key, whole
from champ_model import state


def word_plots():
    """Every vocabulary and phrase plot, in course order."""
    return [p for p in state.plots if p.topic_type in ("vocab", "phrase")]


def questions_for(plots, rng=None, typed=False):
    """[(question, plot_id)] for these plots. Without `rng` each plot's question is seeded by its own id, so it is the
    same every time."""
    return [(plot_question(p, rng or random.Random(zlib.crc32(p.plot_id.encode("utf-8"))), typed=typed), p.plot_id)
            for p in plots]


# --- R4-PN-5: Bedtime ten ---------------------------------------------------

BEDTIME_SIZE = 10
BEDTIME_NIGHTS = 14
bedtime = {"ids": [], "nights": []}  # nights: [[date, right]] newest last
bedtime_run = Run("bedtime", "bedtime")


def choose_bedtime_ten():
    """Words already planted first (the shakiest ones), then the start of the course, ten in all; in course order."""
    words = word_plots()
    planted = sorted((p for p in words if p.last_reviewed is not None), key=lambda p: (p.ease_factor, p.sequence))
    chosen = planted[:BEDTIME_SIZE]
    chosen += [p for p in words if p not in chosen][: BEDTIME_SIZE - len(chosen)]
    order = {p.plot_id: index for index, p in enumerate(words)}
    return [p.plot_id for p in sorted(chosen, key=lambda p: order[p.plot_id])]


def _bedtime_done(run):
    today = today_key()
    bedtime["nights"] = [n for n in bedtime["nights"] if n[0] != today][-(BEDTIME_NIGHTS - 1):] + [[today, run.right]]


def start_bedtime():
    if not bedtime["ids"]:
        bedtime["ids"] = choose_bedtime_ten()
    return bedtime_run.start(questions_for([state.plots_by_id[i] for i in bedtime["ids"]]), _bedtime_done)


def new_bedtime_ten():
    bedtime["ids"] = choose_bedtime_ten()
    bedtime_run.clear()


def _save_bedtime():
    return {"ids": list(bedtime["ids"]), "nights": [list(n) for n in bedtime["nights"]]} if bedtime["ids"] else None


def _load_bedtime(raw):
    raw = raw if isinstance(raw, dict) else {}
    ids = known_plots(raw.get("ids"), BEDTIME_SIZE)
    bedtime["ids"] = ids if len(ids) == BEDTIME_SIZE else []
    nights = raw.get("nights")
    bedtime["nights"] = [
        [n[0][:20], whole(n[1], BEDTIME_SIZE)] for n in (nights if isinstance(nights, list) else [])
        if isinstance(n, list) and len(n) == 2 and isinstance(n[0], str)
    ][-BEDTIME_NIGHTS:]
    bedtime_run.clear()


def _render_bedtime(body):
    if bedtime_run.active:
        bedtime_run.render(body)
        return
    if bedtime_run.done:
        bedtime_run.render(body)
        body.appendChild(ui_text("p", f"That is the ten: {bedtime_run.right} of {BEDTIME_SIZE}. Bonne nuit.", "status-line"))
    else:
        body.appendChild(ui_button("Start the bedtime ten", start_bedtime, "bedtime-start-button", "primary"))
    if bedtime["ids"]:
        plots = [state.plots_by_id[i] for i in bedtime["ids"]]
        body.appendChild(ui_text("p", "Your ten: " + ", ".join(plot_french(p) for p in plots), "row-blurb"))
        stages = [p.stage for p in plots]
        grown = ", ".join(f"{stages.count(s)} {s}" for s in ("seed", "sprout", "budding", "blooming", "automated")
                          if s in stages)
        body.appendChild(ui_text("p", f"How they are growing: {grown}.", "dashboard-practice-row"))
    for date, right in reversed(bedtime["nights"][-7:]):
        body.appendChild(ui_text("p", f"{date}: {right} of {BEDTIME_SIZE}", "dashboard-practice-row"))
    if bedtime["ids"] and not bedtime_run.done:
        body.appendChild(ui_button("Choose a new ten", new_bedtime_ten, "bedtime-new-button"))


register_tool("bedtime", "Bedtime ten", "🛏️", "Today", _render_bedtime,
              note="The same ten, in the same order, every night. It ends by itself. A right answer waters its plot.",
              save=_save_bedtime, load=_load_bedtime)
