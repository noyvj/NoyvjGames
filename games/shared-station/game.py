"""Shared Station -- the entry point the page talks to: ``handle(json) -> json``, plus ``get_state()`` / ``load_state()``
for the shared save widget. Plain Python with no DOM; all the rules live here and in the modules it imports.

The page collects `achievements_earned` lists from the player's saves and hands them over with a "scan" request. What the
station remembers is in progress.py. No clock and no chance: the only date is the one the page puts on a Station Card."""

import json

import achievements
import card
import crews
import deeds
import hints
import info
import progress as progress_module
import reader
import render
import station

GOALS = 3
NEXT_LIGHTS = 8
DEFAULT_NAME = (1, 0)      # "Quiet Heron" until the player picks


class Station:
    def __init__(self):
        self.progress = progress_module.Progress()
        self.facts = {}
        self.level = "normal"
        self.selected = deeds.ORDER[0]
        self.ring = None
        self.visit = None
        self.card_code = ""
        self.reply_code = ""
        self.message = ""
        self.problem = ""

    # -- moving about --------------------------------------------------------------------------------
    def look(self, room):
        """Open one room's card: the camera goes to its ring and, on your own station, it counts as looked into."""
        self.selected = room
        self.ring = deeds.ring_of(room)
        if self.visit is None:
            self.progress.viewed.add(room)
            self.progress.fresh.discard(room)

    def move_ring(self, ring):
        if ring is None:
            self.ring = None
            return
        if isinstance(ring, int) and not isinstance(ring, bool) and 0 <= ring < len(deeds.RINGS):
            self.ring = ring
            if deeds.ring_of(self.selected) != ring:
                self.selected = deeds.ring_rooms(ring)[0]

    def step(self, by):
        if by not in (1, -1):
            return
        ring = self.ring if self.ring is not None else deeds.ring_of(self.selected)
        rooms = deeds.ring_rooms(ring)
        at = rooms.index(self.selected) if self.selected in rooms else (-1 if by == 1 else 0)
        self.look(rooms[(at + by) % len(rooms)])

    # -- lights --------------------------------------------------------------------------------------
    def scan(self, sources):
        self.facts = reader.facts_from(sources)
        self.progress.lit, new = station.remember(self.progress.lit, self.facts)
        self.progress.fresh.update(new)
        if new:
            names = ", ".join(deeds.BY_ID[i]["room"] for i in new[:4])
            more = " and %d more" % (len(new) - 4) if len(new) > 4 else ""
            self.message = "%d %s lit up: %s%s." % (len(new), "room" if len(new) == 1 else "rooms", names, more)
        else:
            self.message = "The station is as you left it."

    def seen(self):
        self.progress.fresh.clear()

    # -- suggestions ---------------------------------------------------------------------------------
    def hint_target(self):
        if self.selected not in self.progress.lit:
            return self.selected
        near = station.nearest(self.progress.lit, self.facts, 1)
        return near[0] if near else None

    def hint(self):
        target = self.hint_target()
        if target is None or self.visit is not None:
            return
        rung = hints.next_rung(self.progress.rungs.get(target, 0), self.level)
        self.progress.rungs[target] = max(rung, self.progress.rungs.get(target, 0))
        if self.progress.rungs[target] >= hints.top(self.level):
            self.progress.opinion = True
        shown = hints.view(target, self.progress.rungs[target], self.level, self.facts)
        self.message = [shown["nudge"], shown["hint"], shown["answer"]][min(rung, 3) - 1]

    # -- cards, visits and waves ---------------------------------------------------------------------
    def choose_name(self, adjective, noun):
        if card.valid_name([adjective, noun]):
            self.progress.name = [adjective, noun]
            self.card_code = ""
            self.message = "Your card will say %s." % card.name_text(self.progress.name)

    def make_card(self, date):
        name = self.progress.name or list(DEFAULT_NAME)
        try:
            self.card_code = card.encode_card(name, self.progress.lit, date)
        except card.CardError as error:
            self.problem = str(error)
            return
        self.progress.name = name
        self.progress.card_made = True
        self.message = "Card made: %d lit rooms, named %s. Copy the link and send it yourself." % (
            len(self.progress.lit), card.name_text(self.progress.name))

    def _enter(self, visit):
        self.visit = visit
        self.ring = None
        self.reply_code = ""
        lit = [i for i in deeds.ORDER if i in visit["lit"]]
        self.selected = lit[0] if lit else deeds.ORDER[0]
        self.message = "Visiting %s: %d of %d rooms lit." % (visit["title"], len(visit["lit"]), deeds.ROOMS)

    def visit_crew(self, crew_id):
        crew = crews.BY_ID.get(crew_id) if isinstance(crew_id, str) else None
        if crew is None:
            return
        self.progress.crews.add(crew_id)
        self._enter({"kind": "crew", "crew": crew_id, "name": crew["name"], "title": crews.title(crew),
                     "lit": set(crew["lit"]), "date": crew["date"]})

    def visit_card(self, text):
        try:
            found = card.decode_card(text)
        except card.CardError as error:
            self.problem = str(error)
            return
        if found["code"] not in self.progress.cards and len(self.progress.cards) < 100:
            self.progress.cards.append(found["code"])
        self._enter({"kind": "card", "crew": "", "name": found["name"], "title": "%s's station" % card.name_text(found["name"]),
                     "lit": found["lit"], "date": found["date"]})

    def leave(self):
        if self.visit is None:
            return
        self.visit = None
        self.reply_code = ""
        self.ring = None
        self.message = "Back on your own station."

    def wave(self, number):
        if self.visit is None or not (isinstance(number, int) and not isinstance(number, bool) and 1 <= number <= card.WAVE_COUNT):
            return
        pair = [list(self.visit["name"]), number]
        if pair not in self.progress.sent and len(self.progress.sent) < progress_module.MAX_WAVES:
            self.progress.sent.append(pair)
        if self.visit["kind"] == "crew":
            crew = crews.BY_ID[self.visit["crew"]]
            back = [list(crew["name"]), crew["wave"]]
            if back not in self.progress.shelf and len(self.progress.shelf) < progress_module.MAX_SHELF:
                self.progress.shelf.append(back)
            self.message = 'You left "%s" They waved back: "%s" It is on your guest shelf.' % (
                crews.WAVES[number - 1], crews.WAVES[crew["wave"] - 1])
            return
        if self.progress.name is None:
            self.progress.name = list(DEFAULT_NAME)
        self.reply_code = card.encode_wave(self.progress.name, number)
        self.message = 'You left "%s" Send them the wave link, signed %s, so it reaches their shelf.' % (
            crews.WAVES[number - 1], card.name_text(self.progress.name))

    def receive(self, text):
        try:
            found = card.decode_wave(text)
        except card.CardError as error:
            self.problem = str(error)
            return
        pair = [found["name"], found["wave"]]
        if pair in self.progress.shelf:
            self.message = "That wave is already on your shelf."
            return
        if len(self.progress.shelf) >= progress_module.MAX_SHELF:
            self.message = "Your shelf is full."
            return
        self.progress.shelf.append(pair)
        self.message = '%s waved: "%s"' % (card.name_text(found["name"]), crews.WAVES[found["wave"] - 1])

    def reset(self):
        self.progress = progress_module.Progress()
        self.visit = None
        self.ring = None
        self.selected = deeds.ORDER[0]
        self.card_code = self.reply_code = ""
        self.message = "The station's memory is cleared. It relights from your games when you press Look again."

    # -- save ----------------------------------------------------------------------------------------
    def to_dict(self):
        data = self.progress.to_dict()
        earned = achievements.earned(achievements.facts(self.progress))
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back
        return data

    def load(self, data):
        self.progress.merge(data)
        if self.facts:
            self.progress.lit, new = station.remember(self.progress.lit, self.facts)
            self.progress.fresh.update(new)

    # -- view ----------------------------------------------------------------------------------------
    def _room(self, room_id, lit, fresh):
        deed = deeds.BY_ID[room_id]
        is_lit = room_id in lit
        out = {"id": room_id, "number": deeds.number(room_id), "ring": deeds.ring_of(room_id), "room": deed["room"],
               "lit": is_lit, "fresh": room_id in fresh}
        if self.visit is not None:
            # A visitor sees lit rooms and plaques, nothing about the owner's progress.
            out.update(game_name=deeds.game_name(deed) if is_lit else "", deed=deeds.text(deed) if is_lit else "",
                       plaque=deed["plaque"] if is_lit else "")
            return out
        out.update(game=deed["game"], game_name=deeds.game_name(deed), deed=deeds.text(deed), href="../%s/" % deed["game"],
                   plaque=deed["plaque"] if is_lit else "", have=deeds.need(deed) if is_lit else deeds.have(deed, self.facts),
                   need=deeds.need(deed), account=deed["game"] in deeds.ACCOUNT_GAMES)
        return out

    def view(self):
        p = self.progress
        lit = self.visit["lit"] if self.visit else p.lit
        fresh = set() if self.visit else p.fresh
        counts = station.ring_counts(lit)
        near = [] if self.visit else station.nearest(p.lit, self.facts, NEXT_LIGHTS)
        near_rooms = [self._room(i, p.lit, p.fresh) for i in near]
        values = achievements.facts(p)
        hint = None
        target = None if self.visit else self.hint_target()
        if target is not None:
            hint = hints.view(target, p.rungs.get(target, 0), self.level, self.facts)
        visit = None
        if self.visit:
            date = self.visit["date"]
            visit = {"kind": self.visit["kind"], "crew": self.visit["crew"], "title": self.visit["title"],
                     "date": "%s-%s-%s" % (date[:4], date[4:6], date[6:]), "lit": len(self.visit["lit"]), "reply": self.reply_code}
        return {
            "message": self.message, "problem": self.problem,
            "rooms": [self._room(i, lit, fresh) for i in deeds.ORDER],
            "rings": [{"name": r["name"], "short": r["short"], "count": counts[k], "total": deeds.RING_SIZE}
                      for k, r in enumerate(deeds.RINGS)],
            "svg": render.station_svg(lit, self.selected, fresh), "camera": render.camera(self.ring),
            "ring": self.ring, "selected": self.selected,
            "totals": {"lit": len(p.lit), "total": deeds.ROOMS, "percent": station.percent(p.lit),
                       "rings": station.rings_complete(p.lit), "visits": p.visits(), "waves": len(p.shelf)},
            "fresh": [{"id": i, "room": deeds.BY_ID[i]["room"], "number": deeds.number(i)} for i in deeds.ORDER if i in p.fresh],
            "goals": near_rooms[:GOALS], "next": near_rooms,
            "hint": hint, "hint_top": hints.top(self.level), "level": self.level,
            "visit": visit,
            "crews": [{"id": c["id"], "title": crews.title(c), "about": c["about"], "lit": len(c["lit"]),
                       "visited": c["id"] in p.crews} for c in crews.CREWS],
            "cards": [{"code": code, "name": card.name_text(card.decode_card(code)["name"])} for code in p.cards],
            "waves": list(crews.WAVES),
            "names": {"adjectives": list(card.ADJECTIVES), "nouns": list(card.NOUNS), "chosen": p.name or list(DEFAULT_NAME)},
            "card": self.card_code,
            "shelf": [{"name": card.name_text(n), "text": crews.WAVES[w - 1]} for n, w in p.shelf],
            "games": list(deeds.DEED_GAMES), "account_games": list(deeds.ACCOUNT_GAMES),
            "achievements": achievements.view(values), "achievements_summary": achievements.summary(values),
            "info": info.view(),
        }


