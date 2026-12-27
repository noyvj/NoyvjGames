"""Le Champ de Mots — arcade minigame family (Milestones 27-30).

Four fast-paced, opt-in arcade modes, each themed to a natural grouping of
syllabus weeks and reusing the real catalog content and question-generation
machinery from `game.py` -- but with genuinely different, high-energy
interaction patterns than the core farm's calm SRS drilling: timers,
scoring, streaks, visual motion.

**Why this is a separate file, not a new mode inside game.py:** the core
farm's daily habit-forming loop is a *deliberate* zero-clock-pressure design
(CLAUDE.md §3/§8, Milestone 7) -- no `setInterval`/`setTimeout`/
`requestAnimationFrame`/`datetime`/`time.time` anywhere in `game.py`, and no
`@keyframes`/`animation:`/`transition:` anywhere in `style.css`, both
enforced by literal substring-scanning tests in `tests/test_polish.py`
(`test_the_farm_has_no_animation`, `test_nothing_in_the_game_runs_on_a_timer`).
That constraint protects the farm's own no-guilt, no-pressure habit loop; it
was never meant to ban a *separate, opt-in* arcade mode from having real
timers and motion -- an arcade minigame with a countdown and a moving racer
is a genuinely different thing, the same way "per-game / per-mode styling is
free once you're inside it" already works elsewhere in this hub. Rather than
loosen or reinterpret the two farm tests, this file (and `minigames.css`)
sits entirely outside what they scan, so the wellbeing guarantee for the
farm's own loop stays exactly as strict as it always was, unchanged, while
this file is free to use real timers and CSS motion. `game.py` imports this
module and re-exports only the handful of tick functions JS needs to reach
by name (see the bottom of `game.py`); every other piece of DOM wiring is
self-contained here via this module's own `setup()`.

**The games are a lazy pack (LZ-4).** The page writes only the parts in `_PART_NAMES` at boot (the shared core, the
study clocks and the false-friends list that badges the farm). The games in `_PACK_PART_NAMES` are listed in
modules.json and fetched the first time a game or the Water options panel is opened (boot.js), then joined by
`adopt_packs()`. Under pytest every file is on disk, so they are joined at import.

**No circular import.** `game.py` imports this module, so this module never
imports `game.py` back -- the catalog-access/question-generation machinery
it reuses (`generate_question()`, `variants_for()`, the live `FarmState`)
is handed in once via `configure()`, called from `game.py`'s own `setup()`.
`document`/`create_proxy` are imported directly here, the same way `game.py`
imports them -- both are already faked by the test harness (or provided by
Pyodide) by the time this module loads.

**The "timer" is JS-driven, not a Python clock.** Every countdown in this
file is a plain integer/float counter that some explicit function
decrements -- `blitz_tick()`, `racer_tick()`, `boutique_tick()`, and
`cafe_tick()` are the JS-callable entry points, called from a `setInterval`
in `index.html`. Python only ever *owns the state*; JS owns real-world
timing, exactly the same split-of-responsibility the shared save widget and
the answer-report sender already established for this game.

**Row-unlock gating applies here too.** Every minigame only ever draws
content from `farm.is_row_unlocked(sequence)` rows, the same spoiler-
avoidance rule every other secondary mode (Review, Proficiency, Bonus,
Liaison, Cultural Notes) already follows. If a minigame's target sequence
range isn't fully unlocked yet, its toggle button is visible but disabled,
with the same "opens when row N has all sprouted" visual language locked
rows already use elsewhere in this game.
"""

import importlib
import sys
import types

