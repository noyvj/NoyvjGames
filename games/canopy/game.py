"""Canopy — Deforestation & Carbon Sinks Game.

Runs in-browser via Pyodide. Milestone 1: grid of forest plots with a
state machine (PRESERVED/BARE/REPLANTING/RECOVERED) and click-driven
Clear/Replant actions. Milestone 2: passive standing value that compounds
the longer a plot stays PRESERVED/RECOVERED. Payout economics and soil
degradation land in later milestones.
"""

import importlib
import importlib.util
import sys
import types

import canopy_runstate as runstate

# ---------------------------------------------------------------------------
# File map: this file is the entry point and the wiring. Everything else lives in the modules named in
# _PART_NAMES, in dependency order (a module only imports from the ones before it). See "File map" in
# games/canopy/CLAUDE.md for what each one holds.
# ---------------------------------------------------------------------------
_PART_NAMES = (
    "canopy_runstate",
    "canopy_rules",
    "canopy_landrules",
    "canopy_worldvars",
    "canopy_helpers",
    "canopy_valuation",
    "canopy_records",
    "canopy_journal",
    "canopy_weather",
    "canopy_effects",
    "canopy_clearcut",
    "canopy_land",
    "canopy_plot",
    "canopy_forestlog",
    "canopy_rescue",
    "canopy_fog",
    "canopy_gridview",
    "canopy_carbon",
    "canopy_lifetime",
    "canopy_community",
    "canopy_layout",
    "canopy_stakeholders",
    "canopy_plotsheet",
    "canopy_regions",
    "canopy_summary",
    "canopy_labui",
    "canopy_achievements",
    "canopy_infopanels",
    "canopy_ghost",
    "canopy_charts",
    "canopy_realworld",
    "canopy_forecast",
    "canopy_tend",
    "canopy_challenge",
    "canopy_almanac",
    "canopy_contracts",
    "canopy_regrowth",
    "canopy_levels",
    "canopy_vault",
    "canopy_expedition",
    "canopy_gbstate",
    "canopy_survey",
    "canopy_hazards",
    "canopy_desktop",
    "canopy_activities",
    "canopy_puzzles",
    "canopy_places",
    "canopy_farmers",
    "canopy_runs",
    "canopy_tales",
    "canopy_session",
    "canopy_comfort",
    "canopy_sessionview",
    "canopy_savestate",
    "canopy_weekly",
    "canopy_renderer",
    "canopy_handlers_core",
    "canopy_handlers_panels",
    "canopy_handlers_extra",
    "canopy_handlers_modes",
    "canopy_loading",
    "canopy_tick",
    "canopy_setup",
)
# LZ-4: the Activities pack (modules.json). The page writes these files only after the first screen, so they are skipped
# here when absent and imported by load_activities(). Nothing outside the pack may import them.
_PACK_NAMES = ("canopy_activities", "canopy_puzzles", "canopy_places", "canopy_farmers", "canopy_runs", "canopy_tales")
_LIVE = frozenset(runstate.LIVE_NAMES)
_PARTS = []


def _adopt(part):
    """Every name the old single-file game.py had is still reachable as game.<name> (tests and the page use them)."""
    _PARTS.append(part)
    for name, value in vars(part).items():
        if not name.startswith("__") and name not in _LIVE:
            globals()[name] = value


for _name in _PART_NAMES:
    if _name not in _PACK_NAMES or importlib.util.find_spec(_name) is not None:
        _adopt(importlib.import_module(_name))
del _name

_held_events = []  # what happened before the pack arrived: (kind, plot index), so its counters miss nothing


def _hold_event(kind, index):
    if kind != "tick" and len(_held_events) < 200:
        _held_events.append((kind, index))


def activities_ready():
    return all(name in sys.modules for name in _PACK_NAMES)


if not activities_ready():
    event_listeners.append(_hold_event)


def load_activities():
    """Imports the pack once its files are in place, gives it the held events and redraws. Safe to call twice."""
    if _hold_event not in event_listeners:
        return activities_ready()
    parts = [importlib.import_module(name) for name in _PACK_NAMES]
    for part in parts:
        _adopt(part)
    event_listeners.remove(_hold_event)
    for kind, index in _held_events:
        for listener in event_listeners:
            listener(kind, index)
    del _held_events[:]
    runstate._previously_earned_ids |= _earned_snapshot()  # earned on an earlier visit: no second toast
    render()
    return True


class _GameModule(types.ModuleType):
    """game.total_income & co. live in canopy_runstate (they get replaced while playing), so reads go there; a write to
    any name copies to every module that holds the name, so monkeypatching a function or setting
    game.run_seed = "X" still changes what the code uses."""

    def __getattr__(self, name):
        if name in _LIVE:
            return getattr(runstate, name)
        raise AttributeError(f"module {self.__name__!r} has no attribute {name!r}")

    def __setattr__(self, name, value):
        if name in _LIVE:
            setattr(runstate, name, value)
            return
        for _part in _PARTS:
            if name in vars(_part):
                setattr(_part, name, value)
        super().__setattr__(name, value)

    def __dir__(self):
        return sorted(set(super().__dir__()) | _LIVE)


try:
    sys.modules[__name__].__class__ = _GameModule
except TypeError:  # a host without module subclassing: plain names still work, only the forwarding is lost
    pass
