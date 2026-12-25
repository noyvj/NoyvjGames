"""R4-PG-1: the control room terminal. Typed commands press the same handlers the buttons use, so it is only a second
way to play: nothing here has rules of its own."""

import grid_runstate as runstate
from grid_deck import esc, panel
from grid_handlers_play import _make_build_handler, _make_maintain_handler, _make_retire_handler, on_advance_round
from grid_rules import PLANT_LABEL, PLANT_TYPES

ALIASES = {"batteries": "battery", "storage": "battery", "nukes": "nuclear", "nuke": "nuclear", "panels": "solar",
           "turbine": "wind", "turbines": "wind", "dam": "hydro"}
VERBS = ("build", "retire", "maintain", "advance", "cost", "status", "help", "clear")
REPEAT_MAX = 20
LOG_MAX = 40
HELP = ("build <plant> [n] | retire <plant> | maintain <plant> | advance [n] | cost <plant> | status | clear. "
        "Plants: " + ", ".join(PLANT_TYPES) + ".")
_log = ["GRID CONTROL. Type help for the commands."]
_typed = {"text": ""}


def parse_command(line):
    """(verb, plant or None, count) or (None, reason, 0)."""
    words = str(line).strip().lower().split()
    if not words:
        return None, "Type a command, or help.", 0
    verb = words[0]
    if verb not in VERBS:
        return None, f"Unknown command: {verb}. Type help.", 0
    rest = words[1:]
    plant = None
    if verb in ("build", "retire", "maintain", "cost"):
        if not rest:
            return None, f"{verb} needs a plant, for example: {verb} solar.", 0
        plant = ALIASES.get(rest[0], rest[0])
        if plant not in PLANT_TYPES:
            return None, f"No plant called {rest[0]}.", 0
        rest = rest[1:]
    count = 1
    if rest:
        if not rest[0].isdigit() or int(rest[0]) < 1 or len(rest) > 1:
            return None, "The last word can only be a number of times, for example: build solar 2.", 0
        count = min(REPEAT_MAX, int(rest[0]))
    return verb, plant, count


def _status():
    state = runstate.state
    fleet = ", ".join(f"{PLANT_LABEL[t]} {state.plant_counts[t]}" for t in PLANT_TYPES if state.plant_counts[t]) or "none"
    return (f"Round {state.round_number}. Funds {state.funds:.0f}. Capacity {state.total_capacity():.0f} of "
            f"{state.demand:.0f} demand. Plants: {fleet}.")


def run_command(line):
    """Run one typed line and return the reply."""
    verb, plant, count = parse_command(line)
    if verb is None:
        return plant
    state = runstate.state
    if verb == "help":
        return HELP
    if verb == "status":
        return _status()
    if verb == "clear":
        _log.clear()
        return "Cleared."
    if verb == "cost":
        return f"{PLANT_LABEL[plant]}: build {state.plant_cost(plant):.0f}, maintain {state.maintenance_cost(plant):.0f}."
    if verb == "advance":
        for _ in range(count):
            on_advance_round()
        return f"Advanced {count} round(s). " + _status()
    make = {"build": _make_build_handler, "retire": _make_retire_handler, "maintain": _make_maintain_handler}[verb]
    done = 0
    for _ in range(count):
        before = (dict(runstate.state.plant_counts), runstate.state.funds, runstate.state.plant_age[plant])
        make(plant)(None)
        if before == (dict(runstate.state.plant_counts), runstate.state.funds, runstate.state.plant_age[plant]):
            break
        done += 1
    if not done:
        asks = verb == "retire" and runstate.state.plant_counts[plant] == 1
        return ("Confirm on screen to retire your last one." if asks
                else f"Could not {verb} {plant}: check funds and what is standing.")
    past = {"build": "Built", "retire": "Retired", "maintain": "Maintained"}[verb]
    return f"{past} {PLANT_LABEL[plant]} x{done}. " + _status()


def terminal_body():
    lines = "".join(f"<div>{esc(line)}</div>" for line in _log[-LOG_MAX:])
    return f'<div class="deck-terminal" role="log" aria-label="Terminal output">{lines}</div>'


def _type(arg, value):
    _typed["text"] = value


def _run(arg, value):
    line = (value or _typed["text"]).strip()
    if not line:
        return False
    _typed["text"] = ""
    _log.append("> " + line[:80])
    _log.append(run_command(line))
    del _log[:-LOG_MAX]
    box = _input()
    if box is not None:
        box.value = ""
    return False  # the handlers it pressed already did their own bookkeeping


def _input():
    from js import document  # noqa: PLC0415
    query = getattr(document, "querySelector", None)
    return query('#terminal-panel input[data-field="command"]') if query else None


panel("terminal-panel", "deck-play", "Control room terminal", terminal_body,
      static=('<input type="text" data-field="command" data-enter="terminal-run" maxlength="80" autocomplete="off" '
              'spellcheck="false" aria-label="Terminal command" placeholder="build solar 2">'
              '<button type="button" class="secondary" data-action="terminal-run">Run</button>'),
      actions={"field:command": _type, "terminal-run": _run})
