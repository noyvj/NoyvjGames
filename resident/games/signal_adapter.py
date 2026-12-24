"""Signal as a game the resident can play: a text view, a list of legal moves, and a checked way to make one.

The adapter talks to the REAL engine (games/signal/signal_actions.handle_dict) on a local, throw-away copy of the
player state: it never touches a browser, a save, the backend, a leaderboard or a rating.

What the player sees (and ONLY this): the board size, how many transmitters there are, the radius rule, the ping
budget and par (the page shows par too), every reading so far, its own markers, and (Easy only, as on the page) the
shaded tiles a reading still allows. The hidden transmitters and the answer are never in the view until the puzzle is
finished, exactly as in the page.

Move ids (short, case-insensitive on the way in, canonical on the way out; a tile is a label such as ``E5``: column
letter, then 1-based row):
    ping:E5    listen at a tile that has not been pinged yet (while pings are left)
    mark:C4    put a marker on an interior tile (never the outer ring; at most k markers)
    unmark:C4  take a marker back
    clear      take every marker back (only if there is one)
    commit     judge the markers (only when exactly k are placed)
    giveup     end the puzzle as lost

Every pick goes through ``apply()``: it must be in ``legal_moves()``, then the engine runs it, and the adapter checks
that the engine really did what was asked. An illegal pick changes nothing and is counted as a rejected pick.
"""

import datetime
import random

from resident.games.engine import fresh_engine

GAME_ID = "signal"

# What the resident may pick between. daily = the puzzle of a UTC date; practice = a puzzle from a share code.
MODES = ("daily_easy", "daily_hard", "practice")
_DAILY_PRESET = {"daily_easy": "easy", "daily_hard": "hard"}

# The only keys the player-visible data (observation()) is allowed to have; a test pins this list.
OBSERVATION_KEYS = (
    "game", "mode", "label", "kind", "date", "code", "n", "k", "radius", "spacing", "budget", "par", "pings_left",
    "pings", "marks", "possible", "status", "can_commit", "interior", "result", "reveal",
)

_CODE_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # Crockford base32, the same as the engine's practice codes
_PRESET_LETTER = {"easy": "E", "hard": "H", "wide": "W", "bigsky": "B"}


class AdapterError(Exception):
    """The adapter and the engine disagree (a bug, not a bad pick)."""


class MoveResult:
    """What happened to one pick."""

    def __init__(self, move, applied, error=None, message=None, finished=False):
        self.move = move
        self.applied = applied
        self.error = error
        self.message = message
        self.finished = finished

    @property
    def ok(self):
        return self.applied

    def __repr__(self):
        return "MoveResult(%r, applied=%r, error=%r)" % (self.move, self.applied, self.error)


def practice_code_for(seed, preset="easy"):
    """A practice code ("P-" + preset letter + 5 characters) derived from a seed, so a run is reproducible.
    Uses only random.random(), which is stable across Python versions."""
    rng = random.Random(int(seed))
    body = "".join(_CODE_ALPHABET[int(rng.random() * len(_CODE_ALPHABET))] for _ in range(5))
    return "P-%s%s" % (_PRESET_LETTER[preset], body)


def tile_label(r, c):
    return "%s%d" % (chr(ord("A") + c), r + 1)


def parse_tile(text):
    """(r, c) for a label like 'E5' (case-insensitive), else None."""
    if not isinstance(text, str) or len(text) < 2:
        return None
    letter, digits = text[0].upper(), text[1:]
    if not ("A" <= letter <= "Z") or not digits.isdigit():
        return None
    return int(digits) - 1, ord(letter) - ord("A")


