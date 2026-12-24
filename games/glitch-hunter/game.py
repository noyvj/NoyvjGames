"""Glitch Hunter -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view, see view.py):
  open                    the current view
  difficulty {level}      easy | normal | hard, told to the engine by the page (a per-browser choice, never saved)
  room {id}               go to a room, "r01" to "r36", with a fresh attempt (all are open from the start)
  move {dir}              U, D, L, R to step (and push), G to pick up or put down
  reset                   start the room again; free
  poke {on}               Free Poke: the exit no longer ends the attempt
  signoff                 after a clean way out, say this room has no glitch
  hint                    open the next rung of the hint ladder (nudge, two squares, answer); free
  play                    after the answer rung: play the answer from a fresh room (it counts), with the clip's frames
  replay {room, event}    the view plus the frames of a logged page
  log                     the view plus the Glitch Log's pages
  newgame                 erase everything
"""

import json

import achievements
import hints
import rooms
import rules
import state as state_module
import view as view_module

LEVELS = ("easy", "normal", "hard")
difficulty = "normal"


def quiet():
    return {"stamp": [], "squares": (), "attempt": []}


class Game:
    def __init__(self):
        self.state = state_module.State()
        self.refresh()

    @property
    def room(self):
        return rooms.BY_ID[self.state.current]

    def refresh(self):
        """Replay the attempt: where you are and what has given way in it."""
        live, found = rules.replay(self.room, self.state.moves) or (self.room.start, [])
        self.live = live
        self.flash = {"stamp": [], "squares": (), "attempt": [e for e, _n in found]}

    def view(self, message="", ok=True):
        return view_module.build(self.state, difficulty, self.live, self.flash, message, ok)

    def refuse(self, message):
        return self.view(message, ok=False)

    def goto(self, rid):
        if not isinstance(rid, str) or rid not in rooms.BY_ID:
            return self.refuse("There is no such room.")
        self.state.current, self.state.moves = rid, ""
        self.refresh()
        return self.view("Room %d, %s." % (rooms.number(self.room), self.room.data["name"]))

    # ---- moving ------------------------------------------------------------------------------------------------------------------------
    def ended(self):
        return not self.state.poke and bool(self.state.moves) and self.live.you == self.room.exit

    def move(self, action):
        s, room = self.state, self.room
        if action not in rules.ACTIONS:
            return self.refuse("That is not a move.")
        if self.ended():
            return self.refuse("You have left the room. Reset to go back in.")
        if len(s.moves) >= state_module.MAX_MOVES:
            return self.refuse("This attempt is very long. Reset to start a fresh one; your log is kept.")
        before = self.live
        result = rules.step(room, before, action)
        if result is None:
            return self.refuse(self.why_not(action))
        self.live, events = result
        s.moves += action
        self.flash["stamp"], self.flash["squares"] = [], ()
        parts = []
        if events:
            parts.append(self.log_events(events, before))
        if not s.poke and self.live.you == room.exit:
            parts.append(self.leave())
        elif not events:
            parts.append(self.said(action, before))
        return self.view(" ".join(parts))

    def why_not(self, action):
        if action == "G":
            if self.live.hands:
                return "You cannot put that down here."
            return "There is nothing here to pick up."
        return "You cannot go that way."

    def said(self, action, before):
        now = self.live
        if action == "G":
            if now.hands > before.hands:
                return "Picked up."
            if now.hands < before.hands:
                return "Put down."
            return "Your hands are full. Something in the slot clicks."
        if now.doors != before.doors:
            return "The door opens."
        if now.meter != before.meter:
            return "The meter reads %d." % now.meter
        if now.boxes != before.boxes:
            return "The box moves."
        return "You move %s." % hints.WORDS[action]

    def log_events(self, events, before):
        s, room = self.state, self.room
        names, squares = [], [self.live.you]
        squares += [b for b in self.live.boxes if b not in before.boxes]
        for event in sorted(events):
            self.flash["attempt"].append(event)
            entry = rooms.glitch(room.id, event)
            name = rules.EVENTS[event][1]
            names.append(name)
            new = False
            if entry:
                pages = s.found.setdefault(room.id, {})
                old = pages.get(event)
                new = old is None
                if new or len(s.moves) < len(old):
                    pages[event] = s.moves
                if new and s.poke:
                    s.poke_found = True
            self.flash["stamp"].append({"event": event, "name": name, "rule": rules.EVENTS[event][0], "new": new,
                                        "note": entry["note"] if entry else ""})
        self.flash["squares"] = tuple(sorted(set(squares)))
        fresh = any(x["new"] for x in self.flash["stamp"])
        return "GLITCH: %s. %s" % (", ".join(names), "Logged." if fresh else "Already in the log.")

    def leave(self):
        s, room = self.state, self.room
        if self.flash["attempt"]:
            return "You leave the room, which is not quite as you found it."
        if state_module.leaves_cleanly(room, s.moves):
            s.left.setdefault(room.id, s.moves)
        return "You leave by the exit. Nothing was broken."

    # ---- the rest ----------------------------------------------------------------------------------------------------------------------
    def reset(self):
        s = self.state
        if self.flash["attempt"]:
            s.resets += 1
        s.moves = ""
        self.refresh()
        return self.view("The room is as you found it.")

    def poke(self, on):
        if not isinstance(on, bool):
            return self.refuse("Free Poke is on or off.")
        self.state.poke = on
        self.state.moves = ""
        self.refresh()
        return self.view("Free Poke is on. The exit does not end anything." if on else "Free Poke is off.")

    def signoff(self):
        s, room = self.state, self.room
        if not (self.ended() and not self.flash["attempt"] and room.id in s.left) or s.found.get(room.id) or room.id in s.checked:
            return self.refuse("Leave by the exit without breaking anything first.")
        if room.id not in rooms.DECOYS:
            return self.view("The room disagrees. Something in here is still broken.")
        s.checked.add(room.id)
        return self.view("Signed off: no glitch here, checked.")

    def hint(self):
        s, room = self.state, self.room
        found = s.found.get(room.id, {})
        if room.data["glitches"] and hints.target(room, found) is None:
            return self.refuse("You have logged everything this room has.")
        key = hints.key(room, found)
        opened = min(s.rungs.get(key, 0), hints.cap(difficulty))
        if opened >= hints.cap(difficulty):
            if difficulty == "hard":
                return self.refuse("Hard has no answer step. The Difficulty choice can switch to Normal or Easy if you want it.")
            return self.refuse("That is every hint there is for this room.")
        s.rungs[key] = opened + 1
        return self.view({0: "Nudge opened.", 1: "Two squares marked.", 2: "Answer opened."}[opened])

    def play(self):
        s, room = self.state, self.room
        entry = hints.target(room, s.found.get(room.id, {}))
        if entry is None or difficulty == "hard" or s.rungs.get(hints.key(room, s.found.get(room.id, {})), 0) < 3:
            return self.refuse("Open the answer first.")
        s.moves = ""
        self.refresh()
        out = None
        for action in entry["route"]:
            out = self.move(action)
        out["frames"] = view_module.frames(room, entry["route"], "The answer, played")
        return out

    def replay(self, rid, event):
        moves = self.state.found.get(rid, {}).get(event) if isinstance(rid, str) and isinstance(event, str) else None
        if moves is None:
            return self.refuse("That page is still blank.")
        out = self.view()
        out["frames"] = view_module.frames(rooms.BY_ID[rid], moves, "Replay from the log")
        return out


