"""Voyage (L-3): a fixed route across France, one city at a time. Each city is a round of five questions from two or
three course weeks; four right clears it and sends a postcard home. Cities cleared unlock permanent perks (a hint that
removes two wrong choices, a second try). Every answer adds to your practice score ('Voyage') and a right one waters its
plot under the usual once-a-day rule. Nothing is timed, random rewards there are none, and a city can be tried again.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random

from champ_growth import note_week_play
from champ_extras import register_extra, ui_button, ui_text
from champ_grading import check_question_answer
from champ_model import state
from champ_points import record_practice
from champ_questions import generate_question
from champ_quiz import render_question
from champ_watering import water_plot


ROUND_QUESTIONS = 5
PASS_MARK = 4
# (city, the course weeks asked about), north to south and round to the west
CITIES = (
    ("Lille", (1, 2)), ("Amiens", (3, 4)), ("Paris", (5, 6)), ("Reims", (7, 8)), ("Strasbourg", (9, 10)),
    ("Dijon", (11, 12)), ("Lyon", (13, 14)), ("Marseille", (15, 16)), ("Montpellier", (17, 18)),
    ("Toulouse", (19, 20)), ("Bordeaux", (21, 22, 23)),
)
# cities cleared -> (perk kind, how many per city, its name)
PERKS = ((2, "hint", 1, "A hint in every city"), (4, "retry", 1, "A second try in every city"),
         (6, "hint", 2, "Two hints in every city"), (8, "retry", 2, "Two second tries in every city"))
VOYAGE_RNG = random.Random()
progress = {"cleared": 0, "best": {}}      # best: city number (from 0) -> most right in one round
leg = {"city": None, "number": 0, "right": 0, "hints": 0, "retries": 0, "question": None, "plot_id": None,
       "hidden": [], "note": "", "done": False, "asked": []}


def perk_count(kind):
    return max([count for need, k, count, _n in PERKS if k == kind and progress["cleared"] >= need] or [0])


def city_open(index):
    return 0 <= index < len(CITIES) and index <= progress["cleared"] and all(state.is_row_unlocked(s) for s in CITIES[index][1])


def city_pool(index):
    return [p for s in CITIES[index][1] for p in state.row_plots(s)]


def _next_question():
    pool = city_pool(leg["city"])
    plot = VOYAGE_RNG.choice([p for p in pool if p.plot_id not in leg["asked"]] or pool)
    leg["asked"].append(plot.plot_id)
    leg["plot_id"] = plot.plot_id
    leg["question"] = generate_question(plot, VOYAGE_RNG, format="choice")
    leg["hidden"] = []


def start_city(index):
    if not city_open(index):
        return False
    leg.update({"city": index, "number": 0, "right": 0, "hints": perk_count("hint"), "retries": perk_count("retry"),
                "note": "", "done": False, "asked": []})
    _next_question()
    return True


def use_hint():
    """Remove two wrong choices (one when only three are offered)."""
    question = leg["question"]
    if question is None or leg["hints"] <= 0 or question["mode"] != "choice":
        return False
    wrong = [c for c in question["choices"] if c != question["answer"] and c not in leg["hidden"]]
    drop = min(2, len(wrong) - 1)
    if drop <= 0:
        return False
    leg["hidden"].extend(VOYAGE_RNG.sample(wrong, drop))
    leg["hints"] -= 1
    return True


def answer_city(given):
    """Grade one pick. With a second try in hand a first miss only removes that choice. Returns True, False or None."""
    question = leg["question"]
    if question is None:
        return None
    correct = bool(check_question_answer(question, given))
    if not correct and leg["retries"] > 0:
        leg["retries"] -= 1
        leg["hidden"].append(given)
        leg["note"] = "Not that one. Your second try: pick again."
        return False
    record_practice("voyage", correct)
    if correct:
        sailed = state.plots_by_id.get(leg["plot_id"])
        water_plot(sailed)
        if sailed is not None:
            note_week_play(sailed.sequence, "voyage")
        leg["right"] += 1
        leg["note"] = "Right."
    else:
        leg["note"] = f"It was: {question['answer']}."
    leg["number"] += 1
    if leg["number"] >= ROUND_QUESTIONS:
        _finish()
    else:
        _next_question()
    return correct


def _finish():
    index = leg["city"]
    leg["question"], leg["done"] = None, True
    progress["best"][index] = max(progress["best"].get(index, 0), leg["right"])
    if leg["right"] >= PASS_MARK and index == progress["cleared"]:
        progress["cleared"] += 1


def leave_city():
    leg.update({"city": None, "question": None, "note": "", "done": False})


def stars():
    return sum(1 for score in progress["best"].values() if score >= ROUND_QUESTIONS)


def voyage_state():
    if not progress["cleared"] and not progress["best"]:
        return None
    return {"cleared": progress["cleared"], "best": {str(k): v for k, v in sorted(progress["best"].items())}}


def load_voyage(raw):
    progress["cleared"], progress["best"] = 0, {}
    leave_city()
    if not isinstance(raw, dict):
        return
    cleared = raw.get("cleared")
    if isinstance(cleared, int) and not isinstance(cleared, bool):
        progress["cleared"] = max(0, min(cleared, len(CITIES)))
    best = raw.get("best")
    for key, value in (best.items() if isinstance(best, dict) else ()):
        if isinstance(key, str) and key.isdecimal() and len(key) < 4 and int(key) < len(CITIES) and isinstance(value, int) \
                and not isinstance(value, bool) and 0 <= value <= ROUND_QUESTIONS:
            progress["best"][int(key)] = value


def _render_route(body):
    body.appendChild(ui_text(
        "p", f"Travel across France one city at a time. Each city asks {ROUND_QUESTIONS} questions; {PASS_MARK} right clears it "
        "and the road goes on. Nothing is timed and nothing is lost: try a city as often as you like.", "practice-note"))
    body.appendChild(ui_text("p", f"Postcards: {progress['cleared']} of {len(CITIES)}. Stars (all {ROUND_QUESTIONS} right): "
                             f"{stars()} of {len(CITIES)}.", "status-line"))
    for need, _kind, _count, name in PERKS:
        owned = progress["cleared"] >= need
        body.appendChild(ui_text("p", f"{'✓' if owned else '○'} {name}" + ("" if owned else f" (after {need} cities)"),
                                 "dashboard-practice-row"))
    for index, (city, weeks) in enumerate(CITIES):
        mark = " ★" if progress["best"].get(index, 0) >= ROUND_QUESTIONS else (" ✓" if index < progress["cleared"] else "")
        label = f"{index + 1}. {city} (weeks {weeks[0]} to {weeks[-1]}){mark}"
        body.appendChild(ui_button(label, lambda i=index: start_city(i), f"voyage-city-{index}-button",
                                   disabled=not city_open(index)))


def _render_leg(body):
    index = leg["city"]
    city = CITIES[index][0]
    body.appendChild(ui_text("h3", city, "recap-title"))
    if leg["note"]:
        note = ui_text("p", leg["note"], "status-line")
        note.id = "voyage-note"
        note.setAttribute("role", "status")
        body.appendChild(note)
    if not leg["done"]:
        body.appendChild(ui_text("p", f"Question {leg['number'] + 1} of {ROUND_QUESTIONS}. Right so far: {leg['right']}. Hints "
                                 f"{leg['hints']}, second tries {leg['retries']}.", "dashboard-practice-row"))
        if perk_count("hint"):
            body.appendChild(ui_button("Use a hint", use_hint, "voyage-hint-button", disabled=leg["hints"] <= 0))
        render_question(body, leg["question"], "voyage", answer_city, hidden_choices=leg["hidden"])
    else:
        passed = leg["right"] >= PASS_MARK
        body.appendChild(ui_text("p", f"{leg['right']} of {ROUND_QUESTIONS} right. " + (
            f"A postcard from {city} is in your collection." if passed else
            f"{PASS_MARK} are needed to move on; have another go whenever you like."), "status-line"))
        body.appendChild(ui_button("Try this city again", lambda i=index: start_city(i), "voyage-again-button"))
        if passed and city_open(index + 1):
            body.appendChild(ui_button(f"On to {CITIES[index + 1][0]}", lambda i=index + 1: start_city(i), "voyage-next-button",
                                       "primary"))
    body.appendChild(ui_button("Back to the route", leave_city, "voyage-route-button"))


def _render_body(body):
    if leg["city"] is None:
        _render_route(body)
    else:
        _render_leg(body)


register_extra("voyage", "Voyage", "🚂", _render_body,
               growth_note="Grows plots: a right answer waters that plot once a day, then nudges it.", on_close=leave_city)
