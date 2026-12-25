"""Base for the round-4 features (R4-SO / R4-PS): their saved fields, bonus hooks, once-a-second hooks and the page
bridge (ft_data / ft_action) that ft-core.js talks to. Each feature module registers into the tables here."""

import copy
import json

import sol_runstate as runstate
from sol_rules import PLANETS

state = {}  # saved field name -> value; only ever changed in place
# Per-device choices the page hands in, and what is open on screen (never saved). buy_step: 1, 10 or 0 (as many as I can).
prefs = {"buy_step": 1, "collapse_done": True, "expanded": set()}
_fields = {}  # name -> (default factory, cleaner, survives a prestige)
hooks = {}  # kind -> [(label, fn(planet) -> factor)]
tick_hooks = []  # fn(), about once a second
reset_hooks = []  # fn(planet), "Reset This World"
load_hooks = []  # fn(data), after the fields of a save have loaded
views = {}  # feature id -> (data fn, {action name: fn(argument)})


# --- saved fields ---------------------------------------------------------------------------------------------------
def field(name, default, clean, keep=True):
    """Declares a saved field. `clean(value)` returns a safe value or None; only non-default values are saved."""
    _fields[name] = (default, clean, keep)
    state[name] = default()


def load(data):
    for name, (default, clean, _keep) in _fields.items():
        value = data.get(name)
        value = None if value is None else clean(value)
        state[name] = default() if value is None else value
    for hook in load_hooks:
        hook(data)


def dump():
    return {name: copy.deepcopy(state[name]) for name, (default, _clean, _keep) in _fields.items() if state[name] != default()}


def on_prestige():
    for name, (default, _clean, keep) in _fields.items():
        if not keep:
            state[name] = default()


def on_world_reset(planet):
    for hook in reset_hooks:
        hook(planet)


# --- cleaners ----------------------------------------------------------------------------------------------------------
def is_int(value, low=0, high=10 ** 12):
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def is_number(value, low=0.0, high=1e300):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high


def clean_ids(known):
    """A list of known ids, without repeats."""
    def clean(value):
        if not isinstance(value, list):
            return None
        kept = []
        for item in value:
            if isinstance(item, str) and item in known and item not in kept:
                kept.append(item)
        return kept
    return clean


def clean_int(high=10 ** 12, low=0):
    return lambda value: value if is_int(value, low, high) else None


def clean_choice(choices):
    return lambda value: value if isinstance(value, str) and value in choices else None


def clean_true(value):
    return True if value is True else None


# --- bonuses -------------------------------------------------------------------------------------------------------------
def add_hook(kind, label, fn):
    hooks.setdefault(kind, []).append((label, fn))


def factors(kind, planet):
    """[(label, factor), ...] in effect for `planet`. A Scarcity Run is played without any of them."""
    if runstate._scarcity is not None:
        return []
    found = []
    for label, fn in hooks.get(kind, ()):
        value = fn(planet)
        if value != 1:
            found.append((label, value))
    return found


def factor(kind, planet):
    total = 1.0
    for _label, value in factors(kind, planet):
        total *= value
    return total


# --- the page bridge -----------------------------------------------------------------------------------------------------
def view(feature, data, **actions):
    views[feature] = (data, actions)


def on_campaign():
    """False while the worlds on screen are a copy (Scarcity Run, a trial run, Watch mode): nothing may be recorded."""
    return runstate._scarcity is None and not runstate._dry_run and not runstate.watch_active


def campaign_only(fn):
    """For the recorders: they do nothing on a copy of the game."""
    def guarded(*args):
        return fn(*args) if on_campaign() else None
    return guarded


# Features that only touch their own small board (or a display preference), so they stay usable on a copy.
SELF_CONTAINED = ("buy", "rescue", "stars", "coop")


def run_ticks():
    for hook in tick_hooks:
        hook()


def ft_data(feature):
    return json.dumps(views[feature][0]())


def ft_action(feature, action, argument=""):
    """Runs one action of a feature; returns {"ok": bool, "message": str} as JSON."""
    if runstate.watch_active:
        return json.dumps({"ok": False, "message": "Stop Watch mode first."})
    if runstate._scarcity is not None and feature not in SELF_CONTAINED:
        return json.dumps({"ok": False, "message": "Leave the Scarcity Run first: this belongs to your campaign."})
    result = views[feature][1][action](str(argument))
    if isinstance(result, str):
        result = {"ok": True, "message": result}
    elif result is None:
        result = {"ok": True, "message": ""}
    return json.dumps(result)


def refuse(message):
    return {"ok": False, "message": message}


def world_key(text):
    return text if text in PLANETS else None


# --- openings (R4-SO-11, R4-PS-9): which world is home, and which are open -------------------------------------------------
HOME_STARTS = {"mars": "Mars", "venus": "Venus"}  # openings that begin away from Earth
OPENINGS = (*HOME_STARTS, "express")
field("opening", str, clean_choice(OPENINGS), keep=False)
EXPRESS_RESEARCH_SHARE = 0.25  # of the normal price, first research level only


def home_world():
    """The world research is paid from."""
    return HOME_STARTS.get(state["opening"], "Earth")


def world_open(planet):
    """Can the player be on `planet`? Earth always, except in a Mars or Venus start before research has reached it."""
    if planet == "Earth" and state["opening"] not in HOME_STARTS:
        return True
    return planet in runstate.unlocked_bodies