game = Station()


def handle(request_json):
    """One request from the page, answered with the whole view."""
    try:
        request = json.loads(request_json)
        action = request.get("action")
        game.message = game.problem = ""
        if action == "open":
            pass
        elif action == "scan":
            game.scan(request.get("sources"))
        elif action == "select" and request.get("room") in deeds.BY_ID:
            game.look(request["room"])
        elif action == "ring":
            game.move_ring(request.get("ring"))
        elif action == "step":
            game.step(request.get("by"))
        elif action == "seen":
            game.seen()
        elif action == "hint":
            game.hint()
        elif action == "name":
            game.choose_name(request.get("adjective"), request.get("noun"))
        elif action == "card":
            game.make_card(request.get("date"))
        elif action == "visit_crew":
            game.visit_crew(request.get("crew"))
        elif action == "visit_card":
            game.visit_card(request.get("code"))
        elif action == "leave":
            game.leave()
        elif action == "wave":
            game.wave(request.get("wave"))
        elif action == "receive":
            game.receive(request.get("code"))
        elif action == "difficulty" and request.get("level") in hints.LEVELS:
            game.level = request["level"]
        elif action == "reset":
            game.reset()
        elif action not in ("select", "difficulty"):
            return json.dumps({"error": "unknown action"})
        return json.dumps(game.view())
    except Exception as error:       # the page shows the message instead of going blank
        return json.dumps({"error": "%s: %s" % (type(error).__name__, error)})


def get_state():
    return game.to_dict()


def load_state(data):
    if hasattr(data, "to_py"):
        data = data.to_py()
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly).
    Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "sharedStationRefresh", None)
        if refresh is not None:
            refresh()
    except ImportError:
        pass
