"""The village (L-5): four neighbours who each ask for one word or phrase per in-game day. A right answer raises that
friendship and adds to your practice score ('Village requests'); a wrong one just lets you try again. A short story line
opens at each friendship level (optional, with its own switch). No plot moves and nothing runs out.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random

from champ_growth import note_week_play
from champ_extras import register_extra, ui_button, ui_text
from champ_grading import check_question_answer
from champ_model import state
from champ_points import record_practice
from champ_qbuild import variants_for
from champ_questions import generate_question, wants_typed
from champ_quiz import render_question
from champ_rules import STAGE_SEED
from champ_util import pref_get, pref_set


PREF_STORY = "champ-village-story"
LEVELS = ((0, "New face"), (2, "Acquaintance"), (4, "Neighbour"), (7, "Friend"), (10, "Good friend"), (14, "Dear friend"))
# id -> (name, role, icon, weeks the requests come from, how the request is worded, story lines for levels 2 to 6)
NEIGHBOURS = {
    "baker": ("Camille", "the baker", "🥖", (19, 20), "“The oven is on. Could you fetch me this?”", (
        "Camille now saves you the end of the first loaf.",
        "Camille admits the sign over the door has been crooked for years, and likes it that way.",
        "Camille asks you to taste a new tart and listens to every word.",
        "You learn that Camille gets up at four so the street can have warm bread at seven.",
        "Camille gives you a small floury apron with your name stitched on it.",
    )),
    "postman": ("Sacha", "the postman", "📮", (1, 6, 7), "“I can't read this address. Can you help me with one word?”", (
        "Sacha starts waving from the far end of the lane.",
        "Sacha shows you the shortcut behind the church that saves five minutes and one hill.",
        "Sacha keeps a postcard from every village on the old round and lets you see them.",
        "Sacha tells you which letters are the happy ones: they are always a little fat.",
        "Sacha asks you to hold the bag for a whole morning. Nobody has been trusted with it before.",
    )),
    "vet": ("Dominique", "the vet", "🩺", (9, 10, 11), "“I am writing up a note about an owner. What is the French for this?”", (
        "Dominique introduces you to the clinic cat, who approves.",
        "Dominique explains that every goat in the valley has a nickname and lists them all.",
        "You help settle a nervous old dog simply by sitting nearby and talking.",
        "Dominique shows you the wall of drawings children have made of their pets.",
        "Dominique names the newest lamb after your farm.",
    )),
    "tailor": ("Charlie", "the tailor", "🧵", (16, 17, 18), "“A customer is waiting. Which of these do they mean?”", (
        "Charlie mends a hole in your gardening coat without being asked.",
        "Charlie lets you choose the thread colour, then pretends it was the obvious choice.",
        "Charlie shows you a jacket made forty years ago that still fits its owner.",
        "Charlie teaches you to sew on a button properly, twice, patiently.",
        "Charlie makes the scarecrow a waistcoat. It is extremely smart.",
    )),
}
NEIGHBOUR_ORDER = tuple(NEIGHBOURS)
village = {}        # neighbour id -> {"points": n, "day": the in-game day of the last request met}
village_visit = {"open": None, "question": None, "key": None, "note": ""}


def points_of(npc_id):
    return village.get(npc_id, {}).get("points", 0)


def level_of(points):
    """(level number from 1, its name, points needed for the next one or None)."""
    number = sum(1 for need, _name in LEVELS if points >= need)
    following = LEVELS[number][0] if number < len(LEVELS) else None
    return number, LEVELS[number - 1][1], following


def served_today(npc_id):
    return village.get(npc_id, {}).get("day") == state.current_day


def request_pool(npc_id):
    weeks = NEIGHBOURS[npc_id][3]
    plots = [p for s in weeks if state.is_row_unlocked(s) for p in state.row_plots(s) if p.topic_type in ("vocab", "phrase")]
    learning = [p for p in plots if p.stage != STAGE_SEED]
    return learning if len(learning) >= 6 else plots


def request_question(npc_id):
    """Today's request for this neighbour, the same however often it is asked for."""
    rng = random.Random(f"village-{npc_id}-{state.current_day}")
    pool = request_pool(npc_id)
    if not pool:
        return None
    plot = rng.choice(pool)
    wanted = [v for v in variants_for(plot) if v.startswith("en_to_fr")]
    typed = [v for v in wanted if v.endswith("_typed")]
    choice = [v for v in wanted if v.endswith("_choice")]
    variant = typed[0] if typed and wants_typed(plot) else (choice[0] if choice else None)
    return generate_question(plot, rng, variant=variant, format=None if variant else "choice")


