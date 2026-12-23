"""Z-3d2: the ghost of your best run (shared/ghost.py), drawn dashed on the acidity and fishing-yield graph.

The run with the most damage avoided on this device (the same number as "Best coastline saved", standard rules only)
keeps its fishing yield, one percentage per season, in a localStorage key. The NEXT page load draws it as a faint
dashed line behind the graph and says in words whether you are ahead of it; the line shown is the best run from before
this session started, so it never chases your own current line. Per browser, never in a save (saves load unchanged),
and custom-rule, Daily Tide, Harbor Trial and Charter runs neither become a ghost nor race one. "Show the ghost of my
best run" (under the graph) turns the line and the sentence off together; the choice lives in localStorage."""

import json

import ghost as ghost_lib
from js import document

import tide_runstate as runstate
from tide_bridge import _read_local_storage_item, _write_local_storage_item

GHOST_STORAGE_KEY = "tide-ghost-v1"
GHOST_PREF_KEY = "tide-ghost-on"
GHOST_MIN_SEASONS = 4
GHOST_LABEL = "your best run"


def _ghost_el(element_id):
    try:
        return document.getElementById(element_id)
    except KeyError:
        return None


def _clean_record(raw):
    """A stored best run ({"result": damage avoided, "trace": shared trace of fishing yield in percent}) or None."""
    if not isinstance(raw, dict):
        return None
    result = ghost_lib.clean_number(raw.get("result"))
    trace = ghost_lib.load(raw.get("trace"))
    if result is None or trace is None or not 0 <= result <= 100000:
        return None
    return {"result": result, "trace": trace}


def load_ghost_record():
    raw = _read_local_storage_item(GHOST_STORAGE_KEY)
    if not raw:
        return None
    try:
        return _clean_record(json.loads(raw))
    except (ValueError, TypeError):
        return None


runstate.ghost_best = load_ghost_record()      # the stored record, raised during play
runstate.ghost_baseline = runstate.ghost_best  # what this session races (fixed at page load)


def ghost_eligible():
    return not runstate.state.keeps_records_out()


def ghost_enabled():
    return _read_local_storage_item(GHOST_PREF_KEY) != "0"


def set_ghost_enabled(on):
    _write_local_storage_item(GHOST_PREF_KEY, "1" if on else "0")


def live_percent():
    """This run's fishing yield per resolved season, in percent (the ghost's unit)."""
    return [round(v * 100, 2) for v in runstate.state.fish_yield_history]


def maybe_update_ghost():
    """Called every render(): when this run's damage avoided is above the stored best, keep its fishing-yield path as the
    new best (the baseline on screen does not change until the next page load). True when something was stored."""
    state = runstate.state
    series = live_percent()
    if not ghost_eligible() or len(series) < GHOST_MIN_SEASONS:
        return False
    saved = ghost_lib.clean_number(state.damage_saved())
    if saved is None or saved <= 0 or (runstate.ghost_best is not None and saved <= runstate.ghost_best["result"]):
        return False
    recorder = ghost_lib.Recorder()
    for value in series:
        recorder.record(value)
    trace = recorder.trace("best run")
    if trace is None:
        return False
    runstate.ghost_best = {"result": saved, "trace": trace}
    _write_local_storage_item(GHOST_STORAGE_KEY, json.dumps(runstate.ghost_best))
    return True


def ghost_values(seasons):
    """The ghost's fishing yield as a 0..1 fraction for seasons 1..seasons (as many as it has), or None when there is no
    ghost to show (none stored, not eligible, or switched off)."""
    if runstate.ghost_baseline is None or not ghost_eligible() or not ghost_enabled():
        return None
    trace = runstate.ghost_baseline["trace"]
    return [ghost_lib.value_at(trace, i) / 100.0 for i in range(1, min(int(seasons), trace["turns"]) + 1)]


def ghost_sentence():
    """The shared one-line sentence ('Ghost: you are 4% ahead of your best run at season 7.'), '' with no ghost or no seasons."""
    series = live_percent()
    if runstate.ghost_baseline is None or not ghost_eligible() or not series:
        return ""
    result = ghost_lib.compare(series, runstate.ghost_baseline["trace"])
    if result is not None and result["status"] in ("ahead", "behind"):
        lead = round(result["lead"])
        result = dict(result, status="level", lead=0) if lead == 0 else dict(result, lead=lead)
    text = ghost_lib.summary(result, label=GHOST_LABEL, unit="%")
    return "Ghost: " + text[len("ghost: "):].replace(" turn ", " season ") + "."


def ghost_note_text():
    """The sentence under the graph: the shared comparison, or what the ghost is and how to get one."""
    if not ghost_eligible():
        return "Ghost: not used on custom-rule, daily, trial or charter runs, because those never count toward a best."
    baseline = runstate.ghost_baseline
    if baseline is None:
        return (f"Ghost: play {GHOST_MIN_SEASONS} or more seasons and your best run is kept here to race next time, "
                "one fishing-yield number per season.")
    return ghost_sentence() or (f"Ghost: your best run lasted {baseline['trace']['turns']} seasons "
                                f"({baseline['result']:.0f} damage avoided); it is compared with after every season.")


def ghost_svg(ghost_fractions, step, height, ghost_note=""):
    """The dashed ghost line for the graph (fishing yield on the same 0..1 scale as the live line), or ''."""
    if not ghost_fractions or len(ghost_fractions) < 2:
        return ""
    points = " ".join(f"{i * step:.1f},{height - min(1.0, max(0.0, v)) * height:.1f}" for i, v in enumerate(ghost_fractions))
    last_y = height - min(1.0, max(0.0, ghost_fractions[-1])) * height
    label_y = max(8.0, min(last_y - 3, height - 2))
    label_x = max(2.0, (len(ghost_fractions) - 1) * step - 2)
    title = f"<title>{ghost_note}</title>" if ghost_note else ""
    return (f'<g class="ghost-line" data-testid="ghost-line">{title}'
            f'<polyline points="{points}" class="ghost-polyline" fill="none" />'
            f'<text x="{label_x:.1f}" y="{label_y:.1f}" class="ghost-label" text-anchor="end">Ghost: best run</text></g>')


def render_ghost():
    note, wrap, toggle = _ghost_el("ghost-note"), _ghost_el("ghost-toggle-wrap"), _ghost_el("ghost-toggle")
    has_ghost = runstate.ghost_baseline is not None and ghost_eligible()
    if wrap is not None:
        wrap.hidden = not has_ghost
    if toggle is not None:
        toggle.checked = ghost_enabled()
    if note is not None:
        text = ghost_note_text() if (has_ghost and ghost_enabled()) or not ghost_eligible() else ""
        note.innerText = text
        note.hidden = not text
