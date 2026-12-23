"""The mock-exam simulator (L-8): a timed exam over a chosen range of weeks, built from the same topics as the weekly
proficiency tests. It ends with a predicted grade (an estimate from this one mock, never a promise), a per-topic breakdown and
a 'fix these three things' list. The countdown is the minigame-side clock; each answer is one practice-score entry ('Mock
exam'). Informational like the proficiency tests: it never touches a plot's schedule, and closing it loses nothing.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from js import document

import champ_minigames_clock as clock
from champ_catalog import CHAPTER_TITLES
from champ_extras import register_extra, ui_button, ui_text
from champ_grading import check_question_answer
from champ_model import state
from champ_points import record_practice
from champ_proficiency import PROFICIENCY_RNG, build_proficiency_test
from champ_util import _element


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

EXAM_CLOCK = "mockexam"
EXAM_QUESTIONS = 20
SECONDS_PER_QUESTION = 45
FIX_COUNT = 3
# lowest percentage -> label; an estimate from one mock, worded as a plain guide
GRADE_BANDS = ((85, "A"), (70, "B"), (55, "C"), (0, "keep going"))
RANGE_PRESETS = (
    ("Weeks 1 to 11 (FREN151)", 1, 11),
    ("Weeks 12 to 23 (FREN152)", 12, 23),
    ("The whole course", 1, 23),
)
exam = {"phase": "setup", "lo": 1, "hi": 11, "questions": [], "index": 0, "results": [], "result": None, "feedback": ""}


def predicted_grade(percent):
    for floor, label in GRADE_BANDS:
        if percent >= floor:
            return label
    return GRADE_BANDS[-1][1]


def weeks_in_range(lo, hi):
    return [seq for seq in range(min(lo, hi), max(lo, hi) + 1) if state.is_row_unlocked(seq)]


def build_mock_exam(lo, hi, rng=None, total=EXAM_QUESTIONS):
    """`total` questions drawn across the topics of every week from lo to hi: each entry carries its topic, week and question."""
    rng = PROFICIENCY_RNG if rng is None else rng
    entries = []
    weeks = weeks_in_range(lo, hi)
    per_week = max(3, -(-total // len(weeks))) if weeks else 0
    for sequence in weeks:
        for entry in build_proficiency_test(sequence, rng, length=per_week):
            entries.append({**entry, "sequence": sequence})
    rng.shuffle(entries)
    return entries[:total]


def exam_seconds(count):
    return count * SECONDS_PER_QUESTION


def start_exam(lo, hi):
    questions = build_mock_exam(lo, hi)
    if not questions:
        return False
    exam.update({"phase": "running", "lo": lo, "hi": hi, "questions": questions, "index": 0, "results": [],
                 "result": None, "feedback": ""})
    clock.clock_start(EXAM_CLOCK, exam_seconds(len(questions)))
    return True


def answer_exam(given):
    """Grade one answer; the exam moves on to the next question (a last answer finishes it)."""
    if exam["phase"] != "running" or exam["index"] >= len(exam["questions"]):
        return None
    entry = exam["questions"][exam["index"]]
    correct = bool(check_question_answer(entry["question"], given))
    record_practice("mockexam", correct)
    exam["results"].append({"topic_id": entry["topic_id"], "title": entry["topic_title"], "sequence": entry["sequence"],
                            "correct": correct})
    exam["index"] += 1
    if exam["index"] >= len(exam["questions"]):
        finish_exam()
    return correct


def finish_exam():
    """End the exam: questions never reached count as not answered (not correct), nothing is deducted for them."""
    seconds = clock.clock_stop(EXAM_CLOCK)
    exam["result"] = summarize(exam["questions"], exam["results"], seconds)
    exam["phase"] = "done"


def summarize(questions, results, seconds):
    total = len(questions)
    correct = sum(1 for r in results if r["correct"])
    percent = round(100 * correct / total) if total else 0
    topics = {}
    for entry in questions:
        topics.setdefault(entry["topic_id"], {"title": entry["topic_title"], "sequence": entry["sequence"], "correct": 0, "total": 0})
        topics[entry["topic_id"]]["total"] += 1
    for r in results:
        if r["correct"]:
            topics[r["topic_id"]]["correct"] += 1
    weak = sorted((t for t in topics.values() if t["correct"] < t["total"]),
                  key=lambda t: (t["correct"] / t["total"], -t["total"], t["sequence"], t["title"]))
    return {
        "correct": correct, "total": total, "answered": len(results), "percent": percent, "grade": predicted_grade(percent),
        "seconds": seconds, "topics": list(topics.values()), "fix": weak[:FIX_COUNT],
    }


def close_exam():
    clock.clock_stop(EXAM_CLOCK)
    exam.update({"phase": "setup", "questions": [], "index": 0, "results": [], "result": None})


def clock_text(seconds):
    return f"{seconds // 60}:{seconds % 60:02d}"


def _on_tick(finished):
    if finished:
        exam["result"] = summarize(exam["questions"], exam["results"], exam_seconds(len(exam["questions"])))
        exam["phase"] = "done"
        exam["feedback"] = "Time is up: the questions you had not reached count as not answered."
        render()
        return
    try:
        _element("mockexam-time-line").innerText = f"Time left: {clock_text(clock.clock_remaining(EXAM_CLOCK) or 0)}"
    except (KeyError, AttributeError):  # the fake page raises, a real page gives None
        pass


clock.clock_listen(EXAM_CLOCK, _on_tick)


def _range_selects(body):
    for label, field in (("From week", "lo"), ("To week", "hi")):
        wrapper = ui_text("label", f"{label} ", "settings-label")
        select = document.createElement("select")
        select.id = f"mockexam-{field}-select"
        for sequence in range(1, 24):
            option = document.createElement("option")
            option.value = str(sequence)
            option.innerText = f"{sequence}. {CHAPTER_TITLES.get(str(_chapter_of(sequence)), '')}".strip()
            select.appendChild(option)
        select.value = str(exam[field])
        select.setAttribute("aria-label", label)
        wrapper.appendChild(select)
        body.appendChild(wrapper)


def _chapter_of(sequence):
    for week in state.catalog["weeks"]:
        if week["sequence"] == sequence:
            return week["chapter"]
    return ""


def _set_range(lo, hi):
    exam["lo"], exam["hi"] = lo, hi


def _read_range():
    try:
        lo, hi = int(_element("mockexam-lo-select").value), int(_element("mockexam-hi-select").value)
    except (KeyError, ValueError, AttributeError):
        lo, hi = exam["lo"], exam["hi"]
    return min(lo, hi), max(lo, hi)


def _render_setup(body):
    body.appendChild(ui_text(
        "p", f"A timed mock exam: {EXAM_QUESTIONS} questions across the weeks you choose, about {SECONDS_PER_QUESTION} seconds each. "
        "At the end you get an estimated grade, a breakdown by topic and three things to fix. It never changes a plot's schedule, "
        "and you can close it at any time without losing anything.", "practice-note"))
    for label, lo, hi in RANGE_PRESETS:
        body.appendChild(ui_button(f"Start: {label}", lambda a=lo, b=hi: start_exam(a, b), f"mockexam-start-{lo}-{hi}-button"))
    body.appendChild(ui_text("p", "Or choose your own range:", "dashboard-practice-row"))
    _range_selects(body)
    body.appendChild(ui_button("Start my range", lambda: start_exam(*_read_range()), "mockexam-start-custom-button"))
    if exam["feedback"]:
        body.appendChild(ui_text("p", exam["feedback"], "status-line"))


def _render_running(body):
    entry = exam["questions"][exam["index"]]
    question = entry["question"]
    remaining = clock.clock_remaining(EXAM_CLOCK) or 0
    line = ui_text("p", f"Time left: {clock_text(remaining)}", "status-line")
    line.id = "mockexam-time-line"
    body.appendChild(line)
    body.appendChild(ui_text("p", f"Question {exam['index'] + 1} of {len(exam['questions'])}", "practice-context"))
    body.appendChild(ui_text("p", question["instruction"], "practice-instruction"))
    body.appendChild(ui_text("p", question["prompt"], "practice-prompt"))
    if question["mode"] == "typed":
        field = document.createElement("input")
        field.id = "mockexam-input"
        field.setAttribute("type", "text")
        field.setAttribute("aria-label", "Your answer")
        body.appendChild(field)
        body.appendChild(ui_button("Submit", lambda: answer_exam(_element("mockexam-input").value), "mockexam-submit-button", "primary"))
    else:
        for index, choice in enumerate(question["choices"]):
            body.appendChild(ui_button(choice, lambda c=choice: answer_exam(c), f"mockexam-choice-{index}", "choice"))
    body.appendChild(ui_button("Finish now (see my result)", finish_exam, "mockexam-finish-button"))


def result_lines(result):
    lines = [f"Score: {result['correct']} of {result['total']} ({result['percent']}%)."]
    if result["answered"] < result["total"]:
        lines.append(f"{result['total'] - result['answered']} question(s) were not reached and count as not answered.")
    lines.append(f"Estimated grade: {result['grade']} (a guide from this one mock, not a promise).")
    return lines


def _render_done(body):
    result = exam["result"]
    if exam["feedback"]:
        body.appendChild(ui_text("p", exam["feedback"], "status-line"))
    for line in result_lines(result):
        body.appendChild(ui_text("p", line, "status-line"))
    body.appendChild(ui_text("h3", "By topic", "recap-title"))
    for topic in result["topics"]:
        body.appendChild(ui_text("p", f"{topic['title']}: {topic['correct']} of {topic['total']}", "dashboard-practice-row"))
    body.appendChild(ui_text("h3", "Fix these three things", "recap-title"))
    if not result["fix"]:
        body.appendChild(ui_text("p", "Nothing to fix from this mock: every topic you were asked was right.", "row-blurb"))
    for topic in result["fix"]:
        body.appendChild(ui_text(
            "p", f"{topic['title']} (week {topic['sequence']}): {topic['correct']} of {topic['total']}. Water its plots with "
            "'Water options' and choose 'a topic'.", "dashboard-practice-row"))
    body.appendChild(ui_button("Take another mock", close_exam, "mockexam-again-button"))


def _render_body(body):
    if exam["phase"] == "running":
        _render_running(body)
    elif exam["phase"] == "done":
        _render_done(body)
    else:
        _render_setup(body)


def _on_close():
    close_exam()
    exam["feedback"] = ""


register_extra(
    "mockexam", "Mock exam", "📝", _render_body, on_close=_on_close,
    growth_note="Does not grow plots: a mock exam is informational, like the proficiency tests. It counts toward your practice score only.",
)
