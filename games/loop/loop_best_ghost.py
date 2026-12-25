"""Z-3d1: the ghost of your best chain (shared/ghost.py): one circular-share number per cycle, drawn faint and dashed on the
Past chains graph.

The chain whose score peaked highest on this device keeps its circular share per cycle (in percent, one number per cycle,
thinned to at most 120 numbers by the shared recorder) in its own localStorage key. The NEXT page load draws it as a faint
dashed labelled line behind the other lines of the Past chains graph and says in words whether you are ahead of it; the line
shown is the best chain from before this session started, so it never chases your own current line. Per browser, never in a
save (saves load unchanged). An assisted chain (H-8) or a custom-rules chain (H-2) neither becomes a ghost nor races one.
"Show the ghost of my best chain" (under the graph) turns line and sentence off together; the choice lives in localStorage.
This is separate from the friend's-run ghost of GH-28 (`loop_ghost_codes.py`), which is a pasted code."""

import json

import ghost as ghost_lib
from js import document
from pyodide.ffi import create_proxy

import loop_runstate as runstate
from loop_bridge import _window

BEST_GHOST_KEY = "loop-best-ghost-v1"
BEST_GHOST_PREF_KEY = "loop-best-ghost-on"
BEST_GHOST_MIN_CYCLES = 4
BEST_GHOST_LABEL = "your best chain"


def _storage_get(key):
    window = _window()
    if window is None:
        return None
    try:
        return window.localStorage.getItem(key)
    except Exception:  # noqa: BLE001 -- storage can be blocked
        return None


def _storage_set(key, value):
    window = _window()
    if window is None:
        return
    try:
        window.localStorage.setItem(key, value)
    except Exception:  # noqa: BLE001 -- the ghost then simply lasts for this visit
        pass


def _clean_record(raw):
    """A stored best chain ({"result": score, "trace": shared trace in percent}) or None if anything in it is unreadable."""
    if not isinstance(raw, dict):
        return None
    result = ghost_lib.clean_number(raw.get("result"))
    trace = ghost_lib.load(raw.get("trace"))
    if result is None or trace is None or not -1e9 <= result <= 1e9:
        return None
    if any(not 0 <= v <= 100 for v in trace["values"]):
        return None
    return {"result": result, "trace": trace}


def load_best_ghost_record():
    raw = _storage_get(BEST_GHOST_KEY)
    if not raw:
        return None
    try:
        return _clean_record(json.loads(raw))
    except (ValueError, TypeError):
        return None


runstate.best_ghost = load_best_ghost_record()           # the stored record, raised during play
runstate.best_ghost_baseline = runstate.best_ghost       # what this session races (fixed at page load)


def best_ghost_eligible():
    chain = runstate.chain
    return not chain.assist_used and chain.auto_tier == 0 and not chain.is_custom() and not chain.lab_used() and chain.puzzle is None


def best_ghost_enabled():
    return _storage_get(BEST_GHOST_PREF_KEY) != "0"


def maybe_update_best_ghost():
    """Called every render(): when this chain's score is above the stored best, keep its path as the new best (the baseline
    on screen does not change until the next page load)."""
    chain = runstate.chain
    log = chain.circular_fraction_log
    if runstate.watch_active or not best_ghost_eligible() or len(log) < BEST_GHOST_MIN_CYCLES:
        return False
    score = ghost_lib.clean_number(chain.score())
    if score is None or score <= 0 or (runstate.best_ghost is not None and score <= runstate.best_ghost["result"]):
        return False
    recorder = ghost_lib.Recorder()
    for fraction in log:
        recorder.record(fraction * 100.0)
    trace = recorder.trace("best chain")
    if trace is None:
        return False
    runstate.best_ghost = {"result": score, "trace": trace}
    _storage_set(BEST_GHOST_KEY, json.dumps(runstate.best_ghost))
    return True


def best_ghost_curve():
    """The ghost's circular share (0 to 1) for each of its cycles, for the Past chains graph, or None."""
    if runstate.best_ghost_baseline is None or not best_ghost_eligible() or not best_ghost_enabled():
        return None
    trace = runstate.best_ghost_baseline["trace"]
    return [ghost_lib.value_at(trace, i) / 100.0 for i in range(1, trace["turns"] + 1)]


def best_ghost_sentence():
    """The shared one-line sentence ('Ghost: you are 4 points ahead of your best chain at cycle 7.'), '' with no ghost or no cycles."""
    log = runstate.chain.circular_fraction_log
    if runstate.best_ghost_baseline is None or not best_ghost_eligible() or not log:
        return ""
    result = ghost_lib.compare([f * 100.0 for f in log], runstate.best_ghost_baseline["trace"])
    if result is not None and result["status"] in ("ahead", "behind"):
        lead = round(result["lead"])
        result = dict(result, status="level", lead=0) if lead == 0 else dict(result, lead=lead)
    text = ghost_lib.summary(result, label=BEST_GHOST_LABEL, unit=" points")
    return "Ghost: " + text[len("ghost: "):].replace(" turn ", " cycle ") + "."


def best_ghost_note_text():
    """The sentence under the graph: the shared comparison, or what the ghost is and how to get one."""
    if not best_ghost_eligible():
        return "Ghost: not used on an assisted or custom-rules chain, or a landfill start, because those never count toward a best."
    baseline = runstate.best_ghost_baseline
    if baseline is None:
        return (f"Ghost: run {BEST_GHOST_MIN_CYCLES} or more cycles and your best chain is kept here to race next time, "
                "one circular-share number per cycle.")
    return best_ghost_sentence() or (f"Ghost: your best chain ran {baseline['trace']['turns']} cycles "
                                     f"(score {baseline['result']:.0f}); it is compared with after every cycle.")


def build_best_ghost_controls():
    """Builds the sentence and the switch once, right after the Past chains graph (index.html has no room for them)."""
    chart = document.getElementById("past-chains-chart")
    note = document.createElement("p")
    note.id = "best-ghost-note"
    note.className = "comparison-message best-ghost-note"
    note.setAttribute("role", "status")
    note.hidden = True
    wrap = document.createElement("label")
    wrap.id = "best-ghost-toggle-wrap"
    wrap.className = "best-ghost-toggle-label"
    wrap.hidden = True
    box = document.createElement("input")
    box.id = "best-ghost-toggle"
    box.setAttribute("type", "checkbox")
    box.checked = True
    words = document.createElement("span")
    words.innerText = "Show the ghost of my best chain"
    wrap.appendChild(box)
    wrap.appendChild(words)
    chart.after(note, wrap)
    return box


def wire_best_ghost(on_change):
    build_best_ghost_controls().addEventListener("change", create_proxy(on_change))


def render_best_ghost():
    note = document.getElementById("best-ghost-note")
    wrap = document.getElementById("best-ghost-toggle-wrap")
    toggle = document.getElementById("best-ghost-toggle")
    has_ghost = runstate.best_ghost_baseline is not None and best_ghost_eligible()
    wrap.hidden = not has_ghost
    toggle.checked = best_ghost_enabled()
    text = best_ghost_note_text() if has_ghost and best_ghost_enabled() else ""
    note.innerText = text
    note.hidden = not text


def on_toggle_best_ghost_pref(on):
    _storage_set(BEST_GHOST_PREF_KEY, "1" if on else "0")
