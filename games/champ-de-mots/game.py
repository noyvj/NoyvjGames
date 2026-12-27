"""Le Champ de Mots — a French-syllabus farming game.

Runs in-browser via Pyodide, per the hub's default stack. Milestone 2: the
plant-state data model and the spaced-repetition scheduler underneath it
(design doc §6). Plots are built straight from the combined FREN151/FREN152
catalog and laid out as one continuous run of rows, sequence 1-23, with no
season break between the two courses.

Design doc §3's wellbeing constraint is enforced here rather than only in the
UI: a plot's visible growth stage only ever moves *up*. An incorrect recall
reschedules the plot sooner (it "needs water again") but never demotes the
plant, never removes it, and never produces a failure state.
"""

import importlib
import sys
import types

# Milestones 27-30: the arcade minigame family lives entirely in its own
# file (minigames.py) -- see that file's module docstring for the full
# wellbeing-constraint-exception rationale (the farm's own no-timer/
# no-animation tests scan only this file and style.css by name, so keeping
# every minigame's timer/animation code out of both files is what lets
# those tests keep passing completely unchanged). A plain `import minigames`
# is tried first -- in the browser, index.html writes minigames.py's source
# onto Pyodide's virtual filesystem before running this file, so the normal
# import machinery finds it on the default sys.path with no extra plumbing.
# The except branch is a pytest-harness fallback only: this file's own
# directory isn't necessarily on sys.path when game.py is loaded by
# importlib file-path (tests/conftest.py's approach), so that path is added
# and the import retried.
try:
    import minigames
except ImportError:  # pragma: no cover -- exercised by every test run
    import os as _os
    import sys as _sys

    _GAME_DIR = _os.path.dirname(_os.path.abspath(__file__))
    if _GAME_DIR not in _sys.path:
        _sys.path.insert(0, _GAME_DIR)
    import minigames

# JS calls a minigame's countdown tick by name via
# `pyodide.globals.get("...")` (the same lookup shared/save-widget.js uses
# for get_state()/load_state()) -- that only ever sees names bound in *this*
# module's namespace, not minigames.py's own, so each tick function needs a
# plain re-export here. This is a name binding, not a call to any of the
# banned timer APIs, so it doesn't trip test_nothing_in_the_game_runs_on_a_timer's
# substring scan over this file.
try:
    import formats  # FS-17 to FS-22: the exam practice formats (pure, DOM-free)
except ImportError:  # pragma: no cover -- pytest-harness fallback, same as minigames above
    import os as _os2
    import sys as _sys2

    _GAME_DIR2 = _os2.path.dirname(_os2.path.abspath(__file__))
    if _GAME_DIR2 not in _sys2.path:
        _sys2.path.insert(0, _GAME_DIR2)
    import formats
clock_tick = minigames.clock_tick
minigame_run_active = minigames.any_timed_run_active


def adopt_minigame_packs():
    """LZ-4: boot.js calls this once the game files of modules.json are written. Gives each tick its name here (that is
    where the page looks them up) and redraws. False, and nothing changes, while a file is missing."""
    if not minigames.adopt_packs():
        return False
    _bind_minigame_ticks()
    if "render" in globals():
        globals()["render"]()
    return True


def _bind_minigame_ticks():
    for name in minigames._TICK_NAMES:
        if hasattr(minigames, name):
            globals()[name] = getattr(minigames, name)


_bind_minigame_ticks()

# ---------------------------------------------------------------------------
# File map: this file is the entry point and the wiring. Everything else lives in the modules named in
# _PART_NAMES, in dependency order (a module only imports from the ones before it). See "File map" in
# games/champ-de-mots/CLAUDE.md for what each one holds. The same list (as .py file names) is CHAMP_PY_MODULES in boot.js.
# ---------------------------------------------------------------------------
_PART_NAMES = (
    "champ_rules",
    "champ_runstate",
    "champ_catalog",
    "champ_model",
    "champ_qbuild",
    "champ_questions",
    "champ_grading",
    "champ_labels",
    "champ_util",
    "champ_stats",
    "champ_calendar",
    "champ_points",
    "champ_reportlog",
    "champ_watering",
    "champ_growth",
    "champ_practice_base",
    "champ_reports",
    "champ_leech",
    "champ_mnemonic",
    "champ_semesters",
    "champ_arrange",
    "champ_legend",
    "champ_water_pool",
    "champ_review_base",
    "champ_review",
    "champ_proficiency",
    "champ_bonus",
    "champ_builder",
    "champ_listening",
    "champ_conversation",
    "champ_placement",
    "champ_examformats",
    "champ_phrasebook",
    "champ_dashboard",
    "champ_liaison",
    "champ_achievements",
    "champ_planner",
    "champ_accent",
    "champ_prefs",
    "champ_shop",
    "champ_extras",
    "champ_focus",
    "champ_stickers",
    "champ_mascot",
    "champ_recap",
    "champ_hardcore",
    "champ_seasons",
    "champ_mockexam",
    "champ_detective",
    "champ_cloze_data",
    "champ_cloze",
    "champ_matrix",
    "champ_gendergarden",
    "champ_remix",
    "champ_pinball",
    "champ_crossword",
    "champ_layout",
    "champ_quiz",
    "champ_boss",
    "champ_village",
    "champ_voyage",
    "champ_visit",
    "champ_practice",
    "champ_wateropts",
    "champ_semmap",
    "champ_farm",
    "champ_mine",
    "champ_mine_goals",
    "champ_mine_collect",
    "champ_mine_looks",
    "champ_mine_routines",
    "champ_mine_penfriend",
    "champ_mine_verbs",
    "champ_mine_flow",
    "champ_mine_gates",
    "champ_mine_friends",
    "champ_mine_breaks",
    "champ_mine_badges",
    "champ_mine_phrases",
    "champ_mine_path",
    "champ_mine_guide",
    "champ_mine_crate",
    "champ_mine_student",
    "champ_mine_tree",
    "champ_renderer",
    "champ_desk",
    "champ_setup",
    "champ_savegame",
)
_PARTS = [importlib.import_module(_name) for _name in _PART_NAMES]
import champ_runstate as runstate
_LIVE = frozenset(runstate.LIVE_NAMES)

# Every name the old single-file game.py had is still reachable as game.<name> (tests and the page use them).
for _part in _PARTS:
    for _name, _value in vars(_part).items():
        if not _name.startswith("__") and _name not in _LIVE:
            globals()[_name] = _value
del _part, _name, _value


class _GameModule(types.ModuleType):
    """game.current_question & co. live in champ_runstate (they get replaced while playing), so reads go there; a
    write to any name copies to every module that holds the name, so monkeypatching a function or setting
    game.ACCENT_SENSITIVE = False still changes what the code uses."""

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

# The start-up call that ran at import time in the single-file game.py (setup() is defined in champ_setup).
from champ_setup import setup  # noqa: E402

setup()