game = Game()


def _dispatch(g, action, request):
    global difficulty
    if action == "open":
        return g.view()
    if action == "difficulty":
        level = request.get("level")
        if level not in LEVELS:
            return g.refuse("That is not a difficulty.")
        difficulty = level
        return g.view()
    if action == "room":
        return g.goto(request.get("id"))
    if action == "move":
        return g.move(request.get("dir"))
    if action == "reset":
        return g.reset()
    if action == "poke":
        return g.poke(request.get("on"))
    if action == "signoff":
        return g.signoff()
    if action == "hint":
        return g.hint()
    if action == "play":
        return g.play()
    if action == "replay":
        return g.replay(request.get("room"), request.get("event"))
    if action == "log":
        out = g.view()
        out["log"] = view_module.log(g.state, difficulty)
        return out
    if action == "newgame":
        g.__init__()
        return g.view("Starting over.")
    return {"error": "unknown action " + repr(action)}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    return json.dumps(_dispatch(game, action, request))


def get_state():
    data = game.state.to_dict()
    earned = achievements.earned(achievements.facts(game.state))
    if earned:
        data["achievements_earned"] = earned
    if data:
        data["schema"] = state_module.SCHEMA
    return data


def load_state(data):
    game.state.load(data)
    game.refresh()
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly and knows nothing about this game's view).
    Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "glitchHunterRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