# ---------------------------------------------------------------------------
# File map: this file is the entry point. Everything else lives in the modules named in _PART_NAMES (boot) and
# _PACK_PART_NAMES (lazy), in dependency order (a module only imports from the ones before it). See "File map" in
# games/champ-de-mots/CLAUDE.md for what each one holds. _PART_NAMES (as .py names) is CHAMP_PY_MODULES in boot.js;
# _PACK_PART_NAMES is modules.json. game.py imports this module and calls configure(), configure_speech() and setup().
# ---------------------------------------------------------------------------
_PART_NAMES = (
    "champ_minigames_rules",
    "champ_minigames_runstate",
    "champ_minigames_reel",
    "champ_minigames_core",
    "champ_minigames_clock",
    "champ_minigames_amislist",
)
_PACK_PART_NAMES = (
    "champ_minigames_blitz",
    "champ_minigames_racer",
    "champ_minigames_boutique",
    "champ_minigames_cafe",
    "champ_minigames_sprint",
    "champ_minigames_arcade",
    "champ_minigames_games",
    "champ_minigames_amis",
    "champ_minigames_registry",
)
_TICK_NAMES = ("blitz_tick", "racer_tick", "boutique_tick", "cafe_tick", "sprint_tick", "pairs_tick", "gaps_tick",
               "listenpick_tick", "wordorder_tick", "amis_tick")
_PARTS = [importlib.import_module(_name) for _name in _PART_NAMES]
import champ_minigames_runstate as runstate
_LIVE = frozenset(runstate.LIVE_NAMES)


def _expose(part):
    """Every name the old single-file minigames.py had is still reachable as minigames.<name>."""
    for name, value in vars(part).items():
        # `render = None` is a part's placeholder for the registry's render(); it must never replace a working one
        if not name.startswith("__") and name not in _LIVE and not (name == "render" and value is None):
            globals()[name] = value


for _part in _PARTS:
    _expose(_part)
del _part

_registry = None  # champ_minigames_registry once the games are in
_setup_asked = False
_games_wired = False


def games_loaded():
    return _registry is not None


def adopt_packs():
    """LZ-4: join the game modules to this one. Safe to call again; False while any of them is not written yet."""
    global _registry
    if _registry is not None:
        return True
    importlib.invalidate_caches()
    parts = []
    for name in _PACK_PART_NAMES:
        try:
            parts.append(importlib.import_module(name))
        except ModuleNotFoundError as error:
            if error.name != name:
                raise
            return False
    for part in parts:
        _PARTS.append(part)
        _expose(part)
    _registry = parts[-1]
    _wire_games()
    return True


def _wire_games():
    global _games_wired
    if _registry is not None and _setup_asked and not _games_wired:
        _games_wired = True
        _registry.setup_games()


def setup():
    """Called once from game.py's setup(), after configure()."""
    global _setup_asked
    _setup_asked = True
    _wire_games()
    # Faux Amis: show the last read list straight away (it feeds the farm's false-friend badges) and read the live
    # page again in the background when there is none or it is old.
    load_amis_cache()
    if runstate.amis_status != "ready" or amis_cache_is_stale():
        fetch_amis()


def render():
    if _registry is not None:
        _registry.render()


def water_game_rows():
    return _registry.water_game_rows() if _registry is not None else []


def open_game(key):
    return _registry.open_game(key) if _registry is not None else False


def game_pool(key):
    return _registry.game_pool(key) if _registry is not None else []


def any_timed_run_active():
    """True while any arcade game or study clock is counting. The page asks when the tab is hidden
    (shared/pause-hidden.js), so the "paused while the tab was hidden" note only shows when something really was held."""
    return any_clock_active() or (_registry is not None and _registry.timed_games_active())


adopt_packs()  # already on disk (the tests, a local run): join them now


class _MinigamesModule(types.ModuleType):
    """minigames.blitz_active & co. live in champ_minigames_runstate (they get replaced while playing), so reads go
    there; a write to any name copies to every module that holds the name, so monkeypatching a function or setting
    minigames.on_amis_loaded = render still changes what the code uses."""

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
    sys.modules[__name__].__class__ = _MinigamesModule
except TypeError:  # a host without module subclassing: plain names still work, only the forwarding is lost
    pass
