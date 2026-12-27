"""Support code for the 'smoke everything' harness (planning/TODO.md Z-11) and the save-fixture
generator (scripts/generate-save-fixtures.py). Not a test module itself (no `test_` prefix).

How a game is booted without a browser
--------------------------------------
Every older game ships a pytest fixture `game_env` in `games/<slug>/tests/conftest.py` that loads
`game.py` against a fake DOM (`FakeElement`s keyed by id, a fake `js` and `pyodide` module). This
module imports that conftest under a unique package name and calls the fixture's own function, so
the games' boot code is exactly the one their own tests use and nothing is duplicated. The
engine-style games (Signal, Chronicle, Lexis, Heist Committee, Lighthouse, Pocket Bazaar, Dead Reckoning, Logic Gates, Robot Script, Hull Repair, Station Medic, Stranded, Evidence Hunt) have no DOM: their `game.py` is a plain module with
a request/response entry point, driven here with a small action grammar instead of clicks.

Importing a game's tests package changes `sys.path` and `sys.modules` (every game's module is
called `game`); `isolated_imports()` puts both back so the games cannot leak into each other or
into the other shared tests.
"""

import contextlib
import importlib
import importlib.util
import json
import math
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GAMES = ROOT / "games"

# Signed on purpose: a profit/loss line, a delta, a percentage swing. Negative numbers under keys
# like these are information, not a broken resource.
SIGNED_KEY = re.compile(r"(^|_)(net|delta|change|diff|pct|percent|offset|trend|slope|balance_change)(_|$)", re.I)


class Ev:
    """The click event object handed to fake-DOM handlers (the games' own tests pass None; this
    one also answers the few members a handler might read)."""

    def __init__(self, target):
        self.target = target
        self.currentTarget = target
        self.key = "Enter"
        self.shiftKey = False
        self.ctrlKey = False

    def preventDefault(self):
        pass

    def stopPropagation(self):
        pass


# -- import isolation ----------------------------------------------------------------------------

@contextlib.contextmanager
def isolated_imports():
    """Restore sys.path and sys.modules on exit, so whatever a game's conftest imported (or
    inserted into the path) disappears again."""
    saved_path = list(sys.path)
    saved_modules = dict(sys.modules)
    try:
        yield
    finally:
        sys.path[:] = saved_path
        for name in list(sys.modules):
            if name not in saved_modules:
                del sys.modules[name]
        sys.modules.update(saved_modules)      # a game module that shadowed an already-imported name goes away again


def load_conftest(slug):
    """Import games/<slug>/tests as a package with a unique name and return its conftest module."""
    tests_dir = GAMES / slug / "tests"
    name = slug.replace("-", "_") + "_gametests"
    spec = importlib.util.spec_from_file_location(name, tests_dir / "__init__.py",
                                                  submodule_search_locations=[str(tests_dir)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    return importlib.import_module(name + ".conftest")


def fixture_function(fixture):
    """The plain function behind a pytest fixture object (pytest 8 wraps it)."""
    return getattr(fixture, "__wrapped__", None) or fixture._get_wrapped_function()


@contextlib.contextmanager
def fake_dom_game(slug):
    """Yield the game's `GameEnv` (`.module`, `.elements`, `.timers`...) booted on a fresh fake
    DOM, using the game's own `game_env` fixture, and tear it down afterwards."""
    with isolated_imports():
        conftest = load_conftest(slug)
        generator = fixture_function(conftest.game_env)()
        env = next(generator)
        try:
            yield env
        finally:
            generator.close()


# -- state checks --------------------------------------------------------------------------------

def walk_numbers(obj, path=""):
    """Yield (path, key, number) for every numeric leaf of a JSON-like structure (bools skipped)."""
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        yield path, path.rsplit("/", 1)[-1], obj
    elif isinstance(obj, dict):
        for key, value in obj.items():
            yield from walk_numbers(value, "%s/%s" % (path, key))
    elif isinstance(obj, (list, tuple)):
        for i, value in enumerate(obj):
            yield from walk_numbers(value, "%s/%d" % (path, i))


# Extra paths that may legitimately be negative in one game (regex over the state path). Used by the smoke
# tests and by scripts/generate-save-fixtures.py.
# Lighthouse: a night's reputation change is a signed delta by design.
# Saboteur Puzzle: a notebook cell is -1 (ruled out), 0 or 1.
# Slingshot: a burn's pass side is a signed value (which side of the body the craft goes by).
# Tide: the last season's money flow (R4-TI-12) lists what came in and, as negative amounts, what went out.
SIGNED_OK = {"tide": r"/harbour/flow/[^/]+$", "lighthouse": r"/(night_stats|report)/rep$", "slingshot": r"/pass/[a-z]+$",
             "saboteur-puzzle": r"/attempts/[^/]+/marks/g/",
             "undersleep": r"/body/shift$|/history/[0-9]+/(energy|mood|rhythm|shift)$|/story/bonds/",
             "thaw": r"/carbon_ledger/[0-9]+/2$"}


def state_problems(state, signed_ok=(), where=""):
    """Problems in one `get_state()` result: not JSON-clean, NaN or infinity, a negative number
    under a key that is not signed by design. `signed_ok` is an extra regex (string) of paths or
    keys that may be negative for this game."""
    problems = []
    try:
        json.dumps(state, allow_nan=False)
    except (TypeError, ValueError) as exc:
        problems.append("%sstate is not clean JSON: %s" % (where, exc))
    extra = re.compile(signed_ok) if signed_ok else None
    for path, key, value in walk_numbers(state):
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            problems.append("%s%s is %r" % (where, path, value))
        elif value < 0 and not SIGNED_KEY.search(key) and not (extra and extra.search(path)):
            problems.append("%s%s is negative (%r)" % (where, path, value))
    return problems


# -- the fuzzers -----------------------------------------------------------------------------

def live_buttons(env):
    """Sorted ids of elements with a live click handler that are enabled and shown."""
    out = []
    for key, element in env.elements.items():
        if element.disabled or getattr(element, "hidden", False):
            continue
        handlers = element._listeners.get("click", [])
        if any(not getattr(h, "destroyed", False) for h in handlers):
            out.append(key)
    return sorted(out)


def fuzz_fake_dom(env, seed, steps, check_every=5, signed_ok=()):
    """Click a seeded-random enabled button `steps` times. Returns a summary dict with
    `errors` (handler exceptions and bad states, as strings), `clicks` and `distinct`."""
    rng = random.Random(seed)
    random.seed(seed)                       # games that draw from the global RNG stay repeatable
    errors, clicked = [], set()
    clicks = 0
    for step in range(steps):
        candidates = live_buttons(env)
        if not candidates:
            break
        key = rng.choice(candidates)
        element = env.elements[key]
        try:
            element.dispatch("click", Ev(element))
            clicks += 1
            clicked.add(key)
        except Exception as exc:  # noqa: BLE001
            errors.append("step %d clicking #%s raised %s: %s" % (step, key, type(exc).__name__, exc))
            break
        timers = getattr(env, "timers", None)
        if timers is not None and step % 7 == 0:
            try:
                timers.flush()
            except Exception as exc:  # noqa: BLE001
                errors.append("step %d flushing timers raised %s: %s" % (step, type(exc).__name__, exc))
                break
        if step % check_every == 0 or step == steps - 1:
            errors += _check(env.module.get_state, signed_ok, "step %d: " % step)
            if errors:
                break
    if not errors:
        errors += _check(env.module.get_state, signed_ok, "final: ")
    return {"errors": errors, "clicks": clicks, "distinct": len(clicked)}


def _check(get_state, signed_ok, where):
    try:
        state = get_state()
    except Exception as exc:  # noqa: BLE001
        return ["%sget_state() raised %s: %s" % (where, type(exc).__name__, exc)]
    return state_problems(state, signed_ok, where)


# Engine-style games: a request dict in, a response dict out ------------------------------------

def fuzz_requests(call, get_state, next_request, seed, steps, check_every=5, signed_ok=()):
    """`next_request(rng, last_response)` returns a request dict; `call(request)` runs it. A
    response that is not a dict, or an exception, is an error."""
    rng = random.Random(seed)
    random.seed(seed)
    errors, last, calls, kinds = [], None, 0, set()
    for step in range(steps):
        request = next_request(rng, last)
        try:
            last = call(request)
            calls += 1
            kinds.add(request.get("action"))
        except Exception as exc:  # noqa: BLE001
            errors.append("step %d request %r raised %s: %s" % (step, request, type(exc).__name__, exc))
            break
        if not isinstance(last, dict):
            errors.append("step %d request %r returned %s, not a dict" % (step, request, type(last).__name__))
            break
        if step % check_every == 0 or step == steps - 1:
            errors += _check(get_state, signed_ok, "step %d: " % step)
            if errors:
                break
    return {"errors": errors, "clicks": calls, "distinct": len(kinds)}


def signal_request(rng, last):
    r, c = rng.randrange(0, 8), rng.randrange(0, 8)
    roll = rng.random()
    if roll < 0.40:
        return {"action": "ping", "r": r, "c": c}
    if roll < 0.70:
        return {"action": "mark", "r": r, "c": c}
    if roll < 0.76:
        return {"action": "clear_marks"}
    if roll < 0.88:
        return {"action": "commit"}
    if roll < 0.90:
        return {"action": "give_up"}
    if roll < 0.94:
        return {"action": "practice", "mode": rng.choice(["easy", "normal", "hard", None])}
    if roll < 0.97:
        return {"action": "share"}
    return {"action": rng.choice(["view", "stats", "achievements", "boot", "ack_onboarding"])}


def chronicle_request(rng, last):
    view = (last or {}).get("view") or {}
    puzzle = view.get("puzzle") or {}
    tray = puzzle.get("tray") or []
    slots = puzzle.get("slots") or []
    sections = [s["id"] for s in view.get("sections", []) if s.get("unlocked")]
    roll = rng.random()
    if roll < 0.12 and sections:
        return {"action": "start", "section": rng.choice(sections)}
    if roll < 0.55 and tray and slots:
        return {"action": "place", "event": rng.choice(tray), "slot": rng.randrange(len(slots))}
    if roll < 0.65 and slots:
        return {"action": "unplace", "slot": rng.randrange(len(slots))}
    if roll < 0.82:
        return {"action": "check"}
    if roll < 0.88:
        return {"action": "show_answer"}
    if roll < 0.95:
        return {"action": "next"}
    return {"action": rng.choice(["boot", "mode"]), **({"mode": rng.choice(["timeline", "web", "myth", "review"])} if rng.random() < 0.5 else {})}


def lexis_request(rng, last):
    planet = rng.choice(["pulse", "pulse", "compound", "bridge"])
    roll = rng.random()
    bits = lambda n: "".join(rng.choice("01") for _ in range(n))  # noqa: E731
    if roll < 0.30:
        return {"action": "next_scene", "planet": planet}
    if roll < 0.50:
        return {"action": "write", "planet": planet, "form": bits(rng.choice([3, 4, 5])),
                "gloss": rng.choice(["door", "lamp", "yes", "no", ""])}
    if roll < 0.60:
        return {"action": "confirm", "planet": planet, "forms": [bits(rng.choice([3, 4, 5])) for _ in range(rng.randrange(0, 5))]}
    if roll < 0.90:
        return {"action": "speak", "planet": planet, "marks": bits(rng.randrange(0, 8)),
                "glyph": rng.choice(["ku", "tu", "ra", "", "zz"]),
                "message": rng.choice(["ka", "ku tu", "what is this", "", "ka ka ka"])}
    return {"action": rng.choice(["open", "open", "reset"]), "planet": planet}


def heist_request(rng, last):
    """Heist Committee: follow the phase the last response reported (board, scout, recruit, plan,
    playback, payout), mostly with valid moves and now and then with a stray one."""
    view = (last or {}).get("view") or {}
    phase = view.get("phase", "board")
    roll = rng.random()
    if roll < 0.04:
        return {"action": rng.choice(["open", "undo", "redo", "abandon", "clear_plan", "info", "bogus"])}
    if phase == "board":
        ids = [card["id"] for card in view.get("board", [])]
        return {"action": "take_job", "target": rng.choice(ids)} if ids else {"action": "open"}
    if phase == "scout":
        return rng.choice([{"action": "scout", "level": rng.randrange(0, 4)}, {"action": "to_recruit"},
                           {"action": "to_recruit"}, {"action": "back_to_board"}])
    if phase == "recruit":
        offer = [c["id"] for c in view.get("offer", [])]
        gear = [g["id"] for g in view.get("gear", [])]
        picks = [{"action": "confirm_crew"}]
        if offer:
            picks += [{"action": "hire", "crew": rng.choice(offer)}] * 4
            picks += [{"action": "background", "crew": rng.choice(offer)}]
        if gear:
            picks += [{"action": "gear", "gear": rng.choice(gear)}]
        return rng.choice(picks)
    if phase == "plan":
        beats = max(1, int((view.get("target") or {}).get("beats", 6)))
        tray = [a["id"] for a in view.get("tray", [])] or ["wait"]
        lane, beat = rng.randrange(0, 5), rng.randrange(0, beats)
        if roll < 0.60:
            return {"action": "place", "lane": lane, "beat": beat, "cell": rng.choice(tray)}
        if roll < 0.68:
            return {"action": "clear", "lane": lane, "beat": beat}
        if roll < 0.74:
            return {"action": "move_cell", "lane": lane, "beat": beat, "to_lane": rng.randrange(0, 5), "to_beat": rng.randrange(0, beats)}
        if roll < 0.78:
            return {"action": "move_lane", "lane": lane, "to_lane": rng.randrange(0, 5)}
        return {"action": "start_heist"}
    if phase == "playback":
        return rng.choice([{"action": "step"}] * 4 + [{"action": "skip"}, {"action": "finish"}, {"action": "finish"}])
    return rng.choice([{"action": "retry"}, {"action": "back_to_board"}, {"action": "back_to_board"}])


def lighthouse_request(rng, last):
    """Lighthouse: follow the phase the last response reported (evening, night, morning, day, yearend)."""
    phase = ((last or {}).get("phase")) or "evening"
    roll = rng.random()
    parts = ["tower", "lantern", "rail", "dock", "cistern"]
    if roll < 0.04:
        return {"action": rng.choice(["open", "settings", "abandon", "bogus", "read_letter", "reply"]),
                "eerie": rng.random() < 0.5, "id": rng.choice(["a", "b", ""]), "seed": rng.randrange(1, 999)}
    if phase == "evening":
        if roll < 0.35:
            return {"action": "plan", "levels": [rng.choice(["dim", "standard", "bright", "storm"]) for _ in range(3)],
                    "tasks": {"wind": rng.random() < 0.5, "watch": rng.random() < 0.5, "repair": rng.random() < 0.5},
                    "ration": rng.choice([0, 5, 20]), "focus": rng.choice(["worst"] + parts)}
        if roll < 0.45:
            return {"action": "upgrade", "id": rng.choice([u["id"] for u in (last or {}).get("upgrades", [])] or ["x"])}
        return {"action": "start_night"}
    if phase == "night":
        if roll < 0.55:
            return {"action": "step", "n": rng.choice([1, 3, 10, 40])}
        return rng.choice([{"action": "level", "level": rng.choice(["dim", "standard", "bright", "storm"])},
                           {"action": "wind"}, {"action": "tend"}, {"action": "patch", "part": rng.choice(parts)},
                           {"action": "step", "n": 25}])
    if phase == "morning":
        return {"action": "end_morning"}
    if phase == "day":
        if roll < 0.60:
            return {"action": "day", "task": rng.choice(["repair", "rest", "tidy", "beachcomb", "garden", "rescue"]),
                    "part": rng.choice(parts), "id": rng.choice(["a", "b"])}
        if roll < 0.70:
            return {"action": "upgrade", "id": rng.choice([u["id"] for u in (last or {}).get("upgrades", [])] or ["x"])}
        if roll < 0.78:
            return {"action": "order", "order": {k: rng.randrange(0, 5) for k in ["oil", "wick", "timber", "food", "cloth"]}}
        return {"action": "end_day"}
    return {"action": rng.choice(["continue", "continue", "abandon", "end_day"])}


def pocket_request(rng, last):
    """Pocket Bazaar: open a market day, then crate, merge, deliver, sell and sweep on the board it reports."""
    view = last or {}
    board = view.get("board")
    roll = rng.random()
    if roll < 0.03:
        return {"action": rng.choice(["open", "reset", "bogus", "buy", "buy_decor", "put_decor"]), "id": rng.choice(["x", "", "broom"])}
    if not board:
        if roll < 0.30:
            ups = [u.get("id") for u in view.get("upgrades", []) if isinstance(u, dict)]
            return {"action": "buy", "id": rng.choice(ups or ["x"])}
        return {"action": "start_day"}
    cells = board.get("cells") or []
    n = max(1, len(cells))
    families = view.get("unlocked_families") or ["x"]
    if roll < 0.30:
        return {"action": "crate", "family": rng.choice(families)}
    if roll < 0.60:
        return {"action": "drop", "from": rng.randrange(n), "to": rng.randrange(n)}
    if roll < 0.80:
        return {"action": "deliver", "from": rng.randrange(n), "to": rng.randrange(3)}
    if roll < 0.90:
        return {"action": "sell", "at": rng.randrange(n)}
    return {"action": "broom", "at": rng.randrange(n)}


def reckoning_request(rng, last):
    """Dead Reckoning: pick a chart or a practice chart, plan legs, sail, then retry, restart or go on."""
    view = last or {}
    roll = rng.random()
    chart_ids = [c["id"] for ch in view.get("picker", []) if ch.get("unlocked", True) for c in ch.get("charts", [])]
    if roll < 0.05:
        return {"action": rng.choice(["open", "reset", "bogus", "undo", "clear", "restart", "allow", "clear_point", "show_par", "use_par"]),
                "value": rng.random() < 0.5}
    if roll < 0.10:
        return {"action": "start", "chart_id": rng.choice(chart_ids or ["x"])}
    if roll < 0.14:
        return {"action": "practice", "difficulty": rng.choice([1, 2, 3, 4, 5]), "seed": rng.choice([None, rng.randrange(0, 1000)])}
    if view.get("phase") == "reveal":
        return {"action": rng.choice(["retry", "next_chart", "retry", "restart", "show_par"])}
    leg = rng.randrange(0, 4)
    if roll < 0.34:
        return {"action": "add_leg"}
    if roll < 0.46:
        return {"action": "set_leg", "i": leg, "heading": rng.randrange(0, 360), "speed": rng.uniform(0, 9), "hours": rng.uniform(0, 6)}
    if roll < 0.54:
        return {"action": "nudge", "i": leg, "field": rng.choice(["heading", "speed", "hours"]), "delta": rng.choice([-10, -1, 1, 10])}
    if roll < 0.60:
        return {"action": "remove_leg", "i": leg}
    if roll < 0.66:
        return {"action": "helper", "kind": rng.choice(["naive", "current"]), "target": rng.choice(["dest", "point"])}
    if roll < 0.70:
        return {"action": "point", "x": rng.uniform(0, 30), "y": rng.uniform(0, 30)}
    if roll < 0.74:
        return {"action": rng.choice(["take_fix", "add_wait", "set_mode"]), "landmark": rng.choice(["a", "b", "c"]), "mode": rng.choice(["plan", "watch"])}
    return {"action": rng.choice(["sail", "sail", "anchor"])}


def gates_request(rng, last):
    """Logic Gates: open a level, put chips on the board, wire pins to the sources the view offers, flip switches, climb the hints."""
    view = last or {}
    roll = rng.random()
    board = view.get("board") or {}
    if roll < 0.04:
        return {"action": rng.choice(["open", "reset", "bogus", "undo", "clear", "restore", "cancel", "manual", "next"])}
    if roll < 0.10:
        ids = [lv["id"] for ch in view.get("picker", []) for lv in ch.get("levels", []) if lv.get("open")]
        return {"action": "start", "level": rng.choice(ids + ["sandbox"] if ids else ["sandbox"])}
    if roll < 0.28:
        types = [p["type"] for p in view.get("palette", [])] or ["and"]
        return {"action": "add", "type": rng.choice(types)}
    pins = [pin for chip in board.get("chips", []) for pin in chip.get("ins", [])] + list(board.get("lamps", []))
    if roll < 0.62 and pins:
        pin = rng.choice(pins)
        sources = [o["value"] for o in pin.get("options", [])]
        return {"action": "wire", "dest": pin["dest"], "src": rng.choice(sources or [""])}
    if roll < 0.70 and board.get("chips"):
        return {"action": "remove", "id": rng.choice(board["chips"])["id"]}
    if roll < 0.82:
        names = (view.get("level") or {}).get("ins") or ["A"]
        return {"action": "flip", "name": rng.choice(names)}
    if roll < 0.88:
        return {"action": "script", "step": rng.randrange(0, 4)}
    if roll < 0.94:
        return {"action": rng.choice(["hint", "hint", "answer"])}
    return {"action": "pick", "pin": rng.choice(["s:in:A", "d:out:X", "s:1.out", "d:1.A", "x"])}


def robot_request(rng, last):
    """Robot Script: pick rooms, write instructions into the lists the view offers, run the program, climb the hint ladder."""
    view = last or {}
    roll = rng.random()
    program = view.get("program") or {}
    addr = rng.choice(["main/0", "main/1", "main/0/0/0", "A/0", "B/1", "main", "x"])
    if roll < 0.03:
        return {"action": rng.choice(["open", "reset", "bogus", "undo", "clear", "load_best", "load_answer", "next", "sandbox"])}
    if roll < 0.08:
        room_ids = [r["id"] for ch in view.get("rooms", []) for r in ch.get("rooms", []) if r.get("open")]
        return {"action": "pick", "room": rng.choice(room_ids or ["x"])}
    if roll < 0.12:
        return {"action": rng.choice(["sbx_paint", "sbx_preset"]), "x": rng.randrange(0, 9), "y": rng.randrange(0, 9),
                "tile": rng.choice([".", "#", "E", "p", ">", "?"]), "name": rng.choice(["open", "maze", "workshop", "none"])}
    if roll < 0.50:
        kinds = [p["k"] for p in program.get("palette", [])] or ["F"]
        return {"action": "insert", "kind": rng.choice(kinds), "n": rng.randrange(0, 12), "cond": rng.choice(["blocked", "!part", "exit", "bad"])}
    if roll < 0.58:
        return {"action": "cursor", "list": rng.choice(["main", "A", "B", "x"]), "index": rng.randrange(0, 5)}
    if roll < 0.64:
        return {"action": "routine", "name": rng.choice(["main", "A", "B", "C"])}
    if roll < 0.74:
        return {"action": rng.choice(["remove", "move", "count", "cond"]), "at": addr, "delta": rng.choice([-1, 1]),
                "n": rng.randrange(0, 12), "cond": rng.choice(["blocked", "!part", "bad"])}
    if roll < 0.80:
        return {"action": rng.choice(["hint", "hint", "load_answer"])}
    return {"action": "run"}


def hull_request(rng, last):
    """Hull Repair: pick rooms, lay lines by touching a port and dragging over neighbouring cells, undo, clear, climb the hints."""
    view = last or {}
    roll = rng.random()
    board = view.get("board") or {}
    w, h = int(board.get("w", 5)), int(board.get("h", 5))
    if roll < 0.03:
        return {"action": rng.choice(["open", "reset", "bogus", "undo", "clear", "next", "hint", "load_answer"])}
    if roll < 0.08:
        ids = [r["id"] for deck in view.get("rooms", []) for r in deck.get("rooms", []) if r.get("open")]
        return {"action": "pick", "board": rng.choice(ids or ["x"])}
    if roll < 0.14:
        return {"action": rng.choice(["hint", "load_answer", "clear", "undo", "cell"]), "x": rng.randrange(w), "y": rng.randrange(h)}
    if roll < 0.18:
        return {"action": "clear_line", "line": rng.choice([ln["c"] for ln in board.get("lines", [])] or ["A"])}
    if roll < 0.42:
        ports = [tuple(p) for ln in board.get("lines", []) for p in (ln["src"], ln["dst"])] or [(0, 0)]
        x, y = rng.choice(ports)
        return {"action": "begin", "x": x, "y": y}
    if roll < 0.85:
        x, y, cells = rng.randrange(w), rng.randrange(h), []
        for _ in range(rng.randrange(1, 7)):
            dx, dy = rng.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
            x, y = min(max(x + dx, 0), w - 1), min(max(y + dy, 0), h - 1)
            cells.append([x, y])
        return {"action": "move", "cells": cells}
    return {"action": "end"}


def medic_request(rng, last):
    """Station Medic: pick shifts, then scan, treat, band, robot, isolate, release, comfort and borrow, restore, climb the hints."""
    view = last or {}
    roll = rng.random()
    patients = max(1, len(view.get("patients", [])))
    cabinet = view.get("cabinet") or {}
    p = rng.randrange(patients)
    if roll < 0.03:
        return {"action": rng.choice(["open", "reset", "bogus", "next", "restore", "hint", "hint_do"])}
    if roll < 0.08:
        ids = [s["id"] for ch in view.get("rooms", []) for s in ch.get("shifts", []) if s.get("open")]
        return {"action": "pick", "shift": rng.choice(ids or ["x"])}
    if roll < 0.12:
        return {"action": rng.choice(["hint", "hint", "hint_do", "restore"])}
    if roll < 0.40:
        tests = max(1, len(cabinet.get("tests", [])))
        return {"action": "scan", "p": p, "t": rng.randrange(tests)}
    if roll < 0.70:
        tx = max(1, len(cabinet.get("tx", [])))
        return {"action": "treat", "p": p, "x": rng.randrange(tx)}
    if roll < 0.78:
        return {"action": rng.choice(["band", "robot", "isolate", "release", "comfort"]), "p": p}
    if roll < 0.84:
        return {"action": "borrow", "item": rng.randrange(max(1, len(cabinet.get("items", []))))}
    return {"action": rng.choice(["scan", "treat"]), "p": "x", "t": None, "x": 1.5}


def stranded_request(rng, last):
    """Stranded: answer on the line, rewind, jump to a scene already seen, peek at the map, climb the hint ladder."""
    view = last or {}
    roll = rng.random()
    choices = view.get("choices") or []
    if roll < 0.03:
        return {"action": rng.choice(["open", "reset", "bogus", "restart", "peek", "loose", "hint_do"])}
    if roll < 0.72 and choices:
        return {"action": "choose", "i": rng.choice(choices)["i"]}
    if roll < 0.78:
        return {"action": "choose", "i": rng.choice([-1, 99, "x"])}
    if roll < 0.86:
        return {"action": "rewind", "step": rng.randrange(0, 6)}
    if roll < 0.92:
        scenes = [n["id"] for day in view.get("map", []) for n in day.get("nodes", []) if n.get("seen")]
        return {"action": "goto", "scene": rng.choice(scenes or ["x"])}
    return {"action": rng.choice(["hint", "hint", "peek", "loose"])}


def evidence_request(rng, last):
    """Evidence Hunt: pick cases or practice houses, pack a bag, walk rooms, take readings, accuse, restore, climb the hints."""
    view = last or {}
    roll = rng.random()
    rooms = [r["i"] for fl in view.get("house", []) for r in fl.get("rooms", [])] or [0]
    gear = [g["e"] for g in (view.get("bag") or {}).get("gear", [])] or [0]
    kinds = [o["i"] for o in (view.get("accuse") or {}).get("options", [])] or [0]
    if roll < 0.03:
        return {"action": rng.choice(["open", "reset", "bogus", "next", "restore", "hint", "hint_do", "cover", "return", "look", "van"])}
    if roll < 0.08:
        ids = [c["id"] for ch in view.get("chapters", []) for c in ch.get("cases", []) if c.get("open", True)]
        return {"action": "pick", "case": rng.choice(ids or ["x"])}
    if roll < 0.11:
        return {"action": "practice", "difficulty": rng.choice([1, 2, 3, 4, 5, 9]), "code": rng.choice([None, "", "EH3-1K9X2", "bad"])}
    if roll < 0.30:
        return {"action": "pack", "e": rng.choice(gear)}
    if roll < 0.55:
        return {"action": "go", "room": rng.choice(rooms)}
    if roll < 0.78:
        return {"action": "use", "e": rng.choice(gear)}
    if roll < 0.86:
        return {"action": rng.choice(["look", "van"])}
    if roll < 0.94:
        picks = rng.sample(kinds, min(len(kinds), rng.choice([1, 1, 2])))
        return {"action": "accuse", "kinds": picks}
    return {"action": rng.choice(["hint", "hint", "hint_do"])}


@contextlib.contextmanager
def engine_game(slug):
    """Yield (call, get_state, next_request) for an engine-style game, freshly reset."""
    with isolated_imports():
        if slug == "signal":
            conftest = load_conftest(slug)
            generator = fixture_function(conftest.g)()
            engine = next(generator)
            try:
                yield engine.call, engine.m.get_state, signal_request
            finally:
                generator.close()
        elif slug == "chronicle":
            conftest = load_conftest(slug)
            g_gen = fixture_function(conftest.g)()
            module = next(g_gen)
            try:
                module.handle_dict({"action": "boot"})
                yield (lambda req: module.handle_dict(req)), module.get_state, chronicle_request
            finally:
                g_gen.close()
        elif slug == "lexis":
            load_conftest(slug)                     # puts games/lexis on sys.path
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, lexis_request
        elif slug == "heist-committee":
            load_conftest(slug)                     # puts games/heist-committee on sys.path
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "new_career", "seed": 77}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, heist_request
        elif slug == "lighthouse":
            load_conftest(slug)                     # puts games/lighthouse on sys.path
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "new_game", "seed": 77}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, lighthouse_request
        elif slug == "pocket-bazaar":
            load_conftest(slug)                     # puts games/pocket-bazaar on sys.path
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, pocket_request
        elif slug == "dead-reckoning":
            load_conftest(slug)                     # puts games/dead-reckoning on sys.path
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, reckoning_request
        elif slug == "logic-gates":
            load_conftest(slug)                     # puts games/logic-gates on sys.path
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, gates_request
        elif slug == "robot-script":
            load_conftest(slug)                     # puts games/robot-script (and its tools) on sys.path
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, robot_request
        elif slug == "hull-repair":
            load_conftest(slug)                     # puts games/hull-repair (and its tools) on sys.path
            sys.modules.pop("boards", None)         # the backend's leaderboard `boards` may already be imported by another test file
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, hull_request
        elif slug == "station-medic":
            load_conftest(slug)                     # puts games/station-medic (and its tools) on sys.path
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, medic_request
        elif slug == "stranded":
            load_conftest(slug)                     # puts games/stranded on sys.path
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, stranded_request
        elif slug == "evidence-hunt":
            load_conftest(slug)                     # puts games/evidence-hunt (and its tools) on sys.path
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, evidence_request
        elif slug == "reaction-bench":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, reaction_bench_request
        elif slug == "rule-finder":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, rule_finder_request
        elif slug == "constellations":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, constellations_request
        elif slug == "mirror-lab":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, mirror_lab_request
        elif slug == "picture-grid":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, picture_grid_request
        elif slug == "teach-the-machine":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, teach_the_machine_request
        elif slug == "zero-g-shift":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, zero_g_shift_request
        elif slug == "slingshot":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, slingshot_request
        elif slug == "radio-decode":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, radio_decode_request
        elif slug == "robot-repair-shop":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, robot_repair_shop_request
        elif slug == "ai-mistakes":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, ai_mistakes_request
        elif slug == "binary-bakery":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, binary_bakery_request
        elif slug == "circuit-playground":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, circuit_playground_request
        elif slug == "last-line":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, last_line_request
        elif slug == "material-match":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, material_match_request
        elif slug == "orbit-maths":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, orbit_maths_request
        elif slug == "overclock":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, overclock_request
        elif slug == "pattern-match":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, pattern_match_request
        elif slug == "query-the-archive":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, query_the_archive_request
        elif slug == "repair-the-ships-code":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, repair_the_ships_code_request
        elif slug == "fog-rescue":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, fog_rescue_request
        elif slug == "water-works":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, water_works_request
        elif slug == "derelict-garden":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, derelict_garden_request
        elif slug == "memory-archivist":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, memory_archivist_request
        elif slug == "anomaly-catalogue":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, anomaly_catalogue_request
        elif slug == "food-bank":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, food_bank_request
        elif slug == "housing-board":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, housing_board_request
        elif slug == "shared-station":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, shared_station_request
        elif slug == "saboteur-puzzle":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, saboteur_puzzle_request
        elif slug == "keep-talking":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, keep_talking_request
        elif slug == "undersleep":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, undersleep_request
        elif slug == "terminal-logs":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, terminal_logs_request
        elif slug == "loadout-lab":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, loadout_lab_request
        elif slug == "glitch-hunter":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, glitch_hunter_request
        elif slug == "space-museum":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, space_museum_request
        elif slug == "the-quiet-program":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, the_quiet_program_request
        elif slug == "night-cameras":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, night_cameras_request
        elif slug == "three-sides-of-the-story":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, three_sides_of_the_story_request
        elif slug == "airlock-sorter":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, airlock_sorter_request
        elif slug == "salvage-yard":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, salvage_yard_request
        elif slug == "workshop-joinery":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, workshop_joinery_request
        elif slug == "workshop-balance":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, workshop_balance_request
        elif slug == "workshop-cutlist":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, workshop_cutlist_request
        elif slug == "workshop-scaffold":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, workshop_scaffold_request
        elif slug == "workshop-toolrack":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, workshop_toolrack_request
        elif slug == "workshop-floorplan":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, workshop_floorplan_request
        elif slug == "sawmill-stack":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, sawmill_stack_request
        elif slug == "sawmill-grain":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, sawmill_grain_request
        elif slug == "sawmill-belt":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, sawmill_belt_request
        elif slug == "sawmill-replant":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, sawmill_replant_request
        elif slug == "sawmill-sharpen":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, sawmill_sharpen_request
        elif slug == "sawmill-survey":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, sawmill_survey_request
        elif slug == "apothecary-boil":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, apothecary_boil_request
        elif slug == "apothecary-feast":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, apothecary_feast_request
        elif slug == "apothecary-labels":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, apothecary_labels_request
        elif slug == "apothecary-pantry":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, apothecary_pantry_request
        elif slug == "apothecary-recipe":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, apothecary_recipe_request
        elif slug == "apothecary-remedy":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, apothecary_remedy_request
        elif slug == "smithy-heat":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, smithy_heat_request
        elif slug == "smithy-alloy":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, smithy_alloy_request
        elif slug == "smithy-mould":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, smithy_mould_request
        elif slug == "smithy-order":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, smithy_order_request
        elif slug == "smithy-rivets":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, smithy_rivets_request
        elif slug == "smithy-repair":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, smithy_repair_request
        elif slug == "observatory-starmap":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, observatory_starmap_request
        elif slug == "observatory-tuning":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, observatory_tuning_request
        elif slug == "observatory-decode":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, observatory_decode_request
        elif slug == "observatory-aiming":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, observatory_aiming_request
        elif slug == "observatory-lenses":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, observatory_lenses_request
        elif slug == "observatory-catalogue":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, observatory_catalogue_request
        elif slug == "tavern-seating":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, tavern_seating_request
        elif slug == "tavern-tales":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, tavern_tales_request
        elif slug == "tavern-voices":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, tavern_voices_request
        elif slug == "tavern-table":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, tavern_table_request
        elif slug == "tavern-verse":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, tavern_verse_request
        elif slug == "tavern-rumours":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, tavern_rumours_request
        elif slug == "healer-bandage":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, healer_bandage_request
        elif slug == "healer-candles":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, healer_candles_request
        elif slug == "healer-dreams":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, healer_dreams_request
        elif slug == "healer-drying":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, healer_drying_request
        elif slug == "healer-garden":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, healer_garden_request
        elif slug == "healer-signs":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, healer_signs_request
        elif slug == "library-catalogue":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, library_catalogue_request
        elif slug == "library-torn":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, library_torn_request
        elif slug == "library-cipher":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, library_cipher_request
        elif slug == "library-order":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, library_order_request
        elif slug == "library-family":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, library_family_request
        elif slug == "library-map":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, library_map_request
        elif slug == "sonar-archive":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, sonar_archive_request
        elif slug == "mine-veins":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, mine_veins_request
        elif slug == "mine-shoring":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, mine_shoring_request
        elif slug == "mine-cart":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, mine_cart_request
        elif slug == "mine-air":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, mine_air_request
        elif slug == "mine-assay":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, mine_assay_request
        elif slug == "mine-bunker":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, mine_bunker_request
        elif slug == "farm-rotation":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, farm_rotation_request
        elif slug == "farm-water":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, farm_water_request
        elif slug == "farm-seeds":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, farm_seeds_request
        elif slug == "farm-frost":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, farm_frost_request
        elif slug == "farm-bees":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, farm_bees_request
        elif slug == "farm-jars":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, farm_jars_request
        elif slug == "fogwalk":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, fogwalk_request
        elif slug == "assembly-line":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, assembly_line_request
        elif slug == "bench-circuit":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, bench_circuit_request
        elif slug == "bench-gears":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, bench_gears_request
        elif slug == "bench-salvage":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, bench_salvage_request
        elif slug == "bench-calibrate":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, bench_calibrate_request
        elif slug == "bench-line":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, bench_line_request
        elif slug == "bench-wiring":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, bench_wiring_request
        elif slug == "orbital-postmaster":
            load_conftest(slug)
            import game as module                    # noqa: PLC0415 -- resolved through that path
            module.handle(json.dumps({"action": "reset"}))
            yield (lambda req: json.loads(module.handle(json.dumps(req)))), module.get_state, orbital_postmaster_request
        else:
            raise KeyError(slug)


