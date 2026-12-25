"""R4-PG-28 the household story: the panel and its notice."""

import grid_runstate as runstate
from grid_book import book_get, book_set
from grid_deck import btn, notice, panel, para
from grid_family import CHAPTERS, CHAPTER_EVERY, FAMILY_ENDINGS, chapter_due, family_ending, grid_line, mood


@notice
def family_notice():
    if runstate.state.family and chapter_due(runstate.state) is not None:
        return btn("open-panel", "The family has news", "family-panel")
    return ""


def family_body():
    state = runstate.state
    seen = sum(1 for i in range(len(FAMILY_ENDINGS)) if book_get(f"end:family:{i}"))
    out = para(f"One family, six chapters, one every {CHAPTER_EVERY} rounds. Your choices shape their winter; they "
               f"change nothing in your grid. Endings seen: {seen} of {len(FAMILY_ENDINGS)}.")
    if state.family:
        last = CHAPTERS[len(state.family) - 1]
        out += para(last[2][state.family[-1]][3], "status-line")
    ending = family_ending(state.family)
    if ending is not None:
        title, text = FAMILY_ENDINGS[ending]
        return out + f"<h4>Ending: {title}</h4>" + para(text) + btn("family-reset", "Live their winter again")
    index = chapter_due(state)
    if index is None:
        return out + para(f"The next chapter arrives at round {CHAPTER_EVERY * (len(state.family) + 1)}.")
    title, scene, choices = CHAPTERS[index]
    warmth, savings = mood(state.family)
    out += f"<h4>Chapter {index + 1}: {title}</h4>" + para(scene) + para(grid_line(state), "status-line")
    out += para(f"At home: warmth {warmth:+d}, savings {savings:+d}.")
    for number, choice in enumerate(choices):
        out += '<div class="deck-row">' + btn("family-choose", choice[0], number) + "</div>"
    return out


def _choose(arg, value):
    state = runstate.state
    index = chapter_due(state)
    if index is None or not 0 <= int(arg) < len(CHAPTERS[index][2]):
        return False
    state.family = state.family + [int(arg)]
    ending = family_ending(state.family)
    if ending is not None:
        book_set(f"end:family:{ending}", 1)
    return True


def _reset(arg, value):
    runstate.state.family = []
    return True


panel("family-panel", "deck-play", "A household story", family_body,
      actions={"family-choose": _choose, "family-reset": _reset})