class SignalGame:
    """One Signal puzzle on a fresh local engine.

    mode: daily_easy | daily_hard (needs ``date``) | practice (``code``, or a code derived from ``seed``; ``preset``
    picks the board for a derived code: easy, hard, wide, bigsky).
    date: a fixed UTC date "YYYY-MM-DD" (the engine clock is set to it, so the puzzle is a pure function of it).
    saves: earlier save data (the game's own get_state() dicts), merged in by the game's load_state before the puzzle is
    opened; ``saves_refused`` counts any the game would not take.
    """

    game_id = GAME_ID

    def __init__(self, mode, date=None, code=None, seed=0, preset="easy", saves=()):
        if mode not in MODES:
            raise ValueError("unknown Signal mode %r (use one of %s)" % (mode, ", ".join(MODES)))
        if date is None:
            date = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        try:
            today = datetime.date.fromisoformat(date)
        except (TypeError, ValueError):
            raise ValueError("date must be YYYY-MM-DD, got %r" % (date,))
        self.mode = mode
        self.date = date
        self.seed = int(seed)
        self._engine = fresh_engine(today, rng_seed=self.seed)
        self._log = []             # every pick, in order: {"move", "applied", "error"}
        self._applied = []         # canonical ids of picks the engine accepted
        self._rejected = 0
        self._repeats = 0
        self._capped = None        # a reason, if the runner ended the game on a cap
        self._gave_up = False
        self._last_message = None
        first = self._call("reset")
        if not first["ok"]:
            raise AdapterError("engine reset failed: %s" % first["error"])
        self.saves_refused = sum(1 for data in saves if data and not self._engine.load_state(data))
        if mode == "practice":
            if code is None:
                code = practice_code_for(self.seed, preset)
            resp = self._call("practice", code=code)
        else:
            resp = self._call("open", date=date, mode=_DAILY_PRESET[mode])
        if not resp["ok"]:
            raise ValueError("could not open the puzzle: %s" % resp["error"])
        self._view = resp["view"]

    # ------------------------------------------------------------------ engine plumbing

    def _call(self, action, **kwargs):
        req = {"action": action}
        req.update(kwargs)
        resp = self._engine.handle_dict(req)
        if resp.get("view") is not None:
            self._view = resp["view"]
        return resp

    @property
    def engine(self):
        return self._engine

    # ------------------------------------------------------------------ what the player sees

    def title(self):
        v = self._view
        return "%s [%s%s]" % (v["session"]["label"], self.mode, ", " + v["session"]["date"] if v["session"]["date"] else "")

    def save_data(self):
        """The game's own save, the same shape the site's Save button stores."""
        return self._engine.get_state()

    def is_finished(self):
        return self._view["status"] in ("won", "lost")

    def observation(self):
        """The player-visible facts as plain data (keys: OBSERVATION_KEYS). No hidden answer before the puzzle ends."""
        v = self._view
        board = v["board"]
        n = board["n"]
        finished = self.is_finished()
        result = None
        reveal = None
        if finished and v["result"] is not None:
            res = v["result"]
            result = {"won": bool(res["won"]), "pings_used": res["pings_used"], "par": res["par"],
                      "under_par": bool(res["under_par"])}
            reveal = [tile_label(r, c) for r, c in (v["truth"] or [])]
        return {
            "game": GAME_ID,
            "mode": self.mode,
            "label": v["session"]["label"],
            "kind": v["session"]["type"],
            "date": v["session"]["date"],
            "code": v["session"]["code"],
            "n": n,
            "k": board["k"],
            "radius": board["radius"],
            "spacing": board["spacing"],
            "budget": board["budget"],
            "par": board["par"],
            "pings_left": v["pings_left"],
            "pings": [{"tile": tile_label(p["r"], p["c"]), "r": p["r"], "c": p["c"], "reading": p["v"]} for p in v["pings"]],
            "marks": [tile_label(r, c) for r, c in v["marks"]],
            "possible": None if v["possible"] is None else [tile_label(r, c) for r, c in v["possible"]],
            "status": v["status"],
            "can_commit": bool(v["can_commit"]),
            "interior": {"first": 1, "last": n - 2},
            "result": result,
            "reveal": reveal,
        }

    def text_view(self):
        """A compact text picture of the board for the player (or a language model)."""
        o = self.observation()
        n = o["n"]
        reading = {(p["r"], p["c"]): p["reading"] for p in o["pings"]}
        marked = set(parse_tile(t) for t in o["marks"])
        possible = None if o["possible"] is None else set(parse_tile(t) for t in o["possible"])
        lines = []
        lines.append("SIGNAL  %s" % self.title())
        lines.append(
            "Grid %dx%d. %d hidden transmitters, never on the outer ring (tiles %s to %s only). A ping on a tile reads the "
            "SUM over all transmitters of max(0, %d - distance), distance counted in steps (no diagonals)."
            % (n, n, o["k"], tile_label(1, 1), tile_label(n - 2, n - 2), o["radius"])
        )
        lines.append("Transmitters are at least %d steps apart. Pings left %d of %d. Par %d pings." % (
            o["spacing"], o["pings_left"], o["budget"], o["par"]))
        header = "    " + "".join(" %s " % chr(ord("A") + c) for c in range(n))
        lines.append(header)
        for r in range(n):
            cells = []
            for c in range(n):
                if (r, c) in reading:
                    mark = "X" if (r, c) in marked else ""
                    cells.append(("%d%s" % (reading[(r, c)], mark) if reading[(r, c)] >= 10 else " %d%s" % (reading[(r, c)], mark)).ljust(3))
                elif (r, c) in marked:
                    cells.append(" X ")
                elif possible is not None and (r, c) in possible:
                    cells.append(" + ")
                else:
                    cells.append(" . ")
            lines.append("%2d  %s" % (r + 1, "".join(cells)))
        legend = "Key: number = reading at a pinged tile, X = your marker, . = untried"
        if possible is not None:
            legend += ", + = a tile that could still hold a transmitter"
        lines.append(legend)
        lines.append("Readings in order: %s" % (", ".join("%s=%d" % (p["tile"], p["reading"]) for p in o["pings"]) or "none yet"))
        lines.append("Markers %d of %d: %s" % (len(o["marks"]), o["k"], " ".join(o["marks"]) or "none"))
        if self.is_finished():
            res = o["result"]
            lines.append("FINISHED: %s in %d pings (par %d). The transmitters were at %s." % (
                "WON" if res["won"] else "LOST", res["pings_used"], res["par"], " ".join(sorted(o["reveal"]))))
        else:
            lines.append("Status: in progress.")
            lines.append(self.legal_summary())
        return "\n".join(lines)

    # ------------------------------------------------------------------ legal moves

    def legal_moves(self):
        """Every move id that may be picked right now, as canonical short ids. Empty once the puzzle is finished."""
        if self.is_finished():
            return []
        o = self.observation()
        n = o["n"]
        pinged = set((p["r"], p["c"]) for p in o["pings"])
        marked = [parse_tile(t) for t in o["marks"]]
        moves = []
        if o["pings_left"] > 0:
            moves += ["ping:" + tile_label(r, c) for r in range(n) for c in range(n) if (r, c) not in pinged]
        if len(marked) < o["k"]:
            moves += ["mark:" + tile_label(r, c) for r in range(1, n - 1) for c in range(1, n - 1) if (r, c) not in marked]
        moves += ["unmark:" + tile_label(r, c) for r, c in marked]
        if marked:
            moves.append("clear")
        if o["can_commit"]:
            moves.append("commit")
        moves.append("giveup")
        return moves

    def legal_summary(self):
        """The legal moves as a few compact lines for the text view."""
        moves = self.legal_moves()
        by_verb = {}
        for m in moves:
            verb, _, tile = m.partition(":")
            by_verb.setdefault(verb, []).append(tile)
        lines = ["Legal moves (send exactly one id):"]
        if "ping" in by_verb:
            lines.append("  ping:<tile>   untried tiles: %s" % " ".join(by_verb["ping"]))
        if "mark" in by_verb:
            lines.append("  mark:<tile>   interior tiles (%s to %s) without a marker" % (
                tile_label(1, 1), tile_label(self._view["board"]["n"] - 2, self._view["board"]["n"] - 2)))
        if "unmark" in by_verb:
            lines.append("  unmark:<tile> marked tiles: %s" % " ".join(by_verb["unmark"]))
        for verb, text in (("clear", "take every marker back"), ("commit", "judge your markers (final)"),
                           ("giveup", "end the puzzle as lost")):
            if verb in by_verb:
                lines.append("  %s   %s" % (verb, text))
        return "\n".join(lines)

    def public_candidates(self, limit=24):
        """Transmitter sets that fit every reading so far, as (list of sorted (r, c) tuples, complete).

        Derived ONLY from the readings the player has already seen (the engine's own solver run on the visible pings),
        so it is what a careful player could work out. A fake player uses it; the text view does not include it."""
        board = self._engine.board_for(self._view["session"]["mode"])
        n = board.n
        pings = [(p["r"] * n + p["c"], p["v"]) for p in self._view["pings"]]
        sols, complete = self._engine.solve(board, pings, limit=limit)
        return [sorted((cell // n, cell % n) for cell in sol) for sol in sols], complete

    # ------------------------------------------------------------------ making a move

    def _normalise(self, move):
        if not isinstance(move, str):
            return None
        text = move.strip()
        verb, sep, tile = text.partition(":")
        verb = verb.strip().lower()
        if not sep:
            return verb
        return "%s:%s" % (verb, tile.strip().upper())

    def apply(self, move):
        """Make one move. It must be one of ``legal_moves()``; the engine then runs it and the adapter checks the result.
        An illegal pick changes nothing and returns a MoveResult with ``applied`` False."""
        canon = self._normalise(move)
        legal = self.legal_moves()
        if canon is None or canon not in set(legal):
            self._rejected += 1
            if canon in self._applied:
                self._repeats += 1
            reason = "not a legal move now: %r" % (move,)
            self._log.append({"move": move, "applied": False, "error": reason})
            return MoveResult(move, False, error=reason)
        verb, _, tile = canon.partition(":")
        rc = parse_tile(tile) if tile else None
        if verb == "ping":
            resp = self._call("ping", r=rc[0], c=rc[1])
        elif verb in ("mark", "unmark"):
            resp = self._call("mark", r=rc[0], c=rc[1])  # the engine's mark toggles
        elif verb == "clear":
            resp = self._call("clear_marks")
        elif verb == "commit":
            resp = self._call("commit")
        elif verb == "giveup":
            resp = self._call("give_up")
            self._gave_up = True
        else:  # pragma: no cover -- legal_moves never produces another verb
            raise AdapterError("unhandled verb %r" % verb)
        if not resp["ok"]:
            self._rejected += 1
            self._log.append({"move": canon, "applied": False, "error": resp["error"]})
            return MoveResult(canon, False, error="the engine refused it: %s" % resp["error"])
        self._check_effect(verb, rc)
        if verb == "unmark" and self._applied and self._applied[-1] == "mark:" + tile:
            self._repeats += 1  # took back the marker it had just placed
        self._applied.append(canon)
        self._last_message = resp["message"]
        self._log.append({"move": canon, "applied": True, "error": None})
        return MoveResult(canon, True, message=resp["message"], finished=self.is_finished())

    def _check_effect(self, verb, rc):
        """The engine must have done what was asked; a mismatch is a bug in the adapter or the engine."""
        v = self._view
        if verb == "ping":
            if not any(p["r"] == rc[0] and p["c"] == rc[1] for p in v["pings"]):
                raise AdapterError("ping %s did not register" % tile_label(*rc))
        elif verb == "mark":
            if [rc[0], rc[1]] not in [list(m) for m in v["marks"]]:
                raise AdapterError("mark %s did not register" % tile_label(*rc))
        elif verb == "unmark":
            if [rc[0], rc[1]] in [list(m) for m in v["marks"]]:
                raise AdapterError("unmark %s did not register" % tile_label(*rc))
        elif verb == "clear":
            if v["marks"]:
                raise AdapterError("clear left markers behind")
        elif verb in ("commit", "giveup"):
            if v["status"] not in ("won", "lost"):
                raise AdapterError("%s did not finish the puzzle" % verb)

    def end_game(self, reason):
        """The runner calls this when a cap is hit: end the puzzle as lost and remember why."""
        if self.is_finished():
            return
        self._capped = reason
        self._call("give_up")
        self._gave_up = True

    # ------------------------------------------------------------------ reporting

    def outcome(self):
        """Finished?, won?, par, pings used (a plain dict; the numbers the page's result card shows)."""
        o = self.observation()
        res = o["result"]
        used = res["pings_used"] if res else len(o["pings"])
        return {
            "finished": self.is_finished(),
            "won": bool(res and res["won"]),
            "par": o["par"],
            "pings_used": used,
            "budget": o["budget"],
            "under_par": bool(res and res["under_par"]),
            "gave_up": self._gave_up,
            "capped": self._capped,
        }

    def signals(self):
        """Plain measurable facts about this session, for the style-fit step (resident/fit.py). Numbers and flags only."""
        o = self.observation()
        out = self.outcome()
        n = o["n"]
        pings = o["pings"]
        k = o["k"]
        if out["finished"]:
            truth = set(parse_tile(t) for t in (o["reveal"] or []))
            guess = set(tuple(g) for g in (self._view["guess"] or []))
            right = len(truth & guess)
        else:
            right = 0
        boundary = sum(1 for p in pings if p["r"] in (0, n - 1) or p["c"] in (0, n - 1))
        zero = sum(1 for p in pings if p["reading"] == 0)
        overlap = sum(1 for p in pings if p["reading"] > o["radius"])
        return {
            "game": GAME_ID,
            "mode": self.mode,
            "finished": out["finished"],
            "won": out["won"],
            "gave_up": out["gave_up"],
            "capped": out["capped"],
            "par": out["par"],
            "budget": out["budget"],
            "pings_used": out["pings_used"],
            "pings_vs_par": out["pings_used"] - out["par"],
            "par_beaten": bool(out["won"] and out["pings_used"] < out["par"]),
            "fraction_solved": (right / float(k)) if k else 0.0,
            "repeated_moves": self._repeats,
            "boundary_moves": boundary,
            "zero_readings": zero,
            "overlap_readings": overlap,
            "moves_applied": len(self._applied),
            "moves_rejected": self._rejected,
            "ping_log": [[p["tile"], p["reading"]] for p in pings],
        }
