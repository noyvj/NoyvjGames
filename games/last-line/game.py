"""Last Line -- the engine's single entry point (the Zero-G Shift pattern).

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. Nothing here reads a
clock; the only randomness is the code of a brand-new endless garden (shared/seed.py).

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                    the current view
  build {pad, kind}       put a tower on a plinth
  upgrade {pad}           improve a tower
  upgrade_many {pads}     improve each of these towers once, cheapest first, as far as the gold goes
  save_order {slot}       keep the towers standing now as build order 1, 2 or 3
  play_order {slot}       set a kept order up in this run, as far as the gold goes
  sell {pad}              take a tower down (full refund if it was bought since the last wave)
  send                    send the next wave: it is resolved at once and the reply carries its event log for the replay
  new {code?}             a new endless run, with a fresh garden or the one a code names
  level {level}           start (or restart) a campaign level
  difficulty {level}      easy | normal | hard: the lives the next run or garden starts with (the page owns the choice)
  reset                   erase the run and everything remembered
  peek {pad, kind}        a small reply, not the view: one plinth's reach, covered route cells and hits alone on the coming wave
"""

import json

import seed as noyvj_seed

import achievements
import campaign
import info
import orders
import progress
import run as run_mod
import view as view_mod

GAME_SLUG = "last-line"
SCHEMA = 1


def _cell(value):
    return value if isinstance(value, int) and not isinstance(value, bool) else -1


