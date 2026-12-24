"""Market day (L-2): one end-of-chapter stall fight per course chapter, over that chapter's words, grammar and sounds.
Three rounds, three lives, and a special attack earned by three right answers in a row. Each answer adds to your
practice score ('Market day') and a right one waters its plot under the usual once-a-day rule. Winning a chapter is
kept (it unlocks a plot skin and an achievement); losing costs nothing and you may try again straight away.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random

from champ_growth import note_week_play
from champ_achievements import market_wins
from champ_extras import register_extra, ui_button, ui_text
from champ_grading import check_question_answer
from champ_model import state
from champ_points import record_practice
from champ_questions import generate_question
from champ_quiz import render_question
from champ_watering import WATER_FULL, unlock_skin, water_plot


BOSS_HP = 12
BOSS_LIVES = 3
CHARGE_NEEDED = 3     # right answers in a row that ready the special attack
SPECIAL_DAMAGE = 3
ROUND_LABELS = ("Round 1: the words stall", "Round 2: the grammar stall", "Round 3: the last stall")
BOSS_RNG = random.Random()
fight = {"chapter": None, "hp": 0, "lives": 0, "charge": 0, "armed": False, "combo": 0, "best_combo": 0,
         "question": None, "plot_id": None, "outcome": None, "note": "", "watered": 0, "asked": []}


def chapters():
    """[(key, title, [week numbers])] in course order; a key is the chapter as text."""
    found = {}
    for row in state.rows:
        key = str(row.chapter)
        found.setdefault(key, (key, row.chapter_title, []))[2].append(row.sequence)
    return list(found.values())


def chapter_label(key, title):
    return f"{title}" if key == "Bridge" else f"Chapter {key}: {title}"


def chapter_open(key):
    return any(k == key and all(state.is_row_unlocked(s) for s in weeks) for k, _t, weeks in chapters())


def round_number(hp):
    """1, 2 or 3: the stall's strength falls a third at a time."""
    done = BOSS_HP - hp
    return min(3, 1 + done * 3 // BOSS_HP)


def round_plots(key, number):
    """The plots a round asks about: words and phrases, then grammar, then sounds (or everything when there are none)."""
    plots = [p for k, _t, weeks in chapters() if k == key for s in weeks for p in state.row_plots(s)]
    kinds = {1: ("vocab", "phrase"), 2: ("grammar",), 3: ("phonetic",)}[number]
    wanted = [p for p in plots if p.topic_type in kinds]
    return wanted or plots


def _next_question():
    pool = round_plots(fight["chapter"], round_number(fight["hp"]))
    fresh = [p for p in pool if p.plot_id not in fight["asked"]] or pool
    plot = BOSS_RNG.choice(fresh)
    fight["asked"].append(plot.plot_id)
    fight["plot_id"] = plot.plot_id
    fight["question"] = generate_question(plot, BOSS_RNG)


def start_fight(key):
    if not chapter_open(key):
        return False
    fight.update({"chapter": key, "hp": BOSS_HP, "lives": BOSS_LIVES, "charge": 0, "armed": False, "combo": 0,
                  "best_combo": 0, "outcome": None, "note": "", "watered": 0, "asked": []})
    _next_question()
    return True


def arm_special():
    """Spend a full charge: the next right answer hits harder. A wrong one keeps the charge spent."""
    if fight["question"] is None or fight["charge"] < CHARGE_NEEDED or fight["armed"]:
        return False
    fight["armed"] = True
    fight["charge"] = 0
    fight["note"] = f"Special attack ready: your next right answer hits for {SPECIAL_DAMAGE}."
    return True


def answer_stall(given):
    """Grade one answer. Returns True or False, or None when there is no question."""
    question = fight["question"]
    if question is None:
        return None
    correct = bool(check_question_answer(question, given))
    record_practice("market", correct)
    armed, fight["armed"] = fight["armed"], False
    if correct:
        fought = state.plots_by_id.get(fight["plot_id"])
        if fought is not None:
            note_week_play(fought.sequence, "market")
        if water_plot(state.plots_by_id.get(fight["plot_id"])) == WATER_FULL:
            fight["watered"] += 1
        damage = SPECIAL_DAMAGE if armed else 1
        fight["hp"] = max(0, fight["hp"] - damage)
        fight["combo"] += 1
        fight["best_combo"] = max(fight["best_combo"], fight["combo"])
        if not armed:
            fight["charge"] = min(CHARGE_NEEDED, fight["charge"] + 1)
        fight["note"] = "Special attack! " if armed else "Right. "
        fight["note"] += f"The stall loses {damage}."
    else:
        fight["combo"] = 0
        fight["charge"] = 0
        fight["lives"] -= 1
        fight["note"] = f"Not quite: it was {question['answer']}. You lose a life; the plot is unchanged."
    if fight["hp"] <= 0:
        _finish("won")
    elif fight["lives"] <= 0:
        _finish("lost")
    else:
        _next_question()
    return correct


def _finish(outcome):
    fight["outcome"] = outcome
    fight["question"] = None
    if outcome == "won":
        market_wins.add(fight["chapter"])
        unlock_skin("market")
        if len(market_wins) >= len(chapters()):
            unlock_skin("fete")


def leave_fight():
    fight.update({"chapter": None, "question": None, "outcome": None, "note": ""})


def load_market(raw):
    known = {key for key, _t, _w in chapters()}
    market_wins.clear()
    if isinstance(raw, list):
        market_wins.update(key for key in raw if isinstance(key, str) and key in known)
    leave_fight()


def _title_of(key):
    return next((chapter_label(k, t) for k, t, _w in chapters() if k == key), key)


def _render_list(body):
    body.appendChild(ui_text(
        "p", f"At the end of each chapter the market opens. Beat its stall with {BOSS_HP} hits before you lose "
        f"{BOSS_LIVES} lives; {CHARGE_NEEDED} right answers in a row ready a special attack worth {SPECIAL_DAMAGE}. "
        "Nothing is timed, and you can try again as often as you like.", "practice-note"))
    body.appendChild(ui_text("p", f"Markets won: {len(market_wins)} of {len(chapters())}. Your first win unlocks the "
                             "Market awning plot skin; winning all of them unlocks the Festival bunting (both in the Farm shop).",
                             "dashboard-practice-row"))
    for key, title, weeks in chapters():
        won = " (won ✓)" if key in market_wins else ""
        span = f"week {weeks[0]}" if len(weeks) == 1 else f"weeks {weeks[0]} to {weeks[-1]}"
        body.appendChild(ui_button(f"{chapter_label(key, title)}, {span}{won}", lambda k=key: start_fight(k),
                                   f"market-start-{key}-button", disabled=not chapter_open(key)))


def _render_fight(body):
    body.appendChild(ui_text("h3", _title_of(fight["chapter"]), "recap-title"))
    if fight["outcome"] is None:
        body.appendChild(ui_text("p", ROUND_LABELS[round_number(fight["hp"]) - 1], "practice-instruction"))
        status = ui_text("p", f"Stall strength {fight['hp']} of {BOSS_HP}. Lives {fight['lives']} of {BOSS_LIVES}. "
                         f"Combo {fight['combo']}. Special {fight['charge']} of {CHARGE_NEEDED}.", "status-line")
        status.id = "market-status"
        body.appendChild(status)
    if fight["note"]:
        note = ui_text("p", fight["note"], "status-line")
        note.id = "market-note"
        note.setAttribute("role", "status")
        body.appendChild(note)
    if fight["outcome"] is None:
        body.appendChild(ui_button("Special attack", arm_special, "market-special-button",
                                   disabled=fight["charge"] < CHARGE_NEEDED or fight["armed"]))
        render_question(body, fight["question"], "market", answer_stall)
    else:
        won = fight["outcome"] == "won"
        body.appendChild(ui_text(
            "p", "You won this market!" if won else "The stall holds out today. Nothing is lost: water a few plots or try again.",
            "status-line"))
        body.appendChild(ui_text("p", f"Best combo {fight['best_combo']}. Plots watered: {fight['watered']}.",
                                 "dashboard-practice-row"))
        body.appendChild(ui_button("Try again" if not won else "Fight it again", lambda k=fight["chapter"]: start_fight(k),
                                   "market-again-button", "primary"))
    body.appendChild(ui_button("All markets", leave_fight, "market-list-button"))


def _render_body(body):
    if fight["chapter"] is None:
        _render_list(body)
    else:
        _render_fight(body)


register_extra("market", "Market day", "🧺", _render_body,
               growth_note="Grows plots: a right answer waters that plot once a day, then nudges it.", on_close=leave_fight)
