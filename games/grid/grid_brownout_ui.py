"""R4-PG-12 Brownout City: the panel."""

import grid_runstate as runstate
from grid_book import book_get, book_set
from grid_brownout import DISTRICTS, ENDINGS, NIGHTS, dark_counts, ending_for, is_lit, load_of
from grid_deck import btn, panel, para

_pick = {"mask": 0, "night": -1}


def _mask():
    night = len(runstate.state.brownout)
    if _pick["night"] != night:
        _pick.update(mask=0, night=night)
    return _pick["mask"]


def _seen():
    return [e for e in ENDINGS if book_get(f"end:brownout:{e}")]


def brownout_body():
    masks = runstate.state.brownout
    out = para(f"An invented city, a hard winter and a ration order: eight nights. Endings seen: {len(_seen())} of "
               f"{len(ENDINGS)}.")
    if masks:
        last = NIGHTS[len(masks) - 1]
        out += para(f"Night {len(masks)}, {last[2]}: {last[4] if is_lit(masks[-1], last[1]) else last[5]}", "callout")
    ending = ending_for(masks)
    if ending:
        title, text = ENDINGS[ending]
        counts = dark_counts(masks)
        out += f"<h4>Ending: {title}</h4>" + para(text)
        out += para("Dark nights: " + ", ".join(f"{d[1]} {counts[d[0]]}" for d in DISTRICTS) + ".", "status-line")
        return out + btn("brownout-reset", "Live the eight nights again")
    supply, _district, speaker, words, _lit, _dark = NIGHTS[len(masks)]
    mask = _mask()
    out += f"<h4>Night {len(masks) + 1} of {len(NIGHTS)}</h4>" + para(f"{speaker}: {words}")
    counts = dark_counts(masks)
    for index, (_key, name, draw) in enumerate(DISTRICTS):
        on = bool(mask >> index & 1)
        over = not on and load_of(mask) + draw > supply
        label = f"{'✔ ' if on else ''}{name}: draws {draw}" + (f" (dark {counts[_key]} night(s) so far)" if masks else "")
        out += '<div class="deck-row">' + btn("brownout-toggle", label, index, pressed=on, disabled=over) + "</div>"
    out += para(f"Power tonight: {load_of(mask)} of {supply} used. Districts left off stay dark.", "status-line")
    out += btn("brownout-night", "Throw the switches")
    if masks:
        out += " " + btn("brownout-reset", "Start over")
    return out


def _toggle(arg, value):
    mask = _mask() ^ (1 << int(arg))
    night = len(runstate.state.brownout)
    if night < len(NIGHTS) and load_of(mask) <= NIGHTS[night][0]:
        _pick["mask"] = mask


def _night(arg, value):
    state = runstate.state
    if len(state.brownout) >= len(NIGHTS):
        return False
    state.brownout = state.brownout + [_mask()]
    ending = ending_for(state.brownout)
    if ending:
        book_set(f"end:brownout:{ending}", 1)
    return True


def _reset(arg, value):
    runstate.state.brownout = []
    _pick.update(mask=0, night=-1)
    return True


panel("brownout-panel", "deck-play", "Brownout City (story)", brownout_body,
      actions={"brownout-toggle": _toggle, "brownout-night": _night, "brownout-reset": _reset})