def reaction_bench_request(rng, last):
    """Reaction Bench: one of the requests listed in games/reaction-bench/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{"action": "reset"}, {"action": "open"}, {"action": "next"}, {"action": "pick", "reaction": "carbon-dioxide"}, {"action": "pick", "reaction": "table-salt"}, {"action": "pick", "reaction": "water"}, {"action": "dial", "index": 0, "value": 2}, {"action": "dial", "index": 1, "delta": 1}, {"action": "dial", "index": 2, "delta": -1}, {"action": "reset_dials"}, {"action": "choose", "option": 0}, {"action": "run"}, {"action": "hint"}, {"action": "hint", "confirm": True}, {"action": "difficulty", "level": "easy"}, {"action": "difficulty", "level": "normal"}]))


def rule_finder_request(rng, last):
    """Rule Finder: one of the requests listed in games/rule-finder/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'pick', 'case': 'latch'}, {'action': 'pick', 'case': 'valve'}, {'action': 'test', 'item': 7}, {'action': 'test', 'item': 12}, {'action': 'test', 'item': 64}, {'action': 'test', 'item': 'tdt'}, {'action': 'preview', 'rule': {'lits': [['even', 0]], 'ops': []}}, {'action': 'name', 'rule': {'lits': [['even', 0]], 'ops': []}}, {'action': 'name', 'rule': {'lits': [['ge:50', 1]], 'ops': []}}, {'action': 'hint'}, {'action': 'restart'}, {'action': 'page', 'case': 'latch'}]))


def constellations_request(rng, last):
    """Constellations: one of the requests listed in games/constellations/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'pick', 'chart': 'auriga'}, {'action': 'pick', 'chart': 'columba'}, {'action': 'toggle', 'a': 0, 'b': 1}, {'action': 'toggle', 'a': 0, 'b': 2}, {'action': 'toggle', 'a': 0, 'b': 3}, {'action': 'toggle', 'a': 0, 'b': 4}, {'action': 'toggle', 'a': 1, 'b': 3}, {'action': 'undo'}, {'action': 'redo'}, {'action': 'clear'}, {'action': 'finish'}, {'action': 'hint'}, {'action': 'hint', 'confirm': True}, {'action': 'hint_draw'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}]))


def mirror_lab_request(rng, last):
    """Mirror Lab: one of the requests listed in games/mirror-lab/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'pick', 'bench': 'c1-1'}, {'action': 'pick', 'bench': 'c1-2'}, {'action': 'place', 'r': 3, 'c': 4, 'piece': 'mirror'}, {'action': 'place', 'r': 3, 'c': 2, 'piece': 'mirror'}, {'action': 'flip', 'r': 3, 'c': 4}, {'action': 'pickup', 'r': 3, 'c': 4}, {'action': 'move', 'r': 3, 'c': 4, 'to_r': 3, 'to_c': 2}, {'action': 'clear_bench'}, {'action': 'hint'}, {'action': 'place_answer'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}]))


