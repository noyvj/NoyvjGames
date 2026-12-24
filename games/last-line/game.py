"""Last Line -- the engine's single entry point (the Zero-G Shift pattern).

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. Nothing here reads a
clock; the only randomness is the code of a brand-new endless garden (shared/seed.py).

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                    the current view
  build {pad, kind}       put a tower on a plinth
  upgrade {pad}           improve a tower
  sell {pad}              take a tower down (full refund if it was bought since the last wave)
  send                    send the next wave: it is resolved at once and the reply carries its event log for the replay
  new {code?}             a new endless run, with a fresh garden or the one a code names
"""

import json

import seed as noyvj_seed

import run as run_mod
import view as view_mod

GAME_SLUG = "last-line"


def _cell(value):
    return value if isinstance(value, int) and not isinstance(value, bool) else -1


class Game:
    def __init__(self):
        self.run = run_mod.Run()
        self.last = None              # the summary of the last wave sent (not saved)

    def view(self, message="", ok=True, replay=None):
        run = self.run
        board, paths = view_mod.board(run)
        rows = view_mod.pad_rows(run, paths)
        out = {"ok": ok, "message": message, "board": board, "pads": rows, "shop": view_mod.shop(run), "wave": view_mod.wave_preview(run),
               "words": view_mod.words(run, board, rows), "last": self.last,
               "run": {"mode": run.mode, "seed": run.seed, "wave": run.wave, "gold": run.gold, "lives": run.lives, "max_lives": run.max_lives,
                       "over": run.over, "built": len(run.towers)}}
        if replay:
            out["replay"] = replay
        return out

    # ---- actions ---------------------------------------------------------------------------------------------------
    def build(self, pad, kind):
        ok, message = self.run.build(_cell(pad), kind if isinstance(kind, str) else "")
        return self.view(message, ok)

    def upgrade(self, pad):
        ok, message = self.run.upgrade(_cell(pad))
        return self.view(message, ok)

    def sell(self, pad):
        ok, message = self.run.sell(_cell(pad))
        return self.view(message, ok)

    def send(self):
        run = self.run
        if run.over:
            return self.view("This run is over. Start a new one.", ok=False)
        before = {"gold": run.gold, "lives": run.lives}
        wave = run.wave
        walked = view_mod.cell_codes(run.maze, run_mod.hedge.state(run.maze, wave))
        log = run.send()
        self.last = log["summary"]
        replay = {"frames": log["frames"], "kinds": log["kinds"], "cells": walked, "routes": [list(r) for r in log["routes"]],
                  "lives": before["lives"], "gold": before["gold"], "wave": wave}
        s = self.last
        message = "Wave %d: %d defeated, %d reached the tower. Lives %d." % (wave, s["kills"], s["leaked"], s["lives"])
        if run.over == "lost":
            message += " The line has fallen."
        elif run.over == "won":
            message += " The garden is safe."
        return self.view(message, replay=replay)

    def new_endless(self, code=None):
        if code:
            checked = noyvj_seed.validate(str(code), GAME_SLUG)
            if not checked["ok"]:
                return self.view(checked["message"], ok=False)
            seed_text = checked["seed"]
        else:
            seed_text = noyvj_seed.new_seed(GAME_SLUG)
        self.run = run_mod.Run(seed_text)
        self.last = None
        return self.view("A new garden, code %s." % seed_text)

    def dispatch(self, request):
        action = request.get("action")
        if action == "open":
            return self.view()
        if action == "build":
            return self.build(request.get("pad"), request.get("kind"))
        if action == "upgrade":
            return self.upgrade(request.get("pad"))
        if action == "sell":
            return self.sell(request.get("pad"))
        if action == "send":
            return self.send()
        if action == "new":
            return self.new_endless(request.get("code"))
        return self.view("Unknown action.", ok=False)


_game = Game()


def handle(text):
    try:
        request = json.loads(text)
        if not isinstance(request, dict):
            raise ValueError("a request is an object")
        return json.dumps(_game.dispatch(request))
    except Exception as error:                      # the page shows this; the game keeps running
        return json.dumps({"error": "%s: %s" % (type(error).__name__, error)})
