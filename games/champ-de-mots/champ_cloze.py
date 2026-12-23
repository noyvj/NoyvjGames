"""Cloze stories (L-7): short paragraphs written from course vocabulary, easiest first, with gaps to fill by choosing among three
forms. Each gap is one practice-score entry ('Cloze stories'; a point for the right first try, nothing lost for a wrong
one); the story's English summary appears when it is finished. The words are in champ_cloze_data. Informational: no plot moves.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import re

from champ_cloze_data import STORIES
from champ_extras import register_extra, ui_button, ui_text
from champ_model import state
from champ_points import record_practice


MARKER = re.compile(r"\{(\d+)\}")
cloze = {"story": None, "gap": 0, "first_try": True, "firsts": [], "message": ""}


def story_available(story):
    return state.is_row_unlocked(story["sequence"])


def story_parts(story, filled, current):
    """The text as a list of (kind, text): 'text', 'done' (a filled gap), 'now' (the gap being asked) or 'later'."""
    parts, position = [], 0
    for match in MARKER.finditer(story["text"]):
        if match.start() > position:
            parts.append(("text", story["text"][position:match.start()]))
        number = int(match.group(1)) - 1
        if number < filled:
            parts.append(("done", story["gaps"][number]["answer"]))
        else:
            parts.append(("now" if number == current else "later", "____"))
        position = match.end()
    if position < len(story["text"]):
        parts.append(("text", story["text"][position:]))
    return parts


def open_story(index):
    if 0 <= index < len(STORIES) and story_available(STORIES[index]):
        cloze.update({"story": index, "gap": 0, "first_try": True, "firsts": [], "message": ""})
        return True
    return False


def choose(option):
    """Answer the current gap. A wrong choice only says so; the gap stays open. Returns True/False, None when nothing is open."""
    if cloze["story"] is None:
        return None
    story = STORIES[cloze["story"]]
    if cloze["gap"] >= len(story["gaps"]):
        return None
    gap = story["gaps"][cloze["gap"]]
    if option == gap["answer"]:
        record_practice("cloze", cloze["first_try"])
        cloze["firsts"].append(cloze["first_try"])
        cloze["gap"] += 1
        cloze["first_try"] = True
        cloze["message"] = ""
        return True
    cloze["first_try"] = False
    cloze["message"] = "Not that one. Read the sentence again and try another: nothing is lost."
    return False


def close_story():
    cloze.update({"story": None, "gap": 0, "first_try": True, "firsts": [], "message": ""})


def story_score():
    return sum(1 for first in cloze["firsts"] if first), len(cloze["firsts"])


def _story_line(story, filled, current):
    row = ui_text("p", "", "cloze-text")
    row.setAttribute("aria-label", "The story with its gaps")
    for kind, text in story_parts(story, filled, current):
        row.appendChild(ui_text("span", text, f"cloze-{kind}"))
    return row


def _render_list(body):
    body.appendChild(ui_text(
        "p", "Short stories written from the course words, easiest first. Fill each gap by choosing the right form. A wrong choice "
        "costs nothing and you can try again; each gap adds to your practice score.", "practice-note"))
    for index, story in enumerate(STORIES):
        enabled = story_available(story)
        label = f"{index + 1}. {story['title']} (up to week {story['sequence']})"
        body.appendChild(ui_button(label, lambda i=index: open_story(i), f"cloze-open-{story['id']}-button", disabled=not enabled))


def _render_story(body):
    story = STORIES[cloze["story"]]
    current = cloze["gap"]
    body.appendChild(ui_text("h3", story["title"], "recap-title"))
    body.appendChild(_story_line(story, current, current))
    if current < len(story["gaps"]):
        gap = story["gaps"][current]
        body.appendChild(ui_text("p", f"Gap {current + 1} of {len(story['gaps'])}: choose the right word.", "practice-instruction"))
        for index, option in enumerate(gap["options"]):
            body.appendChild(ui_button(option, lambda o=option: choose(o), f"cloze-option-{index}", "choice"))
        if cloze["message"]:
            message = ui_text("p", cloze["message"], "status-line")
            message.id = "cloze-message"
            body.appendChild(message)
    else:
        right, total = story_score()
        body.appendChild(ui_text("p", f"Story finished: {right} of {total} gaps right on the first try.", "status-line"))
        body.appendChild(ui_text("p", f"In English: {story['en']}", "practice-note"))
        following = cloze["story"] + 1
        if following < len(STORIES) and story_available(STORIES[following]):
            body.appendChild(ui_button("Next story", lambda: open_story(following), "cloze-next-button", "primary"))
    body.appendChild(ui_button("All stories", close_story, "cloze-list-button"))


def _render_body(body):
    if cloze["story"] is None:
        _render_list(body)
    else:
        _render_story(body)


register_extra("cloze", "Cloze stories", "📖", _render_body, on_close=close_story)