def open_request(npc_id):
    if npc_id not in NEIGHBOURS or served_today(npc_id):
        return False
    question = request_question(npc_id)
    if question is None:
        return False
    village_visit.update({"open": npc_id, "question": question, "key": (npc_id, state.current_day), "note": ""})
    return True


def answer_request(given):
    npc_id, question = village_visit["open"], village_visit["question"]
    if npc_id is None or question is None or served_today(npc_id):
        return None
    correct = bool(check_question_answer(question, given))
    record_practice("village", correct)
    name = NEIGHBOURS[npc_id][0]
    if not correct:
        village_visit["note"] = f"Not quite. {name} waits while you have another go."
        return False
    asked = state.plots_by_id.get(question.get("plot_id"))
    if asked is not None:
        note_week_play(asked.sequence, "village")
    before = level_of(points_of(npc_id))[0]
    village[npc_id] = {"points": points_of(npc_id) + 1, "day": state.current_day}
    number, level, _next = level_of(points_of(npc_id))
    note = f"“Merci !” {question['answer']} is just what {name} needed. Friendship +1."
    if number > before:
        note += f" You are now: {level}."
    village_visit.update({"open": None, "question": None, "note": note})
    return True


def story_on():
    return pref_get(PREF_STORY, "1") != "0"


def set_story(on):
    pref_set(PREF_STORY, "1" if on else "0")


def story_lines(npc_id):
    return NEIGHBOURS[npc_id][5][: level_of(points_of(npc_id))[0] - 1]


def leave_request():
    village_visit.update({"open": None, "question": None, "note": ""})


def village_state():
    return {npc: dict(entry) for npc, entry in village.items() if entry["points"] > 0}


def load_village(raw):
    village.clear()
    leave_request()
    if not isinstance(raw, dict):
        return

    def whole(value):
        return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None

    for npc_id, entry in raw.items():
        if npc_id in NEIGHBOURS and isinstance(entry, dict):
            points, day = whole(entry.get("points")), whole(entry.get("day"))
            if points:
                village[npc_id] = {"points": min(points, 100_000), "day": day if day is not None else -1}


def _render_neighbour(body, npc_id):
    name, role, icon, weeks, wording, _story = NEIGHBOURS[npc_id]
    number, level, following = level_of(points_of(npc_id))
    body.appendChild(ui_text("h3", f"{icon} {name}, {role}", "recap-title"))
    more = f"{points_of(npc_id)} of {following} to the next level" if following is not None else "the top level"
    body.appendChild(ui_text("p", f"Friendship: {level} (level {number} of {len(LEVELS)}), {more}.", "dashboard-practice-row"))
    if story_on():
        for line in story_lines(npc_id):
            body.appendChild(ui_text("p", line, "row-blurb"))
    if village_visit["open"] == npc_id and village_visit["question"] is not None:
        body.appendChild(ui_text("p", wording, "practice-instruction"))
        render_question(body, village_visit["question"], f"village-{npc_id}", answer_request)
        body.appendChild(ui_button("Not now", leave_request, f"village-{npc_id}-leave-button"))
    elif served_today(npc_id):
        body.appendChild(ui_text("p", f"{name} has what they need for today. Press Next day for a new request.", "practice-note"))
    else:
        body.appendChild(ui_button(f"Hear {name}'s request", lambda n=npc_id: open_request(n), f"village-{npc_id}-ask-button",
                                   disabled=not request_pool(npc_id)))


def _render_body(body):
    body.appendChild(ui_text(
        "p", "Your neighbours each need one word or phrase a day. A right answer grows the friendship; a wrong one just lets "
        "you try again. Nothing expires.", "practice-note"))
    toggle = ui_button(f"Village story: {'shown' if story_on() else 'hidden'} (press to change)", lambda: set_story(not story_on()),
                       "village-story-button")
    toggle.setAttribute("aria-pressed", "true" if story_on() else "false")
    body.appendChild(toggle)
    if village_visit["note"]:
        note = ui_text("p", village_visit["note"], "status-line")
        note.id = "village-note"
        note.setAttribute("role", "status")
        body.appendChild(note)
    for npc_id in NEIGHBOUR_ORDER:
        _render_neighbour(body, npc_id)


register_extra("village", "The village", "🏘️", _render_body, on_close=leave_request)