def picture_grid_request(rng, last):
    """Picture Grid: one of the requests listed in games/picture-grid/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'pick', 'picture': 'hammer'}, {'action': 'pick', 'picture': 'key'}, {'action': 'paint', 'cells': [[0, 1], [0, 2], [0, 3]], 'value': 1}, {'action': 'paint', 'cells': [[0, 0], [0, 4]], 'value': 2}, {'action': 'paint', 'cells': [[1, 1], [1, 2]], 'value': 1}, {'action': 'paint', 'cells': [[0, 1]], 'value': 0}, {'action': 'undo'}, {'action': 'redo'}, {'action': 'assist', 'name': 'check', 'on': True}, {'action': 'assist', 'name': 'autodot', 'on': True}, {'action': 'assist', 'name': 'focus', 'on': False}, {'action': 'retry'}, {'action': 'hint'}, {'action': 'hint', 'confirm': True}, {'action': 'slideshow'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}]))


def teach_the_machine_request(rng, last):
    """Teach the Machine: one of the requests listed in games/teach-the-machine/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'pick', 'lesson': 'ripe-crates'}, {'action': 'pick', 'lesson': 'safe-doors'}, {'action': 'toggle', 'feature': 'glow'}, {'action': 'toggle', 'feature': 'stripes'}, {'action': 'toggle', 'feature': 'weight'}, {'action': 'reset_switches'}, {'action': 'train'}, {'action': 'test'}, {'action': 'why', 'case': 'U1'}, {'action': 'close_why'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint', 'confirm': True}, {'action': 'hint_apply'}, {'action': 'aside', 'case': 'T1'}, {'action': 'options', 'fair': False}, {'action': 'options', 'fair': True}, {'action': 'hint'}]))


def zero_g_shift_request(rng, last):
    """Zero-G Shift: one of the requests listed in games/zero-g-shift/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'pick', 'bay': 'first-pallet'}, {'action': 'thrust', 'd': 'D'}, {'action': 'thrust', 'd': 'R'}, {'action': 'thrust', 'd': 'D'}, {'action': 'thrust', 'd': 'L'}, {'action': 'back'}, {'action': 'restart'}, {'action': 'back'}, {'action': 'check'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'play_answer'}, {'action': 'pick', 'bay': 'matched-pair'}, {'action': 'thrust', 'd': 'U'}, {'action': 'thrust', 'd': 'L'}, {'action': 'check'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}]))


def slingshot_request(rng, last):
    """Slingshot: one of the requests listed in games/slingshot/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'pick', 'mission': 'c1m1'}, {'action': 'pick', 'mission': 'c1m2'}, {'action': 'burn_add', 't': 10, 'head': 0, 'dv': 3.2, 'at': 'time'}, {'action': 'burn_add', 't': 40, 'head': 90, 'dv': 0.5, 'at': 'peri'}, {'action': 'burn_set', 'i': 0, 'dv': 2.9}, {'action': 'burn_del', 'i': 0}, {'action': 'pass_set', 'body': 'moon', 'dv': -0.3}, {'action': 'plan_clear'}, {'action': 'undo'}, {'action': 'redo'}, {'action': 'fly'}, {'action': 'scrub', 'n': 5}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint', 'confirm': True}, {'action': 'hint_use'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}]))


def radio_decode_request(rng, last):
    """Radio Decode: one of the requests listed in games/radio-decode/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'jump', 'id': 'n01'}, {'action': 'jump', 'id': 'n03'}, {'action': 'tune', 'pos': 20, 'live': True}, {'action': 'tune', 'pos': 37}, {'action': 'turn', 'by': 1}, {'action': 'turn', 'by': -10}, {'action': 'band', 'band': 1}, {'action': 'band', 'band': 2}, {'action': 'decoder', 'slot': 1, 'name': 'bits'}, {'action': 'decoder', 'slot': 1, 'name': 'hex'}, {'action': 'decoder', 'slot': 1, 'name': 'shift'}, {'action': 'decoder', 'slot': 2, 'name': 'mirror'}, {'action': 'decoder', 'slot': 1, 'name': ''}, {'action': 'setting', 'slot': 1, 'shift': 3}, {'action': 'setting', 'slot': 1, 'key': 'TEA'}, {'action': 'read', 'i': 0, 'letter': 'I', 'all': True}, {'action': 'read', 'i': 1, 'letter': 'S', 'all': True}, {'action': 'read', 'i': 3, 'letter': 'A', 'all': True}, {'action': 'read', 'i': 4, 'letter': 'N', 'all': True}, {'action': 'read', 'i': 5, 'letter': 'Y', 'all': True}, {'action': 'read', 'i': 6, 'letter': 'O', 'all': True}, {'action': 'read', 'i': 8, 'letter': 'E', 'all': True}, {'action': 'read', 'i': 13, 'letter': 'T', 'all': True}, {'action': 'read', 'i': 14, 'letter': 'H', 'all': True}, {'action': 'read', 'i': 18, 'letter': 'B', 'all': True}, {'action': 'read', 'i': 21, 'letter': 'D', 'all': True}, {'action': 'read', 'i': 0, 'letter': '', 'all': False}, {'action': 'clear'}, {'action': 'file'}, {'action': 'file'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'file'}, {'action': 'jump', 'id': 'n05'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}]))


def robot_repair_shop_request(rng, last):
    """Robot Repair Shop: one of the requests listed in games/robot-repair-shop/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'pick', 'robot': 'pip'}, {'action': 'press', 'cmd': 0}, {'action': 'press', 'cmd': 1}, {'action': 'press', 'cmd': 2}, {'action': 'plug', 'bay': 0, 'socket': 0, 'port': 2}, {'action': 'plug', 'bay': 0, 'socket': 1, 'port': 0}, {'action': 'test'}, {'action': 'restart'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'apply_fix'}, {'action': 'test'}, {'action': 'pick', 'robot': 'button'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'apply_fix'}, {'action': 'test'}, {'action': 'visit', 'robot': 'pip'}, {'action': 'visit', 'robot': 'button'}, {'action': 'pick', 'robot': 'moth'}, {'action': 'apply_fix'}, {'action': 'test'}, {'action': 'listen', 'port': 0}, {'action': 'press', 'cmd': 0, 'also': 1}, {'action': 'part', 'bay': 0, 'port': 0, 'part': 'inverter'}, {'action': 'part', 'bay': 0, 'port': 0, 'part': ''}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}]))


def ai_mistakes_request(rng, last):
    """AI Mistakes: one of the requests listed in games/ai-mistakes/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'prev'}, {'action': 'pick', 'case': 'square-sandwich'}, {'action': 'pick', 'case': 'barking-cat'}, {'action': 'pick', 'case': 'not-good'}, {'action': 'verdict', 'mistake': True}, {'action': 'verdict', 'mistake': False}, {'action': 'kind', 'kind': 'few'}, {'action': 'kind', 'kind': 'wrong_label'}, {'action': 'change', 'op': 'remove', 'id': 'e1'}, {'action': 'change', 'op': 'add', 'id': 's1'}, {'action': 'change', 'op': 'relabel', 'id': 'e3'}, {'action': 'change', 'op': 'reset', 'id': 'e1'}, {'action': 'hint', 'rung': 'nudge'}, {'action': 'hint', 'rung': 'hint'}, {'action': 'hint', 'rung': 'answer'}, {'action': 'show_me'}, {'action': 'retry'}]))


def binary_bakery_request(rng, last):
    """Binary Bakery: one of the requests listed in games/binary-bakery/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'slip', 'id': 'a1'}, {'action': 'slip', 'id': 'a2'}, {'action': 'slip', 'id': 'c7'}, {'action': 'slip', 'id': 'd3'}, {'action': 'slip', 'id': 'e3'}, {'action': 'slip', 'id': 'f3'}, {'action': 'chapter', 'number': 1}, {'action': 'chapter', 'number': 4}, {'action': 'chapter', 'number': 6}, {'action': 'flip', 'row': 0, 'i': 0}, {'action': 'flip', 'row': 0, 'i': 1}, {'action': 'flip', 'row': 0, 'i': 2}, {'action': 'flip', 'row': 0, 'i': 3}, {'action': 'flip', 'row': 0, 'i': 6}, {'action': 'flip', 'row': 0, 'i': 7}, {'action': 'flip', 'row': 1, 'i': 0}, {'action': 'flip', 'row': 1, 'i': 1}, {'action': 'flip', 'row': 1, 'i': 2}, {'action': 'flip', 'row': 1, 'i': 3}, {'action': 'flip', 'row': 1, 'i': 6}, {'action': 'flip', 'row': 1, 'i': 7}, {'action': 'ring'}, {'action': 'clear'}, {'action': 'next'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'set_answer'}, {'action': 'ring'}, {'action': 'practice_start', 'seed': 'BINARYBAKERY-K7F2Q', 'trays': 4}, {'action': 'practice_start', 'seed': 'BINARYBAKERY-ABCDE', 'trays': 8}, {'action': 'practice_stop'}]))


def circuit_playground_request(rng, last):
    """Circuit Playground: one of the requests listed in games/circuit-playground/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'layout', 'cols': 3}, {'action': 'place', 'kind': 'battery'}, {'action': 'place', 'kind': 'lamp'}, {'action': 'place', 'kind': 'switch'}, {'action': 'place', 'kind': 'capacitor'}, {'action': 'place', 'kind': 'led'}, {'action': 'wire', 'a': '0a', 'b': '2a'}, {'action': 'wire', 'a': '2b', 'b': '1a'}, {'action': 'wire', 'a': '1b', 'b': '0b'}, {'action': 'toggle', 'slot': 2}, {'action': 'value', 'slot': 0, 'value': '12'}, {'action': 'flip', 'slot': 4}, {'action': 'move', 'slot': 1, 'to': 7}, {'action': 'step'}, {'action': 'discharge', 'slot': 3}, {'action': 'undo'}, {'action': 'remove', 'slot': 4}, {'action': 'clear'}, {'action': 'job', 'id': 's1'}, {'action': 'hint'}, {'action': 'place_answer'}, {'action': 'job', 'id': 't5'}, {'action': 'job_fresh'}, {'action': 'job_leave'}]))


def last_line_request(rng, last):
    """Last Line: one of the requests listed in games/last-line/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'level', 'level': 'first-bed'}, {'action': 'build', 'pad': 1, 'kind': 'thorn'}, {'action': 'upgrade', 'pad': 1}, {'action': 'sell', 'pad': 1}, {'action': 'send'}, {'action': 'new', 'code': 'LASTLINE-K7F2Q'}]))


def material_match_request(rng, last):
    """Material Match: one of the requests listed in games/material-match/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'brief', 'id': 't1'}, {'action': 'brief', 'id': 't8'}, {'action': 'brief', 'id': 'b8'}, {'action': 'brief', 'id': 's7'}, {'action': 'brief', 'id': 'e4'}, {'action': 'brief', 'id': 'e5'}, {'action': 'next'}, {'action': 'about'}, {'action': 'part', 'id': 'head'}, {'action': 'part', 'id': 'jaw'}, {'action': 'part', 'id': 'grip'}, {'action': 'put', 'material': 'steel'}, {'action': 'put', 'material': 'stainless'}, {'action': 'put', 'material': 'rubber'}, {'action': 'put', 'material': 'concrete'}, {'action': 'put', 'material': 'copper'}, {'action': 'put', 'material': 'cork'}, {'action': 'put', 'material': 'pine'}, {'action': 'put', 'material': 'acrylic'}, {'action': 'put', 'material': 'tungsten'}, {'action': 'take', 'part': 'head'}, {'action': 'take', 'part': 'jaw'}, {'action': 'check'}, {'action': 'hint'}, {'action': 'useanswer'}, {'action': 'check'}, {'action': 'note', 'index': 0}, {'action': 'note', 'index': 1}, {'action': 'sort', 'by': 'density', 'descending': True}, {'action': 'sort', 'by': 'crush', 'descending': False}, {'action': 'sort', 'by': 'name', 'descending': False}, {'action': 'filter', 'family': 'metal'}, {'action': 'filter', 'clear': True}, {'action': 'filter', 'prop': 'thermal', 'op': 'max', 'limit': 1}, {'action': 'clearfilter'}]))


def orbit_maths_request(rng, last):
    """Orbit Maths: one of the requests listed in games/orbit-maths/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'sheet', 'id': 'p1'}, {'action': 'sheet', 'id': 'p5'}, {'action': 'sheet', 'id': 't7'}, {'action': 'sheet', 'id': 'r2'}, {'action': 'answer', 'text': '45'}, {'action': 'answer', 'text': '1'}, {'action': 'answer', 'option': 1}, {'action': 'peek'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'calc', 'text': '30 / 2 x 3'}, {'action': 'calc', 'text': '1/0'}, {'action': 'practice', 'stage': 1}, {'action': 'practice', 'stage': 5}, {'action': 'practice_next', 'stage': 1}, {'action': 'practice_next', 'stage': 3}, {'action': 'practice_seed', 'text': 'k7f2q'}, {'action': 'practice_new'}, {'action': 'launch'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}]))


def overclock_request(rng, last):
    """Overclock: one of the requests listed in games/overclock/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'open'}, {'action': 'reset'}, {'action': 'hint'}, {'action': 'chart'}, {'action': 'leave'}, {'action': 'start', 'sector': 's01'}, {'action': 'start', 'sector': 's02'}, {'action': 'start', 'sector': 's06'}, {'action': 'start', 'sector': 's12'}, {'action': 'start', 'sector': 'nope'}, {'action': 'ship', 'ship': 'wren'}, {'action': 'ship', 'ship': 'skiff'}, {'action': 'ship', 'ship': 'heron'}, {'action': 'set', 'slot': 0, 'module': 'shield'}, {'action': 'set', 'slot': 1, 'module': 'amplifier'}, {'action': 'set', 'slot': 2, 'module': 'coolant'}, {'action': 'set', 'slot': 3, 'module': 'missile'}, {'action': 'set', 'slot': 7, 'module': 'laser'}, {'action': 'set', 'slot': 5, 'module': None}, {'action': 'move', 'a': 0, 'b': 1}, {'action': 'move', 'a': 2, 'b': 4}, {'action': 'move', 'a': 5, 'b': 0}, {'action': 'engage'}, {'action': 'engage'}, {'action': 'engage'}, {'action': 'engage'}, {'action': 'engage'}, {'action': 'engage'}, {'action': 'swap', 'slot': 0}, {'action': 'swap', 'slot': 1}, {'action': 'swap', 'slot': 3}, {'action': 'swap', 'slot': 5}, {'action': 'swap', 'slot': 9}, {'action': 'fire'}, {'action': 'fire'}, {'action': 'fire'}, {'action': 'fire'}, {'action': 'fire'}, {'action': 'fire'}, {'action': 'fire'}, {'action': 'fire'}, {'action': 'fire'}, {'action': 'fire'}, {'action': 'fire', 'overclock': True}, {'action': 'fire', 'overclock': True}, {'action': 'fire', 'overclock': True}, {'action': 'fire', 'overclock': True}, {'action': 'fire', 'overclock': True}, {'action': 'fire', 'overclock': True}, {'action': 'reset_turn'}, {'action': 'retry'}, {'action': 'buy', 'node': 'missile'}, {'action': 'buy', 'node': 'lance'}, {'action': 'buy', 'node': 'scanner'}, {'action': 'buy', 'node': 'presets'}, {'action': 'buy', 'node': 'skiff'}, {'action': 'buy', 'node': 'heron'}, {'action': 'preset_save', 'n': 0}, {'action': 'preset_load', 'n': 0}, {'action': 'preset_load', 'n': 2}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'easy'}]))


def pattern_match_request(rng, last):
    """Pattern Match: one of the requests listed in games/pattern-match/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'type', 'pattern': ''}, {'action': 'type', 'pattern': 'T'}, {'action': 'type', 'pattern': 'ZX'}, {'action': 'type', 'pattern': '\\d+'}, {'action': 'type', 'pattern': '('}, {'action': 'type', 'pattern': '^a$'}, {'action': 'type', 'pattern': '[a-z]{2,4}'}, {'action': 'type', 'pattern': 'TERN'}, {'action': 'type', 'pattern': '(a+)+b'}, {'action': 'type', 'pattern': '(\\d\\d:\\d\\d)'}, {'action': 'type', 'pattern': 'a|b'}, {'action': 'type', 'pattern': '\\bice\\b'}, {'action': 'type', 'pattern': '(.+)+!'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'use'}, {'action': 'again'}, {'action': 'wipe'}, {'action': 'next'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'tape', 'id': 'c1t2'}, {'action': 'tape', 'id': 'c2t1'}, {'action': 'tape', 'id': 'c3t4'}, {'action': 'tape', 'id': 'c4t3'}, {'action': 'tape', 'id': 'c5t2'}, {'action': 'tape', 'id': 'c6t6'}, {'action': 'practice'}, {'action': 'code', 'code': 'K7F2Q'}, {'action': 'code', 'code': 'zz'}]))


def query_the_archive_request(rng, last):
    """Query the Archive: one of the requests listed in games/query-the-archive/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'search', 'text': 'SELECT name FROM crew'}, {'action': 'search', 'text': 'SELECT role FROM crew'}, {'action': 'search', 'text': 'SELECT nmae FROM crew'}, {'action': 'search', 'text': 'DELETE FROM crew'}, {'action': 'search', 'text': ''}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'use'}, {'action': 'fresh'}, {'action': 'next'}, {'action': 'slip', 'id': 'c1s3'}, {'action': 'draft', 'text': 'SELECT *'}, {'action': 'search', 'text': 'SELECT * FROM parts'}, {'action': 'slip', 'id': 'c2s1'}, {'action': 'search', 'text': 'SELECT name FROM crew WHERE deck = 3'}, {'action': 'slip', 'id': 'c3s3'}, {'action': 'search', 'text': 'SELECT DISTINCT role FROM crew'}, {'action': 'hint'}, {'action': 'slip', 'id': 'c5s3'}, {'action': 'search', 'text': 'SELECT system, COUNT(*) FROM repairs GROUP BY system HAVING COUNT(*) >= 8'}, {'action': 'slip', 'id': 'c6s3'}, {'action': 'search', 'text': 'SELECT bay, purpose FROM bays WHERE keeper_id IS NULL'}, {'action': 'slip', 'id': 'desk'}, {'action': 'search', 'text': "SELECT COUNT(*) FROM logs WHERE text LIKE '%hiss%'"}, {'action': 'hint'}, {'action': 'next'}]))


def repair_the_ships_code_request(rng, last):
    """Repair the Ship's Code: one of the requests listed in games/repair-the-ships-code/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'restart'}, {'action': 'open'}, {'action': 'run'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'apply'}, {'action': 'run'}, {'action': 'next'}, {'action': 'level', 'id': 'n1'}, {'action': 'level', 'id': 'c3'}, {'action': 'level', 'id': 's6'}, {'action': 'reset'}, {'action': 'read', 'test': 0}, {'action': 'swap', 'token': 0, 'option': '-'}, {'action': 'swap', 'token': 1, 'option': '>='}, {'action': 'line', 'key': 0, 'option': '    return (front + back) / 2'}, {'action': 'edit', 'code': 'def fuel_left(full, used):\n    return full - used'}, {'action': 'edit', 'code': 'def battery_light(charge):\n    while True:\n        pass'}, {'action': 'run', 'code': 'def fuel_left(full, used):\n    return full - used'}, {'action': 'level', 'id': 'n3'}]))


def fog_rescue_request(rng, last):
    """Fog Rescue: one of the requests listed in games/fog-rescue/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'light', 'n': 0}, {'action': 'light', 'n': 1}, {'action': 'light', 'n': 2}, {'action': 'light', 'n': 3}, {'action': 'light', 'n': 4}, {'action': 'light', 'n': 7}, {'action': 'back'}, {'action': 'restore'}, {'action': 'check'}, {'action': 'hint'}, {'action': 'route'}, {'action': 'next'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'wood', 'id': 'c1w3'}, {'action': 'wood', 'id': 'c2w1'}, {'action': 'wood', 'id': 'c5w7'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}]))


def water_works_request(rng, last):
    """Water Works: one of the requests listed in games/water-works/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'buy', 'item': 'a'}, {'action': 'buy', 'item': 'b'}, {'action': 'buy', 'item': 'c'}, {'action': 'buy', 'item': 'm'}, {'action': 'buy', 'item': 'filter'}, {'action': 'buy', 'item': 'wellt'}, {'action': 'buy', 'item': 'wellf'}, {'action': 'buy', 'item': 'res'}, {'action': 'remove', 'item': 'a'}, {'action': 'remove', 'item': 'filter'}, {'action': 'dial', 'channel': 'a', 'value': 40}, {'action': 'dial', 'channel': 'b', 'by': 10}, {'action': 'dial', 'channel': 'c', 'by': -10}, {'action': 'dial', 'channel': 'm', 'value': 100}, {'action': 'undo'}, {'action': 'restart'}, {'action': 'year', 'year': 'dry'}, {'action': 'year', 'year': 'normal'}, {'action': 'hint'}, {'action': 'use'}, {'action': 'again'}, {'action': 'next'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'valley', 'id': 'v08'}, {'action': 'valley', 'id': 'v16'}, {'action': 'valley', 'id': 'v23'}, {'action': 'valley', 'id': 'v30'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}]))


