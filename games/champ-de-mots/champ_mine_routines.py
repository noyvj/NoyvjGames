"""Made for you: routines. R4-PN-5, Bedtime ten: the same ten questions in the same order every night, ending by itself,
with each night's count kept so the steady growth shows.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random
import zlib

from champ_extras import ui_button, ui_text
from champ_mine import Run, known_plots, plot_french, plot_question, register_tool, today_key, whole
from champ_model import is_due, state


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


# --- R4-PN-6: Marathon plan -------------------------------------------------

STAGE_SIZE = 6
MARATHON_STAGES = (
    ("warm", "Warm-up", "words you know best"),
    ("new", "New words", "words you have not planted"),
    ("weak", "Weak words", "the ones that give you trouble"),
    ("test", "Mini test", "a mix of everything so far"),
)
marathon = {"day": "", "done": [], "stage": None}
marathon_run = Run("marathon", "marathon")


def hardness(plot):
    return (not plot.in_weeds, -plot.fail_run, not (plot.last_reviewed is not None and plot.correct_streak == 0),
            plot.ease_factor, plot.sequence, plot.plot_id)


def marathon_plots(stage, rng):
    words = word_plots()
    planted = [p for p in words if p.last_reviewed is not None]
    unplanted = [p for p in words if p.last_reviewed is None]
    if stage == "new":
        return unplanted[:STAGE_SIZE] or words[-STAGE_SIZE:]
    pool = planted if len(planted) >= STAGE_SIZE else words[:40]
    if stage == "warm":
        return sorted(pool, key=lambda p: (-p.ease_factor, -p.interval_days, p.sequence, p.plot_id))[:STAGE_SIZE]
    if stage == "weak":
        return sorted(pool, key=hardness)[:STAGE_SIZE]
    return rng.sample(pool, min(10, len(pool)))


def marathon_done():
    """The stages finished today."""
    return marathon["done"] if marathon["day"] == today_key() else []


def _stage_done(run):
    stage, today = marathon["stage"], today_key()
    done = marathon_done() + ([stage] if stage not in marathon_done() else [])
    marathon.update({"day": today, "done": done})


def start_stage(stage):
    if stage not in [s[0] for s in MARATHON_STAGES]:
        return False
    rng = random.Random()
    marathon["stage"] = stage
    return marathon_run.start(questions_for(marathon_plots(stage, rng), rng, typed=stage != "new"), _stage_done)


def _save_marathon():
    return {"day": marathon["day"], "done": list(marathon["done"])} if marathon["done"] else None


def _load_marathon(raw):
    raw = raw if isinstance(raw, dict) else {}
    done, day = raw.get("done"), raw.get("day")
    keys = [s[0] for s in MARATHON_STAGES]
    marathon["done"] = [k for k in keys if isinstance(done, list) and k in done]
    marathon["day"] = day[:20] if isinstance(day, str) else ""
    marathon["stage"] = None
    marathon_run.clear()


def _render_marathon(body):
    done = marathon_done()
    count = len(done)
    bar = ui_text("div", "", "mine-bar")
    bar.setAttribute("role", "progressbar")
    bar.setAttribute("aria-label", "Stages done today")
    bar.setAttribute("aria-valuemin", "0")
    bar.setAttribute("aria-valuemax", str(len(MARATHON_STAGES)))
    bar.setAttribute("aria-valuenow", str(count))
    fill = ui_text("span", "")
    fill.style.width = f"{100 * count // len(MARATHON_STAGES)}%"
    bar.appendChild(fill)
    body.appendChild(ui_text("p", f"{count} of {len(MARATHON_STAGES)} stages done today.", "status-line"))
    body.appendChild(bar)
    for key, name, about in MARATHON_STAGES:
        mark = "✓" if key in done else "○"
        body.appendChild(ui_button(f"{mark} {name}: {about}", lambda k=key: start_stage(k), f"marathon-{key}-button"))
    if marathon["stage"] == "new" and marathon_run.active:
        for _question, plot_id in marathon_run.items:
            plot = state.plots_by_id[plot_id]
            body.appendChild(ui_text("p", f"{plot_french(plot)}: {plot.items[0].get('en', '')}", "dashboard-practice-row"))
    marathon_run.render(body)
    if marathon_run.done:
        body.appendChild(ui_text("p", f"Stage finished: {marathon_run.right} of {len(marathon_run.items)} right.",
                                 "status-line"))
    if count == len(MARATHON_STAGES):
        body.appendChild(ui_text("p", "All four stages done today. Stretch your legs.", "status-line"))


register_tool("marathon", "Marathon plan", "🏃", "Today", _render_marathon,
              note="For a long session: four stages in any order, at your own pace. A right answer waters its plot.",
              save=_save_marathon, load=_load_marathon)


# --- R4-PN-29: half-listening review -----------------------------------------

HALF_SIZE = 8
half_run = Run("halflisten", "halflisten", pause=True)


def half_plots(rng):
    """Due words you have planted, filled up with others you have, then the start of the course."""
    words = word_plots()
    planted = [p for p in words if p.last_reviewed is not None]
    due = [p for p in planted if is_due(p, state.current_day)]
    chosen = rng.sample(due, min(HALF_SIZE, len(due)))
    for pool in (planted, words[:30]):
        rest = [p for p in pool if p not in chosen]
        chosen += rng.sample(rest, min(HALF_SIZE - len(chosen), len(rest)))
    return chosen


def start_half():
    rng = random.Random()
    return half_run.start(questions_for(half_plots(rng), rng, typed=False))


def _render_half(body):
    half_run.render(body)
    if half_run.active:
        body.appendChild(ui_button("Stop here", half_run.clear, "halflisten-stop-button"))
        return
    if half_run.done:
        body.appendChild(ui_text("p", f"{half_run.right} of {len(half_run.items)}. That will do.", "status-line"))
    body.appendChild(ui_button("Start a slow one", start_half, "halflisten-start-button", "primary"))


register_tool("half", "Half-listening review", "🎧", "Today", _render_half,
              note="For class or when half asleep: one tap per question, no typing, no combos, and it waits for you.",
              load=lambda raw: half_run.clear())