class Game:
    def __init__(self):
        self.run = run_mod.Run()
        self.meta = progress.Meta()
        self.last = None              # the summary of the last wave sent (not saved)
        self.difficulty = "normal"    # the player's choice (shared/difficulty.js), told by the page

    # ---- save ------------------------------------------------------------------------------------------------------
    def to_dict(self):
        data = {}
        meta = self.meta.to_dict()
        if meta:
            data["meta"] = meta
        run = self.run.to_dict()
        if run:
            data["run"] = run
        earned = achievements.earned(self.meta)
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back (load() has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        data = data if isinstance(data, dict) else {}
        self.meta = progress.Meta()
        self.meta.load(data.get("meta"), campaign.ORDER)
        raw = data.get("run") if isinstance(data.get("run"), dict) else {}
        level = run_mod.clean_difficulty(raw.get("difficulty")) if raw else self.difficulty
        if raw.get("mode") == "level" and raw.get("level") in campaign.BY_ID:
            self.run = run_mod.level_run(raw["level"], level)
        else:
            if raw.get("mode") == "level":
                raw = {}                      # a level that no longer exists: start fresh rather than guess
            seed_text = run_mod.code_from_save(raw.get("seed")) if raw else run_mod.DEFAULT_SEED
            self.run = run_mod.Run(seed_text, difficulty=level)
        if raw:
            self.run.restore(raw)
        self._fit_difficulty()
        self.last = None

    def view(self, message="", ok=True, replay=None):
        run = self.run
        board, paths = view_mod.board(run)
        rows = view_mod.pad_rows(run, paths)
        out = {"ok": ok, "message": message, "board": board, "pads": rows, "shop": view_mod.shop(run), "wave": view_mod.wave_preview(run),
               "notes": view_mod.notes(run), "orders": {k: orders.words(v) for k, v in sorted(self.meta.orders.items())},
               "words": view_mod.words(run, board, rows), "last": self.last,
               "run": {"mode": run.mode, "seed": run.seed, "wave": run.wave, "gold": run.gold, "lives": run.lives, "max_lives": run.max_lives,
                       "over": run.over, "built": len(run.towers), "survived": run.survived(), "difficulty": run.difficulty},
               "difficulty": self.difficulty,
               "best_wave": self.meta.best_wave, "counts": dict(self.meta.counts), "campaign": self._campaign_view(),
               "achievements": achievements.view(self.meta), "achievements_summary": achievements.summary(self.meta),
               "info": info.view()}
        if replay:
            out["replay"] = replay
        return out

    def _campaign_view(self):
        run = self.run
        rows = [{"id": row["id"], "name": row["name"], "number": n, "kind": row.get("kind", "level"), "blurb": row["blurb"], "waves": len(row["waves"]),
                 "stars": self.meta.stars.get(row["id"], 0)} for n, row in enumerate(campaign.LEVELS, 1)]
        out = {"title": campaign.DATA["title"], "levels": rows, "stars": sum(self.meta.stars.values()), "max_stars": campaign.MAX_STARS, "current": None}
        if run.mode == "level":
            now = rows[campaign.ORDER.index(run.level)]
            after = campaign.ORDER.index(run.level) + 1
            out["current"] = dict(now, run_stars=campaign.stars_for(run.lives, run.max_lives) if run.over == "won" else None,
                                  next=campaign.ORDER[after] if after < len(campaign.ORDER) else None)
        return out

    # ---- actions ---------------------------------------------------------------------------------------------------
    def build(self, pad, kind):
        ok, message = self.run.build(_cell(pad), kind if isinstance(kind, str) else "")
        if ok:
            self.meta.bump("built")
            self.meta.raise_to("top_level", 1)
            if len(self.run.types_used) == 3:
                self.meta.raise_to("three_types", 1)
        return self.view(message, ok)

    def upgrade(self, pad):
        ok, message = self.run.upgrade(_cell(pad))
        if ok:
            self.meta.bump("upgraded")
            self.meta.raise_to("top_level", self.run.towers[pad][1])
        return self.view(message, ok)

    def upgrade_many(self, pads):
        run = self.run
        towers = {_cell(p) for p in pads} if isinstance(pads, list) else set()
        wanted = sorted((run.upgrade_cost(p), p) for p in towers if p in run.towers and run.upgrade_cost(p) is not None)
        if run.over or not wanted:
            return self.view("There is nothing there that can be upgraded.", ok=False)
        done, spent = 0, 0
        for cost, pad in wanted:
            if cost > run.gold:
                break
            run.upgrade(pad)
            done += 1
            spent += cost
            self.meta.bump("upgraded")
            self.meta.raise_to("top_level", run.towers[pad][1])
        if not done:
            return self.view("Not enough gold: the cheapest upgrade costs %d." % wanted[0][0], ok=False)
        left = len(wanted) - done
        message = "Upgraded %d of %d towers for %d gold." % (done, len(wanted), spent)
        if left:
            message += " Not enough gold for the other %d." % left
        return self.view(message)

    def save_order(self, slot):
        if slot not in progress.ORDER_SLOTS or not self.run.towers or self.run.over:
            return self.view("Build at least one tower first, then keep the order.", ok=False)
        self.meta.orders[slot] = orders.snapshot(self.run)
        return self.view("Build order %s kept: %s." % (slot, orders.words(self.meta.orders[slot])))

    def play_order(self, slot):
        steps = self.meta.orders.get(slot) if isinstance(slot, str) else None
        if not steps or self.run.over:
            return self.view("There is no build order %s to set up here." % (slot if slot in progress.ORDER_SLOTS else ""), ok=False)
        placed, upgrades = orders.replay(self.run, steps)
        if not placed:
            return self.view("Not enough gold or free plinths to start build order %s." % slot, ok=False)
        self.meta.bump("built", placed)
        self.meta.bump("upgraded", upgrades)
        self.meta.raise_to("top_level", max(level for _, level in self.run.towers.values()))
        if len(self.run.types_used) == 3:
            self.meta.raise_to("three_types", 1)
        return self.view("Build order %s: %d of %d towers placed, %d upgrades." % (slot, placed, len(steps), upgrades))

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
        self._count(log["summary"])
        replay = {"frames": log["frames"], "kinds": log["kinds"], "cells": walked, "routes": [list(r) for r in log["routes"]],
                  "lives": before["lives"], "gold": before["gold"], "wave": wave}
        s = self.last
        message = "Wave %d: %d defeated, %d reached the tower. Lives %d." % (wave, s["kills"], s["leaked"], s["lives"])
        if run.over == "lost":
            message += " The line has fallen."
        elif run.over == "won":
            message += " The garden is safe."
            if run.mode == "level":
                stars = campaign.stars_for(run.lives, run.max_lives)
                self.meta.stars[run.level] = max(stars, self.meta.stars.get(run.level, 0))
                message += " %d of 3 stars." % stars
        return self.view(message, replay=replay)

    def _count(self, s):
        meta = self.meta
        meta.bump("kills", s["kills"])
        meta.bump("boars", s["by_kind"].get("boar", 0))
        meta.bump("slowed", s["slowed"])
        if s["lives"] > 0:
            meta.bump("waves")
            if not s["leaked"]:
                meta.bump("perfect")
            if self.run.mode == "endless":
                meta.best_wave = max(meta.best_wave, s["wave"])

    def start_level(self, level_id):
        if level_id not in campaign.BY_ID:
            return self.view("There is no such garden.", ok=False)
        self.run = run_mod.level_run(level_id, self.difficulty)
        self.last = None
        row = campaign.BY_ID[level_id]
        return self.view("%s. %s" % (row["name"], row["blurb"]))

    def new_endless(self, code=None):
        if code:
            checked = noyvj_seed.validate(str(code), GAME_SLUG)
            if not checked["ok"]:
                return self.view(checked["message"], ok=False)
            seed_text = checked["seed"]
        else:
            seed_text = noyvj_seed.new_seed(GAME_SLUG)
        self.run = run_mod.Run(seed_text, difficulty=self.difficulty)
        self.last = None
        self.meta.bump("runs")
        if code:
            self.meta.bump("codes")
        return self.view("A new garden, code %s." % seed_text)

    def _fit_difficulty(self):
        """A run that has not started yet takes the chosen level at once; one under way keeps the lives it began with."""
        if self.run.untouched() and self.run.difficulty != self.difficulty:
            self.run.set_difficulty(self.difficulty)

    def choose_difficulty(self, level):
        if level not in run_mod.DIFFICULTIES:
            return self.view("Unknown difficulty.", ok=False)
        if level == self.difficulty and (self.run.difficulty == level or not self.run.untouched()):
            return self.view()
        self.difficulty = level
        self._fit_difficulty()
        name = level.capitalize()
        if self.run.difficulty == level:
            return self.view("%s: this run has %d lives." % (name, self.run.max_lives))
        return self.view("%s applies from the next run or garden you start." % name)

    def dispatch(self, request):
        action = request.get("action")
        if action == "open":
            return self.view()
        if action == "peek":
            return {"peek": view_mod.peek(self.run, _cell(request.get("pad")), request.get("kind"))}
        if action == "build":
            return self.build(request.get("pad"), request.get("kind"))
        if action == "upgrade":
            return self.upgrade(request.get("pad"))
        if action == "upgrade_many":
            return self.upgrade_many(request.get("pads"))
        if action == "save_order":
            return self.save_order(request.get("slot"))
        if action == "play_order":
            return self.play_order(request.get("slot"))
        if action == "sell":
            return self.sell(request.get("pad"))
        if action == "send":
            return self.send()
        if action == "difficulty":
            return self.choose_difficulty(request.get("level"))
        if action == "level":
            return self.start_level(request.get("level"))
        if action == "new":
            return self.new_endless(request.get("code"))
        if action == "reset":
            self.load({})
            return self.view("Everything has been erased.")
        return self.view("Unknown action.", ok=False)


_game = Game()


def get_state():
    """The shared save widget's contract: a plain JSON-safe dict."""
    return _game.to_dict()


def load_state(data):
    if hasattr(data, "to_py"):
        data = data.to_py()
    _game.load(data)
    try:
        from js import window
        window.lastLineRefresh()
    except ImportError:
        pass


def handle(text):
    try:
        request = json.loads(text)
        if not isinstance(request, dict):
            raise ValueError("a request is an object")
        return json.dumps(_game.dispatch(request))
    except Exception as error:                      # the page shows this; the game keeps running
        return json.dumps({"error": "%s: %s" % (type(error).__name__, error)})