def derelict_garden_request(rng, last):
    """Derelict Garden: one of the requests listed in games/derelict-garden/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'book'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}, {'action': 'section', 'id': 's1'}, {'action': 'section', 'id': 's2'}, {'action': 'section', 'id': 's5'}, {'action': 'section', 'id': 's12'}, {'action': 'place', 'item': 'soil', 'cell': 6}, {'action': 'place', 'item': 'lamp', 'cell': 10}, {'action': 'place', 'item': 'pipe', 'cell': 12}, {'action': 'place', 'item': 'pipe', 'cell': 15}, {'action': 'place', 'item': 'soil', 'cell': 1}, {'action': 'place', 'item': 'soil', 'cell': 9}, {'action': 'place', 'item': 'pipe', 'cell': 6}, {'action': 'place', 'item': 'lamp', 'cell': 13}, {'action': 'place', 'item': 'vent', 'cell': 9}, {'action': 'place', 'item': 'shade', 'cell': 10}, {'action': 'place', 'item': 'soil', 'cell': 12}, {'action': 'place', 'item': 'pipe', 'cell': 16}, {'action': 'place', 'item': 'pot:nasturtium', 'cell': 18}, {'action': 'place', 'item': 'lamp', 'cell': 0}, {'action': 'place', 'item': 'pipe', 'cell': 5}, {'action': 'move', 'from': 3, 'to': 0}, {'action': 'move', 'from': 5, 'to': 6}, {'action': 'take', 'cell': 3}, {'action': 'take', 'cell': 5}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'apply'}, {'action': 'decor', 'cell': 3, 'item': 'bench'}, {'action': 'decor', 'cell': 3, 'item': ''}]))


def memory_archivist_request(rng, last):
    """Memory Archivist: one of the requests listed in games/memory-archivist/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'add', 'scrap': 0}, {'action': 'add', 'scrap': 1}, {'action': 'add', 'scrap': 2}, {'action': 'add', 'scrap': 3}, {'action': 'add', 'scrap': 4}, {'action': 'place', 'scrap': 1, 'slot': 0}, {'action': 'place', 'scrap': 0, 'slot': 1}, {'action': 'move', 'slot': 0, 'by': 1}, {'action': 'lift', 'slot': 2}, {'action': 'scatter'}, {'action': 'clean', 'scrap': 0}, {'action': 'clean', 'scrap': 3}, {'action': 'clean_all'}, {'action': 'check'}, {'action': 'hint'}, {'action': 'place_answer'}, {'action': 'read', 'id': 'k1'}, {'action': 'timeline'}, {'action': 'next'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'memory', 'id': 'k3'}, {'action': 'memory', 'id': 'c1'}, {'action': 'memory', 'id': 'w8'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}]))


def anomaly_catalogue_request(rng, last):
    """Anomaly Catalogue: one of the requests listed in games/anomaly-catalogue/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}, {'action': 'room', 'id': 'r01'}, {'action': 'room', 'id': 'r02'}, {'action': 'room', 'id': 'r03'}, {'action': 'room', 'id': 'r04'}, {'action': 'room', 'id': 'r05'}, {'action': 'next'}, {'action': 'tap', 'x': 30.0, 'y': 100.0}, {'action': 'tap', 'x': 30.0, 'y': 217.0}, {'action': 'tap', 'x': 210.0, 'y': 100.0}, {'action': 'tap', 'x': 270.0, 'y': 227.0}, {'action': 'tap', 'x': 210.0, 'y': 27.0}, {'action': 'tap', 'x': 210.0, 'y': 233.0}, {'action': 'tap', 'x': 180, 'y': 20}, {'action': 'spot', 'key': 'clock', 'frame': 'last'}, {'action': 'file', 'kind': 'missing'}, {'action': 'file', 'kind': 'added'}, {'action': 'file', 'kind': 'moved'}, {'action': 'file', 'kind': 'changed'}, {'action': 'file', 'kind': 'light'}, {'action': 'file', 'kind': 'impossible'}, {'action': 'file', 'kind': 'sound'}, {'action': 'close'}, {'action': 'compare'}, {'action': 'lens', 'x': 90, 'y': 90}, {'action': 'hint'}, {'action': 'catalogue'}]))


def food_bank_request(rng, last):
    """Food Bank: one of the requests listed in games/food-bank/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'select', 'family': 'okafor'}, {'action': 'select', 'family': 'haddad'}, {'action': 'select', 'family': 'nguyen'}, {'action': 'add', 'family': 'okafor', 'item': 'rice'}, {'action': 'add', 'family': 'okafor', 'item': 'beans'}, {'action': 'add', 'family': 'okafor', 'item': 'carrots'}, {'action': 'add', 'family': 'okafor', 'item': 'apples'}, {'action': 'add', 'family': 'haddad', 'item': 'beans'}, {'action': 'add', 'family': 'haddad', 'item': 'cereal'}, {'action': 'add', 'family': 'reyes', 'item': 'babyfood'}, {'action': 'add', 'family': 'ada', 'item': 'bread'}, {'action': 'add', 'family': 'bello', 'item': 'halalchicken'}, {'action': 'add', 'family': 'rosa', 'item': 'pbutter'}, {'action': 'add', 'family': 'santos', 'item': 'soymilk'}, {'action': 'take', 'family': 'okafor', 'item': 'rice'}, {'action': 'clear', 'family': 'haddad'}, {'action': 'clearfrom', 'day': 3}, {'action': 'restart'}, {'action': 'undo'}, {'action': 'hint'}, {'action': 'use'}, {'action': 'again'}, {'action': 'next'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'day', 'day': 1}, {'action': 'day', 'day': 3}, {'action': 'day', 'day': 5}, {'action': 'day', 'day': 7}, {'action': 'schedule', 'family': 'okafor', 'day': 1}, {'action': 'schedule', 'family': 'okafor', 'day': 2}, {'action': 'schedule', 'family': 'okafor', 'day': 4}, {'action': 'schedule', 'family': 'okafor', 'day': 6}, {'action': 'week', 'id': 'w04'}, {'action': 'week', 'id': 'w08'}, {'action': 'week', 'id': 'w13'}, {'action': 'week', 'id': 'w19'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}]))


def housing_board_request(rng, last):
    """Housing Board: one of the requests listed in games/housing-board/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'undo'}, {'action': 'restart'}, {'action': 'hint'}, {'action': 'use'}, {'action': 'again'}, {'action': 'next'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'hear', 'voice': 'tenants'}, {'action': 'hear', 'voice': 'access'}, {'action': 'hear', 'voice': 'finance'}, {'action': 'hear', 'voice': 'landlords'}, {'action': 'hear', 'voice': 'neighbour'}, {'action': 'round', 'id': 'r01'}, {'action': 'round', 'id': 'r04'}, {'action': 'round', 'id': 'r09'}, {'action': 'round', 'id': 'r16'}, {'action': 'round', 'id': 'r23'}, {'action': 'round', 'id': 'r30'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}, {'action': 'place', 'household': 'castell', 'home': 'shop_studio'}, {'action': 'remove', 'home': 'shop_studio'}, {'action': 'place', 'household': 'linbram', 'home': 'flat_market'}, {'action': 'remove', 'home': 'flat_market'}, {'action': 'place', 'household': 'kerr', 'home': 'ground_rowan'}, {'action': 'remove', 'home': 'ground_rowan'}, {'action': 'place', 'household': 'marsh', 'home': 'studio_station'}, {'action': 'remove', 'home': 'studio_station'}, {'action': 'place', 'household': 'reyes', 'home': 'flat_clinic'}, {'action': 'remove', 'home': 'flat_clinic'}, {'action': 'place', 'household': 'abara', 'home': 'maisonette_orchard'}, {'action': 'remove', 'home': 'maisonette_orchard'}]))


def shared_station_request(rng, last):
    """Shared Station: one of the requests listed in games/shared-station/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'scan', 'sources': []}, {'action': 'scan', 'sources': [{'game': 'canopy', 'data': {'achievements_earned': ['first_clear', 'a', 'b', 'c', 'd']}}]}, {'action': 'scan', 'sources': [{'game': 'hull-repair', 'data': {'achievements_earned': ['ten_lit']}}, {'game': 'sol', 'data': {'achievements_earned': ['automated']}}]}, {'action': 'select', 'room': 'r01'}, {'action': 'select', 'room': 'r34'}, {'action': 'select', 'room': 'r60'}, {'action': 'ring', 'ring': 0}, {'action': 'ring', 'ring': 5}, {'action': 'ring', 'ring': None}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'seen'}, {'action': 'hint'}, {'action': 'name', 'adjective': 3, 'noun': 7}, {'action': 'card', 'date': '20261224'}, {'action': 'visit_crew', 'crew': 'kettle'}, {'action': 'visit_crew', 'crew': 'otter'}, {'action': 'visit_crew', 'crew': 'moth'}, {'action': 'visit_card', 'code': 'KSTN-COPPER.FINCH-G00000000G01-20261224-9MT'}, {'action': 'visit_card', 'code': 'nonsense'}, {'action': 'wave', 'wave': 1}, {'action': 'wave', 'wave': 12}, {'action': 'leave'}, {'action': 'receive', 'code': 'KSWV-GENTLE.WILLOW-08-FF0'}, {'action': 'receive', 'code': 'KSWV-'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}, {'action': 'difficulty', 'level': 'hard'}]))


def saboteur_puzzle_request(rng, last):
    """Saboteur Puzzle: one of the requests listed in games/saboteur-puzzle/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'dismiss_intro'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'mark_statement', 'i': 0, 'value': 'T'}, {'action': 'mark_statement', 'i': 0, 'value': 'F'}, {'action': 'mark_statement', 'i': 0, 'value': ''}, {'action': 'mark_statement', 'i': 1, 'value': 'T'}, {'action': 'mark_statement', 'i': 1, 'value': 'F'}, {'action': 'mark_statement', 'i': 1, 'value': ''}, {'action': 'mark_statement', 'i': 2, 'value': 'T'}, {'action': 'mark_statement', 'i': 2, 'value': 'F'}, {'action': 'mark_statement', 'i': 2, 'value': ''}, {'action': 'mark_crew', 'p': 0, 'value': 'H'}, {'action': 'mark_crew', 'p': 0, 'value': 'L'}, {'action': 'mark_crew', 'p': 0, 'value': 'S'}, {'action': 'mark_crew', 'p': 0, 'value': ''}, {'action': 'mark_crew', 'p': 1, 'value': 'H'}, {'action': 'mark_crew', 'p': 1, 'value': 'L'}, {'action': 'mark_crew', 'p': 1, 'value': 'S'}, {'action': 'mark_crew', 'p': 1, 'value': ''}, {'action': 'mark_cell', 'p': 0, 's': 0, 'r': 1, 'value': 1}, {'action': 'mark_cell', 'p': 0, 's': 0, 'r': 1, 'value': -1}, {'action': 'clear_marks'}, {'action': 'name', 'who': [0]}, {'action': 'name', 'who': [1]}, {'action': 'name', 'who': [2]}, {'action': 'name', 'who': [3]}, {'action': 'name', 'who': [0, 1]}, {'action': 'reopen'}, {'action': 'check', 'on': False}, {'action': 'check', 'on': True}, {'action': 'next'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'case', 'id': 'c2n3'}, {'action': 'case', 'id': 'c3n6'}, {'action': 'case', 'id': 'c4n8'}, {'action': 'case', 'id': 'c5n4'}, {'action': 'case', 'id': 'c1n1', 'level': 'easy'}, {'action': 'open', 'level': 'normal'}, {'action': 'practice'}, {'action': 'code', 'code': 'K7F2Q'}, {'action': 'code', 'code': 'zz'}]))


def keep_talking_request(rng, last):
    """Tern Locker: one of the requests listed in games/keep-talking/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'dismiss_intro'}, {'action': 'hint'}, {'action': 'next'}, {'action': 'practice'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'module', 'i': 0}, {'action': 'module', 'i': 1}, {'action': 'module', 'i': 2}, {'action': 'module', 'i': 3}, {'action': 'module', 'i': 4}, {'action': 'job', 'id': 'c1j1'}, {'action': 'job', 'id': 'c2j3'}, {'action': 'job', 'id': 'c4j4'}, {'action': 'job', 'id': 'c6j6'}, {'action': 'seat', 'mode': 'solo', 'seat': 'panel'}, {'action': 'seat', 'mode': 'solo', 'seat': 'manual'}, {'action': 'seat', 'mode': 'pair', 'seat': 'panel'}, {'action': 'seat', 'mode': 'pair', 'seat': 'manual'}, {'action': 'ask', 'q': 'count'}, {'action': 'ask', 'q': 'line1'}, {'action': 'ask', 'q': 'clue1'}, {'action': 'ask', 'q': 'key1'}, {'action': 'ask', 'q': 'crack'}, {'action': 'ask', 'q': 'plate'}, {'action': 'ask', 'q': 'order'}, {'action': 'ask', 'q': 'safe'}, {'action': 'ask', 'q': 'row0'}, {'action': 'ask', 'q': 'zz'}, {'action': 'answer', 'value': '1'}, {'action': 'answer', 'value': '2'}, {'action': 'answer', 'value': '3'}, {'action': 'answer', 'value': '4'}, {'action': 'answer', 'value': '5'}, {'action': 'answer', 'value': '0,1,2'}, {'action': 'answer', 'value': '123'}, {'action': 'answer', 'value': 'UURR'}, {'action': 'answer', 'value': 'anchor,bell,comet,drop'}, {'action': 'answer', 'value': 'x'}, {'action': 'join', 'code': 'C3J2', 'role': 'manual'}, {'action': 'join', 'code': 'zz', 'role': 'x'}, {'action': 'code', 'code': 'K7F2Q'}, {'action': 'code', 'code': 'zz'}]))


def undersleep_request(rng, last):
    """Undersleep: one of the requests listed in games/undersleep/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'dismiss_intro'}, {'action': 'run'}, {'action': 'choose', 'i': 0}, {'action': 'choose', 'i': 1}, {'action': 'add', 'kind': 'rest'}, {'action': 'add', 'kind': 'nap', 'start': 810}, {'action': 'nudge', 'i': 0, 'by': 1}, {'action': 'resize', 'i': 1, 'by': -1}, {'action': 'move', 'i': 2, 'start': 600}, {'action': 'remove', 'i': 0}, {'action': 'clear_plan'}, {'action': 'template', 'id': 'gentle'}, {'action': 'template', 'id': 'mine'}, {'action': 'save_template'}, {'action': 'preset', 'id': 'owl'}, {'action': 'set_character', 'id': 'juno'}, {'action': 'set_character', 'id': 'you'}, {'action': 'buy', 'id': 'kettle'}, {'action': 'buy', 'id': 'office'}, {'action': 'workplace', 'id': 'office'}, {'action': 'workplace', 'id': 'home'}, {'action': 'place', 'id': 'bear'}, {'action': 'season', 'id': 'winter'}, {'action': 'habit', 'id': 'nap'}, {'action': 'retire'}, {'action': 'hint'}, {'action': 'apply_hint'}, {'action': 'set_mode', 'id': 'sandbox'}, {'action': 'set_mode', 'id': 'shift'}, {'action': 'set_mode', 'id': 'jetlag'}, {'action': 'restart'}, {'action': 'set_mode', 'id': 'days'}, {'action': 'set_mode', 'id': 'story'}, {'action': 'story_begin', 'anchor': 'homebody'}, {'action': 'story_choose', 'i': 0}, {'action': 'story_choose', 'i': 2}, {'action': 'touch', 'field': 'name', 'value': 'Robin'}, {'action': 'touch', 'field': 'hair', 'value': 2}, {'action': 'touch', 'field': 'pet', 'value': 'dog'}, {'action': 'touch', 'field': 'wake', 'value': 480}, {'action': 'touch', 'field': 'comfort', 'value': 'bear'}, {'action': 'keepsake'}]))


def terminal_logs_request(rng, last):
    """Terminal Logs: one of the requests listed in games/terminal-logs/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'hint'}, {'action': 'dismiss_intro'}, {'action': 'rewind', 'n': 0}, {'action': 'rewind', 'n': 1}, {'action': 'rewind', 'n': 3}, {'action': 'command', 'text': 'help'}, {'action': 'command', 'text': 'list crew'}, {'action': 'command', 'text': 'list bin'}, {'action': 'command', 'text': 'read tmp/boarding-note.txt'}, {'action': 'command', 'text': 'read crew/noor-note.txt'}, {'action': 'command', 'text': 'unlock med'}, {'action': 'command', 'text': 'read med/private-notes.txt'}, {'action': 'command', 'text': 'search noor'}, {'action': 'command', 'text': 'read bin/diag.sh'}, {'action': 'command', 'text': 'run diag'}, {'action': 'command', 'text': 'read bin/garden.sh'}, {'action': 'command', 'text': 'read crew/benedek-tray.txt'}, {'action': 'command', 'text': 'run garden water'}, {'action': 'command', 'text': 'run garden rest'}, {'action': 'command', 'text': 'read bin/restore-power.sh'}, {'action': 'command', 'text': 'run restore-power lab'}, {'action': 'command', 'text': 'run restore-power bridge'}, {'action': 'command', 'text': 'read archive/sealing-procedure.txt'}, {'action': 'command', 'text': 'send seal'}, {'action': 'command', 'text': 'nonsense'}]))


def loadout_lab_request(rng, last):
    """Loadout Lab: one of the requests listed in games/loadout-lab/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'fit', 'slot': 0, 'part': 2}, {'action': 'fit', 'slot': 1, 'part': 4}, {'action': 'fit', 'slot': 2, 'part': 2}, {'action': 'fit', 'slot': 3, 'part': 2}, {'action': 'fit', 'slot': 0, 'part': 5}, {'action': 'fit', 'slot': 1, 'part': 1}, {'action': 'fit', 'slot': 2, 'part': 1}, {'action': 'fit', 'slot': 3, 'part': -1}, {'action': 'run'}, {'action': 'hint'}, {'action': 'clue'}, {'action': 'build'}, {'action': 'load', 'code': '2422'}, {'action': 'clear'}, {'action': 'next'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'challenge', 'id': 'c1w3'}, {'action': 'challenge', 'id': 'c2w1'}, {'action': 'challenge', 'id': 'c5w7'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}]))


def glitch_hunter_request(rng, last):
    """Glitch Hunter: one of the requests listed in games/glitch-hunter/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'newgame'}, {'action': 'open'}, {'action': 'log'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}, {'action': 'room', 'id': 'r01'}, {'action': 'room', 'id': 'r02'}, {'action': 'room', 'id': 'r09'}, {'action': 'room', 'id': 'r12'}, {'action': 'room', 'id': 'r32'}, {'action': 'room', 'id': 'r36'}, {'action': 'move', 'dir': 'U'}, {'action': 'move', 'dir': 'D'}, {'action': 'move', 'dir': 'L'}, {'action': 'move', 'dir': 'R'}, {'action': 'move', 'dir': 'G'}, {'action': 'reset'}, {'action': 'poke', 'on': True}, {'action': 'poke', 'on': False}, {'action': 'signoff'}, {'action': 'hint'}, {'action': 'play'}, {'action': 'replay', 'room': 'r01', 'event': 'key_spare'}]))


def space_museum_request(rng, last):
    """Space Museum: one of the requests listed in games/space-museum/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'room', 'id': 'r02'}, {'action': 'room', 'id': 'r07'}, {'action': 'room', 'id': 'r99'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'place', 'object': 'm.s01', 'slot': '1'}, {'action': 'place', 'object': 'm.s02', 'slot': '2'}, {'action': 'place', 'object': 'm.s07', 'slot': '3'}, {'action': 'place', 'object': 'm.s10', 'slot': '4'}, {'action': 'place', 'object': 'm.s13', 'slot': '5'}, {'action': 'place', 'object': 'm.s16', 'slot': '6'}, {'action': 'place', 'object': 'm.f01', 'slot': '1'}, {'action': 'place', 'object': 's.tide.underway', 'slot': '2'}, {'action': 'remove', 'object': 'm.s01'}, {'action': 'remove', 'object': 'm.s07'}, {'action': 'seen'}, {'action': 'sign', 'first': 'Quiet', 'second': 'Corner'}, {'action': 'card', 'slot': '5', 'word': 'Kept'}, {'action': 'look', 'value': 2}, {'action': 'look', 'value': 0}, {'action': 'hint'}, {'action': 'use'}, {'action': 'again'}, {'action': 'extend', 'game': 'tide', 'name': 'Tide', 'achievements': [{'id': 'underway', 'label': 'Underway', 'description': 'Begin.'}]}, {'action': 'read', 'local': {'tide': '{"achievements_earned": ["underway"]}'}, 'today': '2026-12-24'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}]))


def the_quiet_program_request(rng, last):
    """The Quiet Program: one of the requests listed in games/the-quiet-program/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'say', 'token': 's:A:hm>sd'}, {'action': 'say', 'token': 's:A:sd>yw'}, {'action': 'say', 'token': 'r'}, {'action': 'unsay', 'index': 0}, {'action': 'send'}, {'action': 'back'}, {'action': 'restore'}, {'action': 'check'}, {'action': 'hint'}, {'action': 'route'}, {'action': 'next'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'evening', 'id': 'c1e1'}, {'action': 'evening', 'id': 'c2e3'}, {'action': 'evening', 'id': 'c4e1'}, {'action': 'evening', 'id': 'c5e6'}, {'action': 'hour', 'n': 1}, {'action': 'ending', 'id': 'archived'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}]))


def night_cameras_request(rng, last):
    """Night Cameras: one of the requests listed in games/night-cameras/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'watch', 'n': 1}, {'action': 'watch', 'n': 5}, {'action': 'watch', 'n': 8}, {'action': 'frame', 't': 6}, {'action': 'frame_step', 'by': 1}, {'action': 'frame_step', 'by': -1}, {'action': 'mark', 'who': 'oskar', 't': 3, 'room': 'coat'}, {'action': 'note', 'who': 'oskar'}, {'action': 'clear_notes'}, {'action': 'answer', 'picks': [{'cause': 'oskar', 'k': 9}]}, {'action': 'answer', 'picks': [{'cause': 'bea', 'k': 5}]}, {'action': 'hint'}, {'action': 'fresh'}, {'action': 'next'}, {'action': 'step', 'by': 1}, {'action': 'step', 'by': -1}, {'action': 'case', 'id': 'c1n1'}, {'action': 'case', 'id': 'c4n2'}, {'action': 'case', 'id': 'c6n1'}, {'action': 'answer', 'picks': [{'cause': 'sunniva', 'k': 5}, {'cause': 'draught', 'k': 8}]}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}]))


def three_sides_of_the_story_request(rng, last):
    """Three Sides of the Story: one of the requests listed in games/three-sides-of-the-story/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'pick', 'i': 0}, {'action': 'pick', 'i': 1}, {'action': 'pick', 'i': 2}, {'action': 'rewind', 'to': 0}, {'action': 'rewind', 'to': 2}, {'action': 'thread', 'id': 'ilse'}, {'action': 'thread', 'id': 'dev'}, {'action': 'thread', 'id': 'rosa'}, {'action': 'thread', 'id': 'council'}, {'action': 'day', 'thread': 'ilse', 'day': 3}, {'action': 'compare', 'event': 'reservoir-report'}, {'action': 'compare', 'event': 'the-rumour'}, {'action': 'card', 'id': 'drip-how'}, {'action': 'hint'}, {'action': 'take'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'difficulty', 'level': 'normal'}]))


def airlock_sorter_request(rng, last):
    """Airlock Sorter: one of the requests listed in games/airlock-sorter/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'speed', 'level': 'practice'}, {'action': 'speed', 'level': 'slower'}, {'action': 'speed', 'level': 'normal'}, {'action': 'speed', 'level': 'faster'}, {'action': 'start', 'shift': 'e1'}, {'action': 'start', 'shift': 'e3'}, {'action': 'start', 'shift': 'm3'}, {'action': 'start', 'shift': 'n4'}, {'action': 'next'}, {'action': 'next'}, {'action': 'next'}, {'action': 'sort', 'bin': 'stores', 'parcel': 0}, {'action': 'sort', 'bin': 'lab', 'parcel': 0}, {'action': 'sort', 'bin': 'airlock', 'parcel': 0}, {'action': 'sort', 'bin': 'stores', 'parcel': 1}, {'action': 'sort', 'bin': 'lab', 'parcel': 1}, {'action': 'sort', 'bin': 'airlock', 'parcel': 1}, {'action': 'sort', 'bin': 'stores', 'parcel': 2}, {'action': 'sort', 'bin': 'lab', 'parcel': 2}, {'action': 'sort', 'bin': 'airlock', 'parcel': 3}, {'action': 'sort', 'bin': 'stores', 'parcel': 4}, {'action': 'sort', 'bin': 'lab', 'parcel': 5}, {'action': 'sort', 'bin': 'airlock', 'parcel': 6}, {'action': 'sort', 'bin': 'stores', 'parcel': 7}, {'action': 'sort', 'bin': 'lab', 'parcel': 8}, {'action': 'sort', 'bin': 'airlock', 'parcel': 9}, {'action': 'sort', 'bin': 'stores', 'parcel': 10}, {'action': 'sort', 'bin': 'lab', 'parcel': 11}, {'action': 'timeout', 'parcel': 0}, {'action': 'timeout', 'parcel': 1}, {'action': 'timeout', 'parcel': 2}, {'action': 'hint'}, {'action': 'leave'}]))


def salvage_yard_request(rng, last):
    """Salvage Yard: one of the requests listed in games/salvage-yard/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'start', 'job': 'c1-1'}, {'action': 'start', 'job': 'c3-1'}, {'action': 'start', 'job': 'c5-5'}, {'action': 'start', 'job': 'odd-7'}, {'action': 'sort', 'item': 0, 'to': 'keep'}, {'action': 'sort', 'item': 0, 'to': 'scrap'}, {'action': 'sort', 'item': 1, 'to': 'keep'}, {'action': 'sort', 'item': 2, 'to': 'scrap'}, {'action': 'sort', 'item': 3, 'to': 'keep'}, {'action': 'fit', 'part': 'foot'}, {'action': 'fit', 'part': 'stem'}, {'action': 'fit', 'part': 'drawer'}, {'action': 'fit', 'part': 'frame'}, {'action': 'fit', 'part': 'case'}, {'action': 'unfit'}, {'action': 'restart'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'leave'}]))


def workshop_joinery_request(rng, last):
    """Joinery: one of the requests listed in games/workshop-joinery/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'place', 'piece': 'A', 'turns': 0, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 'B', 'turns': 1, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 'C', 'turns': 2, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'lift', 'piece': 'A'}, {'action': 'difficulty', 'level': 'easy'}]))


def workshop_balance_request(rng, last):
    """Blueprint Balance: one of the requests listed in games/workshop-balance/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'd1'}, {'action': 'move', 'do': 'lay', 'a': 0, 'b': 2}, {'action': 'move', 'do': 'lay', 'a': 2, 'b': 4}, {'action': 'move', 'do': 'lay', 'a': 4, 'b': 6}, {'action': 'move', 'do': 'lay', 'a': 0, 'b': 3}, {'action': 'move', 'do': 'lift', 'a': 0, 'b': 2}, {'action': 'move', 'do': 'prop', 'x': 3}, {'action': 'difficulty', 'level': 'easy'}]))


def workshop_cutlist_request(rng, last):
    """Cut List: one of the requests listed in games/workshop-cutlist/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'cut', 'size': 9, 'slot': 0}, {'action': 'move', 'do': 'cut', 'size': 5, 'slot': 1}, {'action': 'move', 'do': 'cut', 'size': 3, 'slot': 2}, {'action': 'move', 'do': 'cut', 'size': 2, 'slot': 0}, {'action': 'move', 'do': 'cut', 'size': 4, 'slot': 3}, {'action': 'move', 'do': 'cut', 'size': 6, 'slot': 4}, {'action': 'move', 'do': 'return', 'size': 5, 'slot': 1}, {'action': 'difficulty', 'level': 'easy'}]))


def workshop_scaffold_request(rng, last):
    """Scaffold Climb: one of the requests listed in games/workshop-scaffold/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'add', 'piece': 'L2', 'dir': 'up'}, {'action': 'move', 'do': 'add', 'piece': 'L3', 'dir': 'up'}, {'action': 'move', 'do': 'add', 'piece': 'P2', 'dir': 'left'}, {'action': 'move', 'do': 'add', 'piece': 'P2', 'dir': 'right'}, {'action': 'move', 'do': 'add', 'piece': 'P3', 'dir': 'right'}, {'action': 'move', 'do': 'add', 'piece': 'S', 'dir': 'left'}, {'action': 'move', 'do': 'add', 'piece': 'S', 'dir': 'right'}, {'action': 'move', 'do': 'back'}, {'action': 'difficulty', 'level': 'easy'}]))


def workshop_toolrack_request(rng, last):
    """Tool Tidy: one of the requests listed in games/workshop-toolrack/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'place', 'tool': 0, 'turns': 0, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'tool': 1, 'turns': 1, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'tool': 2, 'turns': 0, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'tool': 3, 'turns': 1, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'lift', 'tool': 0}, {'action': 'difficulty', 'level': 'easy'}]))


def workshop_floorplan_request(rng, last):
    """Floor Plan: one of the requests listed in games/workshop-floorplan/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'f5'}, {'action': 'move', 'do': 'place', 'room': 0, 'turned': 0, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'room': 1, 'turned': 1, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'room': 2, 'turned': 0, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'room': 3, 'turned': 1, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'lift', 'room': 0}, {'action': 'difficulty', 'level': 'easy'}]))


def sawmill_stack_request(rng, last):
    """Log Stack: one of the requests listed in games/sawmill-stack/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b3'}, {'action': 'level', 'id': 'd5'}, {'do': 'drop', 'log': 0, 'col': 0, 'flip': 0, 'action': 'move'}, {'do': 'drop', 'log': 1, 'col': 1, 'flip': 0, 'action': 'move'}, {'do': 'drop', 'log': 2, 'col': 2, 'flip': 1, 'action': 'move'}, {'do': 'drop', 'log': 3, 'col': 3, 'flip': 0, 'action': 'move'}, {'do': 'drop', 'log': 4, 'col': 0, 'flip': 1, 'action': 'move'}, {'do': 'drop', 'log': 2, 'col': 0, 'flip': 0, 'action': 'move'}, {'do': 'lift', 'log': 0, 'action': 'move'}, {'do': 'lift', 'log': 2, 'action': 'move'}, {'action': 'difficulty', 'level': 'easy'}]))


def sawmill_grain_request(rng, last):
    """Grain Reading: one of the requests listed in games/sawmill-grain/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b3'}, {'action': 'level', 'id': 'd5'}, {'do': 'cut', 'action': 'move'}, {'do': 'set', 'dial': 'angle', 'value': '90', 'action': 'move'}, {'do': 'set', 'dial': 'angle', 'value': '45', 'action': 'move'}, {'do': 'set', 'dial': 'angle', 'value': '0', 'action': 'move'}, {'do': 'set', 'dial': 'tool', 'value': 'axe', 'action': 'move'}, {'do': 'set', 'dial': 'tool', 'value': 'bow', 'action': 'move'}, {'do': 'set', 'dial': 'offset', 'value': 'side', 'action': 'move'}, {'do': 'set', 'dial': 'offset', 'value': 'heart', 'action': 'move'}, {'action': 'difficulty', 'level': 'easy'}]))


def sawmill_belt_request(rng, last):
    """Sorting Belt: one of the requests listed in games/sawmill-belt/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c4'}, {'action': 'level', 'id': 'd5'}, {'do': 'send', 'action': 'move'}, {'do': 'send', 'action': 'move'}, {'do': 'send', 'action': 'move'}, {'do': 'pull', 'lever': 0, 'action': 'move'}, {'do': 'pull', 'lever': 1, 'action': 'move'}, {'do': 'pull', 'lever': 2, 'action': 'move'}, {'do': 'pull', 'lever': 3, 'action': 'move'}, {'do': 'pull', 'lever': 4, 'action': 'move'}, {'action': 'difficulty', 'level': 'easy'}]))


def sawmill_replant_request(rng, last):
    """Replanting Map: one of the requests listed in games/sawmill-replant/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c3'}, {'action': 'level', 'id': 'd5'}, {'do': 'toggle', 'r': 0, 'c': 0, 'action': 'move'}, {'do': 'toggle', 'r': 0, 'c': 1, 'action': 'move'}, {'do': 'toggle', 'r': 0, 'c': 2, 'action': 'move'}, {'do': 'toggle', 'r': 1, 'c': 0, 'action': 'move'}, {'do': 'toggle', 'r': 1, 'c': 1, 'action': 'move'}, {'do': 'toggle', 'r': 1, 'c': 2, 'action': 'move'}, {'do': 'toggle', 'r': 1, 'c': 3, 'action': 'move'}, {'do': 'toggle', 'r': 2, 'c': 0, 'action': 'move'}, {'do': 'toggle', 'r': 2, 'c': 2, 'action': 'move'}, {'do': 'toggle', 'r': 2, 'c': 4, 'action': 'move'}, {'do': 'toggle', 'r': 3, 'c': 1, 'action': 'move'}, {'do': 'toggle', 'r': 3, 'c': 3, 'action': 'move'}, {'do': 'toggle', 'r': 4, 'c': 0, 'action': 'move'}, {'do': 'toggle', 'r': 4, 'c': 4, 'action': 'move'}, {'action': 'difficulty', 'level': 'easy'}]))


def sawmill_sharpen_request(rng, last):
    """Sharpening: one of the requests listed in games/sawmill-sharpen/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c3'}, {'action': 'level', 'id': 'd5'}, {'do': 'touch', 'action': 'move'}, {'do': 'touch', 'action': 'move'}, {'do': 'dial', 'dial': 0, 'value': 20, 'action': 'move'}, {'do': 'dial', 'dial': 0, 'value': 27, 'action': 'move'}, {'do': 'dial', 'dial': 0, 'value': 31, 'action': 'move'}, {'do': 'dial', 'dial': 1, 'value': 3, 'action': 'move'}, {'do': 'dial', 'dial': 1, 'value': 7, 'action': 'move'}, {'action': 'difficulty', 'level': 'easy'}]))


def sawmill_survey_request(rng, last):
    """Forest Survey: one of the requests listed in games/sawmill-survey/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c3'}, {'action': 'level', 'id': 'f5'}, {'do': 'walk', 'r': 0, 'c': 0, 'action': 'move'}, {'do': 'walk', 'r': 0, 'c': 4, 'action': 'move'}, {'do': 'walk', 'r': 4, 'c': 0, 'action': 'move'}, {'do': 'walk', 'r': 4, 'c': 4, 'action': 'move'}, {'do': 'walk', 'r': 2, 'c': 2, 'action': 'move'}, {'do': 'walk', 'r': 1, 'c': 3, 'action': 'move'}, {'do': 'walk', 'r': 3, 'c': 1, 'action': 'move'}, {'do': 'mark', 'r': 0, 'c': 1, 'action': 'move'}, {'do': 'mark', 'r': 1, 'c': 1, 'action': 'move'}, {'do': 'mark', 'r': 2, 'c': 3, 'action': 'move'}, {'do': 'mark', 'r': 3, 'c': 0, 'action': 'move'}, {'do': 'walk', 'r': 5, 'c': 5, 'action': 'move'}, {'action': 'difficulty', 'level': 'easy'}]))


def sonar_archive_request(rng, last):
    """Sonar Archive: one of the requests listed in games/sonar-archive/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'start', 'chart': 'c1-1'}, {'action': 'start', 'chart': 'c3-2'}, {'action': 'start', 'chart': 'c6-4'}, {'action': 'start', 'chart': 'drift-9'}, {'action': 'send', 'inst': 0}, {'action': 'send', 'inst': 1}, {'action': 'send_all'}, {'action': 'ping', 'cell': 7}, {'action': 'ping', 'cell': 20}, {'action': 'mark', 'cell': 0, 'to': 'echo'}, {'action': 'mark', 'cell': 1, 'to': 'water'}, {'action': 'mark', 'cell': 2, 'to': 'echo'}, {'action': 'mark', 'cell': 0, 'to': 'clear'}, {'action': 'mark', 'cell': 14, 'to': 'echo'}, {'action': 'check'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'restart'}, {'action': 'leave'}]))


def mine_veins_request(rng, last):
    """Vein Survey: one of the requests listed in games/mine-veins/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c3'}, {'action': 'level', 'id': 'f5'}, {'action': 'move', 'do': 'set', 'r': 0, 'c': 1, 'to': 1}, {'action': 'move', 'do': 'set', 'r': 1, 'c': 1, 'to': 1}, {'action': 'move', 'do': 'set', 'r': 2, 'c': 1, 'to': 1}, {'action': 'move', 'do': 'set', 'r': 1, 'c': 3, 'to': 2}, {'action': 'move', 'do': 'set', 'r': 4, 'c': 0, 'to': 2}, {'action': 'move', 'do': 'set', 'r': 4, 'c': 2, 'to': 2}, {'action': 'move', 'do': 'set', 'r': 3, 'c': 3, 'to': 1}, {'action': 'move', 'do': 'set', 'r': 0, 'c': 0, 'to': 2}, {'action': 'move', 'do': 'line', 'axis': 'r', 'i': 0}, {'action': 'move', 'do': 'line', 'axis': 'r', 'i': 4}, {'action': 'move', 'do': 'line', 'axis': 'c', 'i': 0}, {'action': 'move', 'do': 'line', 'axis': 'c', 'i': 2}, {'action': 'difficulty', 'level': 'easy'}]))


def mine_shoring_request(rng, last):
    """Shoring: one of the requests listed in games/mine-shoring/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c3'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'prop', 'r': 0, 'c': 0}, {'action': 'move', 'do': 'prop', 'r': 0, 'c': 2}, {'action': 'move', 'do': 'prop', 'r': 0, 'c': 4}, {'action': 'move', 'do': 'prop', 'r': 1, 'c': 1}, {'action': 'move', 'do': 'prop', 'r': 1, 'c': 3}, {'action': 'move', 'do': 'prop', 'r': 1, 'c': 5}, {'action': 'move', 'do': 'prop', 'r': 2, 'c': 0}, {'action': 'move', 'do': 'prop', 'r': 2, 'c': 2}, {'action': 'move', 'do': 'prop', 'r': 2, 'c': 4}, {'action': 'move', 'do': 'prop', 'r': 3, 'c': 1}, {'action': 'move', 'do': 'prop', 'r': 3, 'c': 3}, {'action': 'move', 'do': 'prop', 'r': 3, 'c': 5}, {'action': 'move', 'do': 'prop', 'r': 4, 'c': 0}, {'action': 'move', 'do': 'prop', 'r': 4, 'c': 2}, {'action': 'move', 'do': 'prop', 'r': 4, 'c': 4}, {'action': 'move', 'do': 'prop', 'r': 5, 'c': 1}, {'action': 'move', 'do': 'prop', 'r': 5, 'c': 3}, {'action': 'move', 'do': 'prop', 'r': 5, 'c': 5}, {'action': 'difficulty', 'level': 'easy'}]))


def mine_cart_request(rng, last):
    """Cart Line: one of the requests listed in games/mine-cart/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c3'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'lay', 'kind': 'straight', 'r': 1, 'c': 1}, {'action': 'move', 'do': 'lay', 'kind': 'straight', 'r': 2, 'c': 2}, {'action': 'move', 'do': 'lay', 'kind': 'curve', 'r': 1, 'c': 2}, {'action': 'move', 'do': 'lay', 'kind': 'curve', 'r': 3, 'c': 3}, {'action': 'move', 'do': 'lay', 'kind': 'curve', 'r': 2, 'c': 1}, {'action': 'move', 'do': 'lay', 'kind': 'switch', 'r': 3, 'c': 2}, {'action': 'move', 'do': 'lay', 'kind': 'straight', 'r': 3, 'c': 1}, {'action': 'move', 'do': 'lay', 'kind': 'curve', 'r': 4, 'c': 4}, {'action': 'move', 'do': 'lift', 'r': 1, 'c': 1}, {'action': 'move', 'do': 'lift', 'r': 3, 'c': 3}, {'action': 'difficulty', 'level': 'easy'}]))


def mine_air_request(rng, last):
    """Air Ways: one of the requests listed in games/mine-air/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c3'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'turn', 'r': 0, 'c': 0}, {'action': 'move', 'do': 'turn', 'r': 0, 'c': 1}, {'action': 'move', 'do': 'turn', 'r': 1, 'c': 1}, {'action': 'move', 'do': 'turn', 'r': 2, 'c': 2}, {'action': 'move', 'do': 'turn', 'r': 3, 'c': 3}, {'action': 'move', 'do': 'turn', 'r': 1, 'c': 2}, {'action': 'move', 'do': 'turn', 'r': 3, 'c': 0}, {'action': 'move', 'do': 'turn', 'r': 4, 'c': 4}, {'action': 'move', 'do': 'pin', 'r': 1, 'c': 1}, {'action': 'move', 'do': 'pin', 'r': 2, 'c': 2}, {'action': 'difficulty', 'level': 'easy'}]))


def mine_assay_request(rng, last):
    """Assay Bench: one of the requests listed in games/mine-assay/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b3'}, {'action': 'level', 'id': 'c5'}, {'action': 'level', 'id': 'd3'}, {'action': 'move', 'do': 'put', 'sample': 0}, {'action': 'move', 'do': 'put', 'sample': 0}, {'action': 'move', 'do': 'put', 'sample': 1}, {'action': 'move', 'do': 'put', 'sample': 2}, {'action': 'move', 'do': 'put', 'sample': 3}, {'action': 'move', 'do': 'put', 'sample': 4}, {'action': 'move', 'do': 'weigh'}, {'action': 'move', 'do': 'weigh'}, {'action': 'move', 'do': 'weigh'}, {'action': 'move', 'do': 'weigh'}, {'action': 'move', 'do': 'name', 'sample': 0}, {'action': 'move', 'do': 'name', 'sample': 1}, {'action': 'move', 'do': 'name', 'sample': 2}, {'action': 'difficulty', 'level': 'easy'}]))


def mine_bunker_request(rng, last):
    """Sealed Doors: one of the requests listed in games/mine-bunker/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'a2'}, {'action': 'level', 'id': 'a3'}, {'action': 'level', 'id': 'a4'}, {'action': 'level', 'id': 'c3'}, {'action': 'level', 'id': 'f3'}, {'action': 'move', 'do': 'dial', 'i': 0, 'by': 1}, {'action': 'move', 'do': 'dial', 'i': 1, 'by': 1}, {'action': 'move', 'do': 'dial', 'i': 2, 'by': -1}, {'action': 'move', 'do': 'dial', 'i': 0, 'by': 10}, {'action': 'move', 'do': 'dial', 'i': 1, 'by': -100}, {'action': 'move', 'do': 'swap', 'i': 0, 'j': 1}, {'action': 'move', 'do': 'swap', 'i': 1, 'j': 2}, {'action': 'move', 'do': 'swap', 'i': 0, 'j': 3}, {'action': 'move', 'do': 'lever', 'i': 0}, {'action': 'move', 'do': 'lever', 'i': 1}, {'action': 'move', 'do': 'lever', 'i': 2}, {'action': 'move', 'do': 'lever', 'i': 3}, {'action': 'move', 'do': 'lever', 'i': 4}, {'action': 'move', 'do': 'try'}, {'action': 'move', 'do': 'try'}, {'action': 'move', 'do': 'try'}, {'action': 'difficulty', 'level': 'easy'}]))


def farm_rotation_request(rng, last):
    """Bed Turns: one of the requests listed in games/farm-rotation/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b3'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'plant', 'season': 0, 'bed': 0, 'crop': 'bean'}, {'action': 'move', 'do': 'plant', 'season': 0, 'bed': 1, 'crop': 'carrot'}, {'action': 'move', 'do': 'plant', 'season': 1, 'bed': 0, 'crop': 'cabbage'}, {'action': 'move', 'do': 'plant', 'season': 1, 'bed': 1, 'crop': 'bean'}, {'action': 'move', 'do': 'plant', 'season': 2, 'bed': 0, 'crop': 'clover'}, {'action': 'move', 'do': 'plant', 'season': 2, 'bed': 1, 'crop': 'cabbage'}, {'action': 'move', 'do': 'plant', 'season': 0, 'bed': 2, 'crop': 'clover'}, {'action': 'move', 'do': 'plant', 'season': 3, 'bed': 3, 'crop': 'onion'}, {'action': 'move', 'do': 'pull', 'season': 0, 'bed': 0}, {'action': 'difficulty', 'level': 'easy'}]))


def farm_water_request(rng, last):
    """Dry Furrows: one of the requests listed in games/farm-water/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'dig', 'r': 0, 'c': 0}, {'action': 'move', 'do': 'dig', 'r': 0, 'c': 1}, {'action': 'move', 'do': 'dig', 'r': 0, 'c': 2}, {'action': 'move', 'do': 'dig', 'r': 1, 'c': 0}, {'action': 'move', 'do': 'dig', 'r': 1, 'c': 1}, {'action': 'move', 'do': 'dig', 'r': 1, 'c': 2}, {'action': 'move', 'do': 'dig', 'r': 2, 'c': 1}, {'action': 'move', 'do': 'dig', 'r': 2, 'c': 2}, {'action': 'move', 'do': 'dig', 'r': 2, 'c': 3}, {'action': 'move', 'do': 'dig', 'r': 3, 'c': 1}, {'action': 'move', 'do': 'dig', 'r': 3, 'c': 3}, {'action': 'move', 'do': 'dig', 'r': 4, 'c': 2}, {'action': 'move', 'do': 'dig', 'r': 3, 'c': 2}, {'action': 'move', 'do': 'dig', 'r': 1, 'c': 3}, {'action': 'difficulty', 'level': 'easy'}]))


def farm_seeds_request(rng, last):
    """Seed Trays: one of the requests listed in games/farm-seeds/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'sow', 'seed': 0, 'bed': 0}, {'action': 'move', 'do': 'sow', 'seed': 1, 'bed': 1}, {'action': 'move', 'do': 'sow', 'seed': 2, 'bed': 2}, {'action': 'move', 'do': 'sow', 'seed': 3, 'bed': 3}, {'action': 'move', 'do': 'sow', 'seed': 4, 'bed': 4}, {'action': 'move', 'do': 'sow', 'seed': 5, 'bed': 5}, {'action': 'move', 'do': 'sow', 'seed': 0, 'bed': 1}, {'action': 'move', 'do': 'sow', 'seed': 1, 'bed': 0}, {'action': 'move', 'do': 'sow', 'seed': 6, 'bed': 6}, {'action': 'move', 'do': 'sow', 'seed': 7, 'bed': 7}, {'action': 'move', 'do': 'sow', 'seed': 2, 'bed': 3}, {'action': 'move', 'do': 'lift', 'bed': 0}, {'action': 'move', 'do': 'lift', 'bed': 1}, {'action': 'move', 'do': 'lift', 'bed': 3}, {'action': 'difficulty', 'level': 'easy'}]))


def farm_frost_request(rng, last):
    """Frost Cloths: one of the requests listed in games/farm-frost/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'lay', 'kind': 'square', 'turn': 0, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'lay', 'kind': 'square', 'turn': 0, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'lay', 'kind': 'strip', 'turn': 0, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'lay', 'kind': 'strip', 'turn': 1, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'lay', 'kind': 'pair', 'turn': 0, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'lay', 'kind': 'pair', 'turn': 1, 'r': 2, 'c': 5}, {'action': 'move', 'do': 'lay', 'kind': 'wide', 'turn': 0, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'lay', 'kind': 'square', 'turn': 0, 'r': 4, 'c': 4}, {'action': 'move', 'do': 'lift', 'r': 0, 'c': 0}, {'action': 'move', 'do': 'lift', 'r': 2, 'c': 2}, {'action': 'move', 'do': 'lift', 'r': 1, 'c': 1}, {'action': 'difficulty', 'level': 'easy'}]))


def farm_bees_request(rng, last):
    """Bee Rounds: one of the requests listed in games/farm-bees/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b3'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 4, 'c': 1}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 4, 'c': 4}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 5, 'c': 1}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 4, 'c': 5}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'fly', 'bee': 0, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 4, 'c': 1}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 4, 'c': 4}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 5, 'c': 1}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 4, 'c': 5}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'fly', 'bee': 1, 'r': 2, 'c': 4}, {'action': 'difficulty', 'level': 'easy'}]))


def farm_jars_request(rng, last):
    """Pantry Shelves: one of the requests listed in games/farm-jars/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'place', 'jar': 0, 's': 0, 'd': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'jar': 1, 's': 0, 'd': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'jar': 2, 's': 0, 'd': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'jar': 3, 's': 1, 'd': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'jar': 4, 's': 1, 'd': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'jar': 5, 's': 0, 'd': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'jar': 6, 's': 1, 'd': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'jar': 7, 's': 0, 'd': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'jar': 8, 's': 1, 'd': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'jar': 9, 's': 1, 'd': 1, 'c': 3}, {'action': 'move', 'do': 'lift', 's': 0, 'd': 0, 'c': 0}, {'action': 'move', 'do': 'lift', 's': 1, 'd': 0, 'c': 0}, {'action': 'move', 'do': 'lift', 's': 0, 'd': 1, 'c': 0}, {'action': 'difficulty', 'level': 'easy'}]))


def fogwalk_request(rng, last):
    """Fogwalk: one of the requests listed in games/fogwalk/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'start', 'valley': 'v1'}, {'action': 'start', 'valley': 'v4'}, {'action': 'start', 'valley': 'v12'}, {'action': 'start', 'valley': 'n-7'}, {'action': 'set', 'cell': 31}, {'action': 'set', 'cell': 24}, {'action': 'set', 'cell': 17}, {'action': 'set', 'cell': 10}, {'action': 'set', 'cell': 30}, {'action': 'set', 'cell': 58}, {'action': 'set', 'cell': 49}, {'action': 'lift', 'cell': 31}, {'action': 'lift', 'cell': 24}, {'action': 'lift', 'cell': 58}, {'action': 'pin', 'cell': 31}, {'action': 'pin', 'cell': 58}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'restart'}, {'action': 'leave'}]))


def assembly_line_request(rng, last):
    """Assembly Line: one of the requests listed in games/assembly-line/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'start', 'order': 'o1-1'}, {'action': 'start', 'order': 'o4-2'}, {'action': 'start', 'order': 'o6-3'}, {'action': 'start', 'order': 'free'}, {'action': 'place', 'cell': 1, 'tool': 'belt', 'dir': 1}, {'action': 'place', 'cell': 1, 'tool': 'saw', 'dir': 'auto'}, {'action': 'place', 'cell': 2, 'tool': 'belt', 'dir': 'auto'}, {'action': 'place', 'cell': 3, 'tool': 'long', 'dir': 1}, {'action': 'place', 'cell': 8, 'tool': 'bench-press', 'dir': 1}, {'action': 'place', 'cell': 7, 'tool': 'joiner', 'dir': 1}, {'action': 'place', 'cell': 13, 'tool': 'bench-lathe', 'dir': 2}, {'action': 'place', 'cell': 2, 'tool': 'thrower', 'dir': 'auto'}, {'action': 'place', 'cell': 1, 'tool': 'bench-saw', 'dir': 1}, {'action': 'place', 'cell': 10, 'tool': 'red', 'dir': 0}, {'action': 'rotate', 'cell': 1}, {'action': 'rotate', 'cell': 2}, {'action': 'erase', 'cell': 1}, {'action': 'erase', 'cell': 8}, {'action': 'clear'}, {'action': 'undo'}, {'action': 'run'}, {'action': 'run'}, {'action': 'run'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'book', 'order': 'o1-1'}, {'action': 'book', 'order': 'free'}, {'action': 'load', 'order': 'o1-1', 'index': 0}, {'action': 'load', 'order': 'free', 'index': 0}, {'action': 'leave'}]))


def orbital_postmaster_request(rng, last):
    """Orbital Postmaster: one of the requests listed in games/orbital-postmaster/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'difficulty', 'level': 'normal'}, {'action': 'difficulty', 'level': 'hard'}, {'action': 'start', 'round': 'r1-1'}, {'action': 'start', 'round': 'r3-5'}, {'action': 'start', 'round': 'r6-6'}, {'action': 'start', 'round': 'night-9'}, {'action': 'go', 'station': 'harbour'}, {'action': 'go', 'station': 'tansy'}, {'action': 'go', 'station': 'merrow'}, {'action': 'go', 'station': 'cinder'}, {'action': 'go', 'station': 'tumble'}, {'action': 'go', 'station': 'quill'}, {'action': 'load', 'stop': 0, 'parcel': 0}, {'action': 'load', 'stop': 0, 'parcel': 1}, {'action': 'load', 'stop': 1, 'parcel': 2}, {'action': 'load', 'stop': 2, 'parcel': 3}, {'action': 'undo'}, {'action': 'cut', 'keep': 0}, {'action': 'cut', 'keep': 2}, {'action': 'launch'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'hint'}, {'action': 'restart'}, {'action': 'leave'}]))


# Which games the harness drives how --------------------------------------------------------------

def observatory_starmap_request(rng, last):
    """Almanac Figures: one of the requests listed in games/observatory-starmap/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'join', 'star': 0}, {'action': 'move', 'do': 'join', 'star': 1}, {'action': 'move', 'do': 'join', 'star': 2}, {'action': 'move', 'do': 'join', 'star': 3}, {'action': 'move', 'do': 'join', 'star': 4}, {'action': 'move', 'do': 'join', 'star': 5}, {'action': 'move', 'do': 'join', 'star': 6}, {'action': 'move', 'do': 'join', 'star': 7}, {'action': 'move', 'do': 'join', 'star': 8}, {'action': 'move', 'do': 'join', 'star': 9}, {'action': 'move', 'do': 'join', 'star': 10}, {'action': 'move', 'do': 'join', 'star': 11}, {'action': 'move', 'do': 'join', 'star': 12}, {'action': 'move', 'do': 'join', 'star': 13}]))


def observatory_tuning_request(rng, last):
    """Two Needles: one of the requests listed in games/observatory-tuning/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'turn', 'knob': 0, 'by': 1}, {'action': 'move', 'do': 'turn', 'knob': 0, 'by': -1}, {'action': 'move', 'do': 'turn', 'knob': 1, 'by': 1}, {'action': 'move', 'do': 'turn', 'knob': 1, 'by': -1}, {'action': 'move', 'do': 'turn', 'knob': 0, 'by': 1}, {'action': 'move', 'do': 'turn', 'knob': 0, 'by': -1}, {'action': 'move', 'do': 'turn', 'knob': 1, 'by': 1}, {'action': 'move', 'do': 'turn', 'knob': 1, 'by': -1}, {'action': 'move', 'do': 'turn', 'knob': 0, 'by': 1}, {'action': 'move', 'do': 'turn', 'knob': 0, 'by': -1}, {'action': 'move', 'do': 'turn', 'knob': 1, 'by': 1}, {'action': 'move', 'do': 'turn', 'knob': 1, 'by': -1}]))


def observatory_decode_request(rng, last):
    """Loop Listener: one of the requests listed in games/observatory-decode/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'place', 'snatch': 1, 'at': 0}, {'action': 'move', 'do': 'place', 'snatch': 1, 'at': 2}, {'action': 'move', 'do': 'place', 'snatch': 1, 'at': 3}, {'action': 'move', 'do': 'place', 'snatch': 1, 'at': 5}, {'action': 'move', 'do': 'place', 'snatch': 1, 'at': 7}, {'action': 'move', 'do': 'place', 'snatch': 1, 'at': 9}, {'action': 'move', 'do': 'place', 'snatch': 2, 'at': 0}, {'action': 'move', 'do': 'place', 'snatch': 2, 'at': 2}, {'action': 'move', 'do': 'place', 'snatch': 2, 'at': 3}, {'action': 'move', 'do': 'place', 'snatch': 2, 'at': 5}, {'action': 'move', 'do': 'place', 'snatch': 2, 'at': 7}, {'action': 'move', 'do': 'place', 'snatch': 2, 'at': 9}, {'action': 'move', 'do': 'place', 'snatch': 3, 'at': 0}, {'action': 'move', 'do': 'place', 'snatch': 3, 'at': 2}, {'action': 'move', 'do': 'place', 'snatch': 3, 'at': 3}, {'action': 'move', 'do': 'place', 'snatch': 3, 'at': 5}, {'action': 'move', 'do': 'place', 'snatch': 3, 'at': 7}, {'action': 'move', 'do': 'place', 'snatch': 3, 'at': 9}, {'action': 'move', 'do': 'lift', 'snatch': 1}, {'action': 'move', 'do': 'lift', 'snatch': 2}, {'action': 'move', 'do': 'lift', 'snatch': 3}]))


def observatory_aiming_request(rng, last):
    """Dish Track: one of the requests listed in games/observatory-aiming/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'turn', 'way': 'L'}, {'action': 'move', 'do': 'turn', 'way': 'R'}, {'action': 'move', 'do': 'turn', 'way': 'U'}, {'action': 'move', 'do': 'turn', 'way': 'D'}, {'action': 'move', 'do': 'turn', 'way': 'H'}, {'action': 'move', 'do': 'turn', 'way': 'L'}, {'action': 'move', 'do': 'turn', 'way': 'R'}, {'action': 'move', 'do': 'turn', 'way': 'U'}, {'action': 'move', 'do': 'turn', 'way': 'D'}, {'action': 'move', 'do': 'turn', 'way': 'H'}, {'action': 'move', 'do': 'turn', 'way': 'L'}, {'action': 'move', 'do': 'turn', 'way': 'R'}, {'action': 'move', 'do': 'turn', 'way': 'U'}, {'action': 'move', 'do': 'turn', 'way': 'D'}, {'action': 'move', 'do': 'turn', 'way': 'H'}, {'action': 'move', 'do': 'cut', 'beat': 0}, {'action': 'move', 'do': 'cut', 'beat': 2}]))


def observatory_lenses_request(rng, last):
    """Lens Stack: one of the requests listed in games/observatory-lenses/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'place', 'slot': 0, 'lens': 's'}, {'action': 'move', 'do': 'place', 'slot': 0, 'lens': 'g'}, {'action': 'move', 'do': 'place', 'slot': 1, 'lens': 's'}, {'action': 'move', 'do': 'place', 'slot': 1, 'lens': 'g'}, {'action': 'move', 'do': 'place', 'slot': 2, 'lens': 's'}, {'action': 'move', 'do': 'place', 'slot': 2, 'lens': 'g'}, {'action': 'move', 'do': 'place', 'slot': 3, 'lens': 's'}, {'action': 'move', 'do': 'place', 'slot': 3, 'lens': 'g'}, {'action': 'move', 'do': 'place', 'slot': 4, 'lens': 's'}, {'action': 'move', 'do': 'place', 'slot': 4, 'lens': 'g'}, {'action': 'move', 'do': 'place', 'slot': 5, 'lens': 's'}, {'action': 'move', 'do': 'place', 'slot': 5, 'lens': 'g'}, {'action': 'move', 'do': 'place', 'slot': 3, 'lens': 'n'}, {'action': 'move', 'do': 'lift', 'slot': 1}, {'action': 'move', 'do': 'lift', 'slot': 4}]))


def observatory_catalogue_request(rng, last):
    """Night Plates: one of the requests listed in games/observatory-catalogue/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'e6'}, {'action': 'move', 'do': 'slide', 'night': 1, 'way': 'left'}, {'action': 'move', 'do': 'slide', 'night': 1, 'way': 'right'}, {'action': 'move', 'do': 'slide', 'night': 1, 'way': 'up'}, {'action': 'move', 'do': 'slide', 'night': 1, 'way': 'down'}, {'action': 'move', 'do': 'slide', 'night': 2, 'way': 'left'}, {'action': 'move', 'do': 'slide', 'night': 2, 'way': 'right'}, {'action': 'move', 'do': 'slide', 'night': 2, 'way': 'up'}, {'action': 'move', 'do': 'slide', 'night': 2, 'way': 'down'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 1, 'c': 1, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 1, 'c': 2, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 1, 'c': 3, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 1, 'c': 4, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 2, 'c': 1, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 2, 'c': 2, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 2, 'c': 3, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 2, 'c': 4, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 3, 'c': 1, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 3, 'c': 2, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 3, 'c': 3, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 0, 'r': 3, 'c': 4, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 1, 'c': 1, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 1, 'c': 2, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 1, 'c': 3, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 1, 'c': 4, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 2, 'c': 1, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 2, 'c': 2, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 2, 'c': 3, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 2, 'c': 4, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 3, 'c': 1, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 3, 'c': 2, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 3, 'c': 3, 'as': 'A'}, {'action': 'move', 'do': 'tag', 'night': 1, 'r': 3, 'c': 4, 'as': 'A'}]))


def smithy_heat_request(rng, last):
    """Colour of Heat: one of the requests listed in games/smithy-heat/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'work', 'heat': 0}, {'action': 'move', 'do': 'work', 'heat': 1}, {'action': 'move', 'do': 'work', 'heat': 2}, {'action': 'move', 'do': 'work', 'heat': 3}, {'action': 'move', 'do': 'work', 'heat': 4}, {'action': 'move', 'do': 'work', 'heat': 5}, {'action': 'move', 'do': 'work', 'heat': 6}, {'action': 'move', 'do': 'work', 'heat': 7}]))


def smithy_alloy_request(rng, last):
    """Scrap Crucible: one of the requests listed in games/smithy-alloy/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'put', 'scrap': 0, 'pot': 0}, {'action': 'move', 'do': 'put', 'scrap': 0, 'pot': 1}, {'action': 'move', 'do': 'put', 'scrap': 0, 'pot': 2}, {'action': 'move', 'do': 'put', 'scrap': 1, 'pot': 0}, {'action': 'move', 'do': 'put', 'scrap': 1, 'pot': 1}, {'action': 'move', 'do': 'put', 'scrap': 1, 'pot': 2}, {'action': 'move', 'do': 'put', 'scrap': 2, 'pot': 0}, {'action': 'move', 'do': 'put', 'scrap': 2, 'pot': 1}, {'action': 'move', 'do': 'put', 'scrap': 2, 'pot': 2}, {'action': 'move', 'do': 'put', 'scrap': 3, 'pot': 0}, {'action': 'move', 'do': 'put', 'scrap': 3, 'pot': 1}, {'action': 'move', 'do': 'put', 'scrap': 3, 'pot': 2}, {'action': 'move', 'do': 'put', 'scrap': 4, 'pot': 0}, {'action': 'move', 'do': 'put', 'scrap': 4, 'pot': 1}, {'action': 'move', 'do': 'put', 'scrap': 4, 'pot': 2}, {'action': 'move', 'do': 'put', 'scrap': 5, 'pot': 0}, {'action': 'move', 'do': 'put', 'scrap': 5, 'pot': 1}, {'action': 'move', 'do': 'put', 'scrap': 5, 'pot': 2}, {'action': 'move', 'do': 'put', 'scrap': 6, 'pot': 0}, {'action': 'move', 'do': 'put', 'scrap': 6, 'pot': 1}, {'action': 'move', 'do': 'put', 'scrap': 6, 'pot': 2}, {'action': 'move', 'do': 'put', 'scrap': 7, 'pot': 0}, {'action': 'move', 'do': 'put', 'scrap': 7, 'pot': 1}, {'action': 'move', 'do': 'put', 'scrap': 7, 'pot': 2}, {'action': 'move', 'do': 'put', 'scrap': 8, 'pot': 0}, {'action': 'move', 'do': 'put', 'scrap': 8, 'pot': 1}, {'action': 'move', 'do': 'put', 'scrap': 8, 'pot': 2}]))


def smithy_mould_request(rng, last):
    """Rising Air: one of the requests listed in games/smithy-mould/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'turn'}, {'action': 'move', 'do': 'cast'}, {'action': 'move', 'do': 'drill', 'r': 0, 'c': 0}, {'action': 'move', 'do': 'drill', 'r': 0, 'c': 1}, {'action': 'move', 'do': 'drill', 'r': 0, 'c': 2}, {'action': 'move', 'do': 'drill', 'r': 0, 'c': 3}, {'action': 'move', 'do': 'drill', 'r': 0, 'c': 4}, {'action': 'move', 'do': 'drill', 'r': 1, 'c': 0}, {'action': 'move', 'do': 'drill', 'r': 1, 'c': 1}, {'action': 'move', 'do': 'drill', 'r': 1, 'c': 2}, {'action': 'move', 'do': 'drill', 'r': 1, 'c': 3}, {'action': 'move', 'do': 'drill', 'r': 1, 'c': 4}, {'action': 'move', 'do': 'drill', 'r': 2, 'c': 0}, {'action': 'move', 'do': 'drill', 'r': 2, 'c': 1}, {'action': 'move', 'do': 'drill', 'r': 2, 'c': 2}, {'action': 'move', 'do': 'drill', 'r': 2, 'c': 3}, {'action': 'move', 'do': 'drill', 'r': 2, 'c': 4}, {'action': 'move', 'do': 'drill', 'r': 3, 'c': 0}, {'action': 'move', 'do': 'drill', 'r': 3, 'c': 1}, {'action': 'move', 'do': 'drill', 'r': 3, 'c': 2}, {'action': 'move', 'do': 'drill', 'r': 3, 'c': 3}, {'action': 'move', 'do': 'drill', 'r': 3, 'c': 4}, {'action': 'move', 'do': 'drill', 'r': 4, 'c': 0}, {'action': 'move', 'do': 'drill', 'r': 4, 'c': 1}, {'action': 'move', 'do': 'drill', 'r': 4, 'c': 2}, {'action': 'move', 'do': 'drill', 'r': 4, 'c': 3}, {'action': 'move', 'do': 'drill', 'r': 4, 'c': 4}]))


def smithy_order_request(rng, last):
    """Hammer Order: one of the requests listed in games/smithy-order/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'add', 'step': 0}, {'action': 'move', 'do': 'add', 'step': 1}, {'action': 'move', 'do': 'add', 'step': 2}, {'action': 'move', 'do': 'add', 'step': 3}, {'action': 'move', 'do': 'add', 'step': 4}, {'action': 'move', 'do': 'add', 'step': 5}, {'action': 'move', 'do': 'add', 'step': 6}, {'action': 'move', 'do': 'add', 'step': 7}, {'action': 'move', 'do': 'remove', 'at': 0}, {'action': 'move', 'do': 'remove', 'at': 1}, {'action': 'move', 'do': 'remove', 'at': 2}, {'action': 'move', 'do': 'remove', 'at': 3}]))


def smithy_rivets_request(rng, last):
    """Rivet Hold: one of the requests listed in games/smithy-rivets/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'rivet', 'hole': 0}, {'action': 'move', 'do': 'rivet', 'hole': 1}, {'action': 'move', 'do': 'rivet', 'hole': 2}, {'action': 'move', 'do': 'rivet', 'hole': 3}, {'action': 'move', 'do': 'rivet', 'hole': 4}, {'action': 'move', 'do': 'rivet', 'hole': 5}, {'action': 'move', 'do': 'rivet', 'hole': 6}, {'action': 'move', 'do': 'rivet', 'hole': 7}, {'action': 'move', 'do': 'rivet', 'hole': 8}, {'action': 'move', 'do': 'rivet', 'hole': 9}, {'action': 'move', 'do': 'rivet', 'hole': 10}, {'action': 'move', 'do': 'rivet', 'hole': 11}]))


def smithy_repair_request(rng, last):
    """Mend the Tool: one of the requests listed in games/smithy-repair/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 0, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 1, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 2, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'turn': 3, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 0, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 1, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 2, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 1, 'turn': 3, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 0, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 1, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 2, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 0, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 0, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 0, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 0, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 0, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 1, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 1, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 1, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 1, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 1, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 2, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 2, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 2, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 2, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 2, 'c': 4}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 3, 'c': 0}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 3, 'c': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 3, 'c': 2}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 3, 'c': 3}, {'action': 'move', 'do': 'place', 'piece': 2, 'turn': 3, 'r': 3, 'c': 4}, {'action': 'move', 'do': 'lift', 'piece': 0}, {'action': 'move', 'do': 'lift', 'piece': 1}, {'action': 'move', 'do': 'lift', 'piece': 2}]))


def library_catalogue_request(rng, last):
    """Catalogue Sort: one of the requests listed in games/library-catalogue/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'shelve', 'book': 0, 'slot': 0}, {'action': 'move', 'do': 'shelve', 'book': 1, 'slot': 1}, {'action': 'move', 'do': 'shelve', 'book': 2, 'slot': 2}, {'action': 'move', 'do': 'shelve', 'book': 3, 'slot': 3}, {'action': 'move', 'do': 'shelve', 'book': 0, 'slot': 2}, {'action': 'move', 'do': 'shelve', 'book': 1, 'slot': 0}, {'action': 'move', 'do': 'lift', 'slot': 0}, {'action': 'move', 'do': 'lift', 'slot': 2}]))


def library_torn_request(rng, last):
    """Torn Page: one of the requests listed in games/library-torn/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'place', 'piece': 0, 'spot': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'spot': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'spot': 2}, {'action': 'move', 'do': 'place', 'piece': 3, 'spot': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'spot': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'spot': 0}, {'action': 'move', 'do': 'lift', 'spot': 0}, {'action': 'move', 'do': 'lift', 'spot': 2}]))


def library_cipher_request(rng, last):
    """Margin Cipher: one of the requests listed in games/library-cipher/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'try', 'shift': 3}, {'action': 'move', 'do': 'try', 'shift': 7}, {'action': 'move', 'do': 'try', 'word': 2}, {'action': 'move', 'do': 'try', 'word': 9}, {'action': 'move', 'do': 'try', 'word': 4, 'shift': 5}, {'action': 'move', 'do': 'try', 'word': 11, 'shift': 2}]))


def library_order_request(rng, last):
    """Reading Order: one of the requests listed in games/library-order/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'swap', 'a': 0, 'b': 1}, {'action': 'move', 'do': 'swap', 'a': 1, 'b': 2}, {'action': 'move', 'do': 'swap', 'a': 2, 'b': 3}, {'action': 'move', 'do': 'swap', 'a': 0, 'b': 3}, {'action': 'move', 'do': 'swap', 'a': 3, 'b': 4}, {'action': 'move', 'do': 'swap', 'a': 4, 'b': 5}]))


def library_family_request(rng, last):
    """Family Tree: one of the requests listed in games/library-family/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'e6'}, {'action': 'move', 'do': 'put', 'name': 0, 'slot': 0}, {'action': 'move', 'do': 'put', 'name': 1, 'slot': 1}, {'action': 'move', 'do': 'put', 'name': 2, 'slot': 2}, {'action': 'move', 'do': 'put', 'name': 3, 'slot': 3}, {'action': 'move', 'do': 'put', 'name': 0, 'slot': 2}, {'action': 'move', 'do': 'put', 'name': 1, 'slot': 0}, {'action': 'move', 'do': 'put', 'name': 4, 'slot': 4}, {'action': 'move', 'do': 'lift', 'slot': 0}, {'action': 'move', 'do': 'lift', 'slot': 2}]))


def library_map_request(rng, last):
    """Map Restoration: one of the requests listed in games/library-map/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'place', 'piece': 0, 'spot': 0}, {'action': 'move', 'do': 'place', 'piece': 1, 'spot': 1}, {'action': 'move', 'do': 'place', 'piece': 2, 'spot': 2}, {'action': 'move', 'do': 'place', 'piece': 3, 'spot': 3}, {'action': 'move', 'do': 'place', 'piece': 0, 'spot': 2}, {'action': 'move', 'do': 'place', 'piece': 1, 'spot': 0}, {'action': 'move', 'do': 'lift', 'spot': 0}, {'action': 'move', 'do': 'lift', 'spot': 2}]))


def apothecary_boil_request(rng, last):
    """Boil Down: one of the requests listed in games/apothecary-boil/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'heat', 'step': 0}, {'action': 'move', 'do': 'heat', 'step': 1}, {'action': 'move', 'do': 'heat', 'step': 2}, {'action': 'move', 'do': 'heat', 'step': 3}]))


def apothecary_feast_request(rng, last):
    """Feast Plan: one of the requests listed in games/apothecary-feast/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'serve', 'course': 0, 'dish': 0}, {'action': 'move', 'do': 'serve', 'course': 0, 'dish': 1}, {'action': 'move', 'do': 'serve', 'course': 1, 'dish': 2}, {'action': 'move', 'do': 'serve', 'course': 1, 'dish': 3}, {'action': 'move', 'do': 'serve', 'course': 2, 'dish': 0}, {'action': 'move', 'do': 'remove', 'course': 0}]))


def apothecary_labels_request(rng, last):
    """Shelf Labels: one of the requests listed in games/apothecary-labels/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'put', 'name': 0, 'jar': 0}, {'action': 'move', 'do': 'put', 'name': 1, 'jar': 1}, {'action': 'move', 'do': 'put', 'name': 2, 'jar': 2}, {'action': 'move', 'do': 'put', 'name': 3, 'jar': 3}, {'action': 'move', 'do': 'put', 'name': 0, 'jar': 2}, {'action': 'move', 'do': 'lift', 'jar': 0}, {'action': 'move', 'do': 'lift', 'jar': 2}]))


def apothecary_pantry_request(rng, last):
    """Pantry Fit: one of the requests listed in games/apothecary-pantry/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'place', 'item': 0, 'spot': 0}, {'action': 'move', 'do': 'place', 'item': 1, 'spot': 1}, {'action': 'move', 'do': 'place', 'item': 2, 'spot': 3}, {'action': 'move', 'do': 'place', 'item': 3, 'spot': 4}, {'action': 'move', 'do': 'place', 'item': 4, 'spot': 6}, {'action': 'move', 'do': 'place', 'item': 0, 'spot': 8}, {'action': 'move', 'do': 'lift', 'item': 0}, {'action': 'move', 'do': 'lift', 'item': 2}]))


def apothecary_recipe_request(rng, last):
    """Taste Pot: one of the requests listed in games/apothecary-recipe/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'add', 'item': 0}, {'action': 'move', 'do': 'add', 'item': 1}, {'action': 'move', 'do': 'add', 'item': 2}, {'action': 'move', 'do': 'take', 'item': 0}, {'action': 'move', 'do': 'set', 'item': 1, 'amount': 3}, {'action': 'move', 'do': 'set', 'item': 2, 'amount': 0}, {'action': 'move', 'do': 'add', 'item': 3}]))


def apothecary_remedy_request(rng, last):
    """Remedy Book: one of the requests listed in games/apothecary-remedy/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'f5'}, {'action': 'move', 'do': 'pick', 'slot': 0, 'item': 0}, {'action': 'move', 'do': 'pick', 'slot': 0, 'item': 1}, {'action': 'move', 'do': 'pick', 'slot': 1, 'item': 0}, {'action': 'move', 'do': 'pick', 'slot': 1, 'item': 2}, {'action': 'move', 'do': 'pick', 'slot': 2, 'item': 0}, {'action': 'move', 'do': 'pick', 'slot': 3, 'item': 1}, {'action': 'move', 'do': 'drop', 'slot': 0}]))


def healer_bandage_request(rng, last):
    """Neat Wrap: one of the requests listed in games/healer-bandage/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'tap', 'cell': 0}, {'action': 'move', 'do': 'tap', 'cell': 1}, {'action': 'move', 'do': 'tap', 'cell': 2}, {'action': 'move', 'do': 'tap', 'cell': 3}, {'action': 'move', 'do': 'tap', 'cell': 4}, {'action': 'move', 'do': 'tap', 'cell': 5}, {'action': 'move', 'do': 'tap', 'cell': 6}, {'action': 'move', 'do': 'tap', 'cell': 7}, {'action': 'move', 'do': 'tap', 'cell': 8}, {'action': 'move', 'do': 'tap', 'cell': 9}, {'action': 'move', 'do': 'tap', 'cell': 10}, {'action': 'move', 'do': 'tap', 'cell': 11}, {'action': 'move', 'do': 'tap', 'cell': 12}, {'action': 'move', 'do': 'tap', 'cell': 13}]))


def healer_candles_request(rng, last):
    """Candle Evening: one of the requests listed in games/healer-candles/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'light', 'candle': 0}, {'action': 'move', 'do': 'light', 'candle': 1}, {'action': 'move', 'do': 'light', 'candle': 2}, {'action': 'move', 'do': 'light', 'candle': 3}, {'action': 'move', 'do': 'light', 'candle': 4}, {'action': 'move', 'do': 'light', 'candle': 5}, {'action': 'move', 'do': 'light', 'candle': 6}, {'action': 'move', 'do': 'light', 'candle': 7}, {'action': 'move', 'do': 'snuff', 'candle': 0}, {'action': 'move', 'do': 'snuff', 'candle': 2}]))


def healer_dreams_request(rng, last):
    """Dream Threads: one of the requests listed in games/healer-dreams/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'join', 'a': 0, 'b': 2, 'side': 1}, {'action': 'move', 'do': 'join', 'a': 1, 'b': 9, 'side': 0}, {'action': 'move', 'do': 'join', 'a': 3, 'b': 5, 'side': 1}, {'action': 'move', 'do': 'join', 'a': 4, 'b': 8, 'side': 0}, {'action': 'move', 'do': 'join', 'a': 6, 'b': 7, 'side': 0}, {'action': 'move', 'do': 'flip', 'at': 0}, {'action': 'move', 'do': 'cut', 'at': 1}, {'action': 'move', 'do': 'cut', 'at': 5}]))


def healer_drying_request(rng, last):
    """Drying Loft: one of the requests listed in games/healer-drying/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'place', 'item': 0, 'spot': 0}, {'action': 'move', 'do': 'place', 'item': 1, 'spot': 1}, {'action': 'move', 'do': 'place', 'item': 2, 'spot': 4}, {'action': 'move', 'do': 'place', 'item': 3, 'spot': 6}, {'action': 'move', 'do': 'place', 'item': 0, 'spot': 8}, {'action': 'move', 'do': 'place', 'item': 4, 'spot': 9}, {'action': 'move', 'do': 'place', 'item': 5, 'spot': 13}, {'action': 'move', 'do': 'lift', 'item': 0}, {'action': 'move', 'do': 'lift', 'item': 2}]))


def healer_garden_request(rng, last):
    """Stones and Stems: one of the requests listed in games/healer-garden/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'place', 'item': 0, 'spot': 0}, {'action': 'move', 'do': 'place', 'item': 1, 'spot': 1}, {'action': 'move', 'do': 'place', 'item': 2, 'spot': 2}, {'action': 'move', 'do': 'place', 'item': 3, 'spot': 3}, {'action': 'move', 'do': 'place', 'item': 4, 'spot': 5}, {'action': 'move', 'do': 'place', 'item': 5, 'spot': 6}, {'action': 'move', 'do': 'place', 'item': 0, 'spot': 7}, {'action': 'move', 'do': 'place', 'item': 1, 'spot': 9}, {'action': 'move', 'do': 'place', 'item': 2, 'spot': 12}, {'action': 'move', 'do': 'lift', 'item': 0}, {'action': 'move', 'do': 'lift', 'item': 1}]))


def healer_signs_request(rng, last):
    """Fog Casebook: one of the requests listed in games/healer-signs/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'action': 'move', 'do': 'mark', 'item': 0, 'to': 1}, {'action': 'move', 'do': 'mark', 'item': 1, 'to': 1}, {'action': 'move', 'do': 'mark', 'item': 2, 'to': 1}, {'action': 'move', 'do': 'mark', 'item': 3, 'to': 2}, {'action': 'move', 'do': 'mark', 'item': 0, 'to': 0}, {'action': 'move', 'do': 'mark', 'item': 4, 'to': 1}, {'action': 'move', 'do': 'mark', 'item': 1, 'to': 0}, {'action': 'move', 'do': 'tell'}, {'action': 'move', 'do': 'tell'}]))


FAKE_DOM_GAMES = ["aftermath", "canopy", "champ-de-mots", "continuum", "drift", "grid", "herd", "loop",
                  "sol", "thaw", "tide", "trade-empire"]
ENGINE_GAMES = ["signal", "chronicle", "lexis", "heist-committee", "lighthouse", "pocket-bazaar", "dead-reckoning", "logic-gates", "robot-script", "hull-repair", "station-medic", "stranded", "evidence-hunt", "reaction-bench", "rule-finder", "constellations", "mirror-lab", "picture-grid", "teach-the-machine", "zero-g-shift", "slingshot", "radio-decode", "robot-repair-shop", "ai-mistakes", "binary-bakery", "circuit-playground", "last-line", "material-match", "orbit-maths", "overclock", "pattern-match", "query-the-archive", "repair-the-ships-code", "fog-rescue", "water-works", "derelict-garden", "memory-archivist", "anomaly-catalogue", "food-bank", "housing-board", "shared-station", "saboteur-puzzle", "keep-talking", "undersleep", "terminal-logs", "loadout-lab", "glitch-hunter", "space-museum", "the-quiet-program", "night-cameras", "three-sides-of-the-story", "airlock-sorter", "salvage-yard", "workshop-joinery", "workshop-balance", "workshop-cutlist", "workshop-scaffold", "workshop-toolrack", "workshop-floorplan", "sawmill-stack", "sawmill-grain", "sawmill-belt", "sawmill-replant", "sawmill-sharpen", "sawmill-survey", "sonar-archive", "fogwalk", "assembly-line", "mine-veins", "mine-shoring", "mine-cart", "mine-air", "mine-assay", "mine-bunker", "orbital-postmaster", "library-catalogue", "library-torn", "library-cipher", "library-order", "library-family", "library-map", "farm-rotation", "farm-water", "farm-seeds", "farm-frost", "farm-bees", "farm-jars", "apothecary-boil", "apothecary-feast", "apothecary-labels", "apothecary-pantry", "apothecary-recipe", "apothecary-remedy", "bench-circuit", "bench-gears", "bench-salvage", "bench-calibrate", "bench-line", "bench-wiring", "observatory-starmap", "observatory-tuning", "observatory-decode", "observatory-aiming", "observatory-lenses", "observatory-catalogue", "tavern-seating", "tavern-tales", "tavern-voices", "tavern-table", "tavern-verse", "tavern-rumours", "healer-bandage", "healer-candles", "healer-dreams", "healer-drying", "healer-garden", "healer-signs", "smithy-heat", "smithy-alloy", "smithy-mould", "smithy-order", "smithy-rivets", "smithy-repair"]
def bench_circuit_request(rng, last):
    """Circuit Bench: one of the requests listed in games/bench-circuit/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b3'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'd6'}, {'action': 'level', 'id': 'e3'}, {'action': 'level', 'id': 'e6'}, {'action': 'move', 'do': 'place', 'edge': 'h-0-0', 'part': 'wire'}, {'action': 'move', 'do': 'place', 'edge': 'h-0-1', 'part': 'wire'}, {'action': 'move', 'do': 'place', 'edge': 'v-0-0', 'part': 'wire'}, {'action': 'move', 'do': 'place', 'edge': 'v-0-1', 'part': 'wire'}, {'action': 'move', 'do': 'place', 'edge': 'h-1-1', 'part': 'wire'}, {'action': 'move', 'do': 'place', 'edge': 'v-1-0', 'part': 'make-button'}, {'action': 'move', 'do': 'place', 'edge': 'h-2-0', 'part': 'make-dark'}, {'action': 'move', 'do': 'place', 'edge': 'v-2-2', 'part': 'break-button'}, {'action': 'move', 'do': 'place', 'edge': 'h-3-1', 'part': 'make-warm'}, {'action': 'move', 'do': 'place', 'edge': 'v-1-2', 'part': 'break-dark'}, {'action': 'move', 'do': 'take', 'edge': 'h-0-0'}, {'action': 'move', 'do': 'take', 'edge': 'v-0-1'}, {'action': 'difficulty', 'level': 'easy'}]))


def bench_gears_request(rng, last):
    """Gear Train: one of the requests listed in games/bench-gears/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a2'}, {'action': 'level', 'id': 'b3'}, {'action': 'level', 'id': 'c4'}, {'action': 'level', 'id': 'd2'}, {'action': 'level', 'id': 'e4'}, {'action': 'move', 'do': 'add', 'wheel': 0}, {'action': 'move', 'do': 'add', 'wheel': 1}, {'action': 'move', 'do': 'add', 'wheel': 2}, {'action': 'move', 'do': 'add', 'wheel': 3}, {'action': 'move', 'do': 'add', 'wheel': 4}, {'action': 'move', 'do': 'add', 'wheel': 5}, {'action': 'move', 'do': 'add', 'wheel': 6}, {'action': 'move', 'do': 'flip', 'at': 0}, {'action': 'move', 'do': 'flip', 'at': 1}, {'action': 'move', 'do': 'remove', 'at': 0}, {'action': 'move', 'do': 'remove', 'at': 1}, {'action': 'difficulty', 'level': 'easy'}]))


def bench_salvage_request(rng, last):
    """Strip Down: one of the requests listed in games/bench-salvage/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'c3'}, {'action': 'level', 'id': 'd4'}, {'action': 'level', 'id': 'e4'}, {'action': 'move', 'do': 'pull', 'part': 'p0'}, {'action': 'move', 'do': 'pull', 'part': 'p1'}, {'action': 'move', 'do': 'pull', 'part': 'p2'}, {'action': 'move', 'do': 'pull', 'part': 'p3'}, {'action': 'move', 'do': 'pull', 'part': 'p4'}, {'action': 'move', 'do': 'pull', 'part': 'p5'}, {'action': 'move', 'do': 'pull', 'part': 'p6'}, {'action': 'move', 'do': 'pull', 'part': 'p7'}, {'action': 'move', 'do': 'pull', 'part': 'p8'}, {'action': 'move', 'do': 'pull', 'part': 'p9'}, {'action': 'move', 'do': 'pull', 'part': 'p10'}, {'action': 'move', 'do': 'pull', 'part': 'p11'}, {'action': 'difficulty', 'level': 'easy'}]))


def bench_calibrate_request(rng, last):
    """Calibration Bench: one of the requests listed in games/bench-calibrate/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a2'}, {'action': 'level', 'id': 'b3'}, {'action': 'level', 'id': 'c1'}, {'action': 'level', 'id': 'd4'}, {'action': 'level', 'id': 'e2'}, {'action': 'move', 'do': 'turn', 'knob': 0, 'by': 1}, {'action': 'move', 'do': 'turn', 'knob': 0, 'by': -1}, {'action': 'move', 'do': 'turn', 'knob': 1, 'by': 1}, {'action': 'move', 'do': 'turn', 'knob': 1, 'by': -1}, {'action': 'move', 'do': 'turn', 'knob': 2, 'by': 1}, {'action': 'move', 'do': 'turn', 'knob': 2, 'by': -1}, {'action': 'move', 'do': 'turn', 'knob': 3, 'by': 1}, {'action': 'move', 'do': 'turn', 'knob': 3, 'by': -1}, {'action': 'difficulty', 'level': 'easy'}]))


def bench_line_request(rng, last):
    """Robot Line: one of the requests listed in games/bench-line/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a3'}, {'action': 'level', 'id': 'b5'}, {'action': 'level', 'id': 'c4'}, {'action': 'level', 'id': 'd2'}, {'action': 'level', 'id': 'e6'}, {'action': 'move', 'do': 'add', 'kind': 'bench'}, {'action': 'move', 'do': 'add', 'kind': 'long'}, {'action': 'move', 'do': 'add', 'kind': 'press'}, {'action': 'move', 'do': 'add', 'kind': 'arm'}, {'action': 'move', 'do': 'add', 'kind': 'twin'}, {'action': 'move', 'do': 'add', 'kind': 'cell'}, {'action': 'move', 'do': 'add', 'kind': 'post'}, {'action': 'move', 'do': 'add', 'kind': 'mind'}, {'action': 'move', 'do': 'add', 'kind': 'table'}, {'action': 'move', 'do': 'assign', 'job': 'j0', 'at': 0}, {'action': 'move', 'do': 'assign', 'job': 'j0', 'at': 1}, {'action': 'move', 'do': 'assign', 'job': 'j0', 'at': 2}, {'action': 'move', 'do': 'assign', 'job': 'j1', 'at': 0}, {'action': 'move', 'do': 'assign', 'job': 'j1', 'at': 1}, {'action': 'move', 'do': 'assign', 'job': 'j1', 'at': 2}, {'action': 'move', 'do': 'assign', 'job': 'j2', 'at': 0}, {'action': 'move', 'do': 'assign', 'job': 'j2', 'at': 1}, {'action': 'move', 'do': 'assign', 'job': 'j2', 'at': 2}, {'action': 'move', 'do': 'assign', 'job': 'j3', 'at': 0}, {'action': 'move', 'do': 'assign', 'job': 'j3', 'at': 1}, {'action': 'move', 'do': 'assign', 'job': 'j3', 'at': 2}, {'action': 'move', 'do': 'assign', 'job': 'j4', 'at': 0}, {'action': 'move', 'do': 'assign', 'job': 'j4', 'at': 1}, {'action': 'move', 'do': 'assign', 'job': 'j4', 'at': 2}, {'action': 'move', 'do': 'assign', 'job': 'j5', 'at': 0}, {'action': 'move', 'do': 'assign', 'job': 'j5', 'at': 1}, {'action': 'move', 'do': 'assign', 'job': 'j5', 'at': 2}, {'action': 'move', 'do': 'assign', 'job': 'j6', 'at': 0}, {'action': 'move', 'do': 'assign', 'job': 'j6', 'at': 1}, {'action': 'move', 'do': 'assign', 'job': 'j6', 'at': 2}, {'action': 'move', 'do': 'assign', 'job': 'j7', 'at': 0}, {'action': 'move', 'do': 'assign', 'job': 'j7', 'at': 1}, {'action': 'move', 'do': 'assign', 'job': 'j7', 'at': 2}, {'action': 'move', 'do': 'unassign', 'job': 'j0'}, {'action': 'move', 'do': 'shift', 'at': 0, 'by': 1}, {'action': 'move', 'do': 'remove', 'at': 1}, {'action': 'difficulty', 'level': 'easy'}]))


def bench_wiring_request(rng, last):
    """Wiring Diagram: one of the requests listed in games/bench-wiring/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b3'}, {'action': 'level', 'id': 'c2'}, {'action': 'level', 'id': 'd3'}, {'action': 'level', 'id': 'e4'}, {'action': 'move', 'do': 'wire', 'a': 'B1:0', 'b': 'B1:1'}, {'action': 'move', 'do': 'wire', 'a': 'B1:0', 'b': 'S1:1'}, {'action': 'move', 'do': 'wire', 'a': 'B1:0', 'b': 'L1:1'}, {'action': 'move', 'do': 'wire', 'a': 'B1:0', 'b': 'M1:1'}, {'action': 'move', 'do': 'wire', 'a': 'B1:1', 'b': 'S1:1'}, {'action': 'move', 'do': 'wire', 'a': 'B1:1', 'b': 'L1:1'}, {'action': 'move', 'do': 'wire', 'a': 'B1:1', 'b': 'M1:1'}, {'action': 'move', 'do': 'wire', 'a': 'S1:0', 'b': 'L1:0'}, {'action': 'move', 'do': 'wire', 'a': 'S1:0', 'b': 'M1:0'}, {'action': 'move', 'do': 'wire', 'a': 'S1:1', 'b': 'L1:0'}, {'action': 'move', 'do': 'wire', 'a': 'S1:1', 'b': 'M1:0'}, {'action': 'move', 'do': 'wire', 'a': 'L1:0', 'b': 'L1:1'}, {'action': 'move', 'do': 'wire', 'a': 'L1:0', 'b': 'M1:1'}, {'action': 'move', 'do': 'wire', 'a': 'L1:1', 'b': 'M1:1'}, {'action': 'move', 'do': 'cut', 'a': 'B1:0', 'b': 'B1:1'}, {'action': 'move', 'do': 'cut', 'a': 'B1:0', 'b': 'M1:0'}, {'action': 'move', 'do': 'cut', 'a': 'B1:1', 'b': 'L1:1'}, {'action': 'move', 'do': 'cut', 'a': 'S1:0', 'b': 'L1:1'}, {'action': 'move', 'do': 'cut', 'a': 'S1:1', 'b': 'M1:0'}, {'action': 'move', 'do': 'cut', 'a': 'L1:1', 'b': 'M1:0'}, {'action': 'difficulty', 'level': 'easy'}]))


def tavern_seating_request(rng, last):
    """The Long Table: one of the requests listed in games/tavern-seating/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'do': 'put', 'guest': 0, 'seat': 0, 'action': 'move'}, {'do': 'put', 'guest': 1, 'seat': 1, 'action': 'move'}, {'do': 'put', 'guest': 2, 'seat': 2, 'action': 'move'}, {'do': 'put', 'guest': 3, 'seat': 3, 'action': 'move'}, {'do': 'put', 'guest': 4, 'seat': 4, 'action': 'move'}, {'do': 'put', 'guest': 5, 'seat': 5, 'action': 'move'}, {'do': 'put', 'guest': 0, 'seat': 3, 'action': 'move'}, {'do': 'lift', 'seat': 0, 'action': 'move'}, {'do': 'lift', 'seat': 3, 'action': 'move'}]))


def tavern_tales_request(rng, last):
    """Three Tellings: one of the requests listed in games/tavern-tales/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'do': 'shift', 'card': 0, 'to': 0, 'action': 'move'}, {'do': 'shift', 'card': 0, 'to': 2, 'action': 'move'}, {'do': 'shift', 'card': 0, 'to': 4, 'action': 'move'}, {'do': 'shift', 'card': 1, 'to': 0, 'action': 'move'}, {'do': 'shift', 'card': 1, 'to': 2, 'action': 'move'}, {'do': 'shift', 'card': 1, 'to': 4, 'action': 'move'}, {'do': 'shift', 'card': 2, 'to': 0, 'action': 'move'}, {'do': 'shift', 'card': 2, 'to': 2, 'action': 'move'}, {'do': 'shift', 'card': 2, 'to': 4, 'action': 'move'}, {'do': 'shift', 'card': 3, 'to': 0, 'action': 'move'}, {'do': 'shift', 'card': 3, 'to': 2, 'action': 'move'}, {'do': 'shift', 'card': 3, 'to': 4, 'action': 'move'}, {'do': 'shift', 'card': 4, 'to': 0, 'action': 'move'}, {'do': 'shift', 'card': 4, 'to': 2, 'action': 'move'}, {'do': 'shift', 'card': 4, 'to': 4, 'action': 'move'}]))


def tavern_voices_request(rng, last):
    """Overheard at the Stove: one of the requests listed in games/tavern-voices/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'do': 'put', 'speaker': 0, 'remark': 0, 'action': 'move'}, {'do': 'put', 'speaker': 0, 'remark': 1, 'action': 'move'}, {'do': 'put', 'speaker': 0, 'remark': 2, 'action': 'move'}, {'do': 'put', 'speaker': 0, 'remark': 3, 'action': 'move'}, {'do': 'put', 'speaker': 1, 'remark': 0, 'action': 'move'}, {'do': 'put', 'speaker': 1, 'remark': 1, 'action': 'move'}, {'do': 'put', 'speaker': 1, 'remark': 2, 'action': 'move'}, {'do': 'put', 'speaker': 1, 'remark': 3, 'action': 'move'}, {'do': 'put', 'speaker': 2, 'remark': 0, 'action': 'move'}, {'do': 'put', 'speaker': 2, 'remark': 1, 'action': 'move'}, {'do': 'put', 'speaker': 2, 'remark': 2, 'action': 'move'}, {'do': 'put', 'speaker': 2, 'remark': 3, 'action': 'move'}, {'do': 'put', 'speaker': 3, 'remark': 0, 'action': 'move'}, {'do': 'put', 'speaker': 3, 'remark': 1, 'action': 'move'}, {'do': 'put', 'speaker': 3, 'remark': 2, 'action': 'move'}, {'do': 'put', 'speaker': 3, 'remark': 3, 'action': 'move'}, {'do': 'lift', 'remark': 0, 'action': 'move'}, {'do': 'lift', 'remark': 2, 'action': 'move'}]))


def tavern_table_request(rng, last):
    """Keeper's Table: one of the requests listed in games/tavern-table/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'do': 'take', 'at': 0, 'n': 1, 'action': 'move'}, {'do': 'take', 'at': 0, 'n': 2, 'action': 'move'}, {'do': 'take', 'at': 0, 'n': 3, 'action': 'move'}, {'do': 'take', 'at': 1, 'n': 1, 'action': 'move'}, {'do': 'take', 'at': 1, 'n': 2, 'action': 'move'}, {'do': 'take', 'at': 1, 'n': 3, 'action': 'move'}, {'do': 'take', 'at': 2, 'n': 1, 'action': 'move'}, {'do': 'take', 'at': 2, 'n': 2, 'action': 'move'}, {'do': 'take', 'at': 2, 'n': 3, 'action': 'move'}]))


def tavern_verse_request(rng, last):
    """Singer's Verses: one of the requests listed in games/tavern-verse/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'do': 'put', 'line': 0, 'slot': 0, 'action': 'move'}, {'do': 'put', 'line': 0, 'slot': 1, 'action': 'move'}, {'do': 'put', 'line': 0, 'slot': 2, 'action': 'move'}, {'do': 'put', 'line': 0, 'slot': 3, 'action': 'move'}, {'do': 'put', 'line': 1, 'slot': 0, 'action': 'move'}, {'do': 'put', 'line': 1, 'slot': 1, 'action': 'move'}, {'do': 'put', 'line': 1, 'slot': 2, 'action': 'move'}, {'do': 'put', 'line': 1, 'slot': 3, 'action': 'move'}, {'do': 'put', 'line': 2, 'slot': 0, 'action': 'move'}, {'do': 'put', 'line': 2, 'slot': 1, 'action': 'move'}, {'do': 'put', 'line': 2, 'slot': 2, 'action': 'move'}, {'do': 'put', 'line': 2, 'slot': 3, 'action': 'move'}, {'do': 'put', 'line': 3, 'slot': 0, 'action': 'move'}, {'do': 'put', 'line': 3, 'slot': 1, 'action': 'move'}, {'do': 'put', 'line': 3, 'slot': 2, 'action': 'move'}, {'do': 'put', 'line': 3, 'slot': 3, 'action': 'move'}, {'do': 'lift', 'slot': 0, 'action': 'move'}, {'do': 'lift', 'slot': 2, 'action': 'move'}]))


def tavern_rumours_request(rng, last):
    """Who Started It: one of the requests listed in games/tavern-rumours/register.json (scripts/register_game.py)."""
    return dict(rng.choice([{'action': 'reset'}, {'action': 'open'}, {'action': 'next'}, {'action': 'undo'}, {'action': 'clear'}, {'action': 'hint'}, {'action': 'show'}, {'action': 'difficulty', 'level': 'easy'}, {'action': 'level', 'id': 'a1'}, {'action': 'level', 'id': 'b2'}, {'action': 'level', 'id': 'd5'}, {'do': 'put', 'rumour': 0, 'person': 0, 'action': 'move'}, {'do': 'put', 'rumour': 0, 'person': 1, 'action': 'move'}, {'do': 'put', 'rumour': 0, 'person': 2, 'action': 'move'}, {'do': 'put', 'rumour': 0, 'person': 3, 'action': 'move'}, {'do': 'put', 'rumour': 0, 'person': 4, 'action': 'move'}, {'do': 'put', 'rumour': 0, 'person': 5, 'action': 'move'}, {'do': 'put', 'rumour': 0, 'person': 6, 'action': 'move'}, {'do': 'put', 'rumour': 0, 'person': 7, 'action': 'move'}, {'do': 'put', 'rumour': 1, 'person': 0, 'action': 'move'}, {'do': 'put', 'rumour': 1, 'person': 1, 'action': 'move'}, {'do': 'put', 'rumour': 1, 'person': 2, 'action': 'move'}, {'do': 'put', 'rumour': 1, 'person': 3, 'action': 'move'}, {'do': 'put', 'rumour': 1, 'person': 4, 'action': 'move'}, {'do': 'put', 'rumour': 1, 'person': 5, 'action': 'move'}, {'do': 'put', 'rumour': 1, 'person': 6, 'action': 'move'}, {'do': 'put', 'rumour': 1, 'person': 7, 'action': 'move'}, {'do': 'lift', 'rumour': 0, 'action': 'move'}, {'do': 'lift', 'rumour': 1, 'action': 'move'}]))


ALL_GAMES = sorted(FAKE_DOM_GAMES + ENGINE_GAMES)
