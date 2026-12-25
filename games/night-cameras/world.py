"""Night Cameras -- the world of one case: who walked where, what changed and what each camera shows. A pure function of the case data.

Frames are numbered 1 to 12 (00:30 to 06:00). A case dictionary holds:
  area      a key of areas.AREAS
  paths     cast id -> list of 12 room ids (the true night)
  unknown   cast ids whose starting room is not on the case sheet
  draught   True when moving air is one of the possible causes
  events    [{"obj", "by", "k", "why", "remark"}]; the thing shows its new state from frame k on
  link      "" , "same" (one cause did both) or "after" (the second only after the first)
  down      camera number (1 to 8) as text -> frames with no signal
  blind     camera numbers that only show things in this case, never people
  key       a smallest set of cameras that settles the case (proved in tests)"""

import areas
import cast

FRAMES = 12
TIMES = tuple("%02d:%02d" % ((30 * n) // 60, (30 * n) % 60) for n in range(1, FRAMES + 1))


class Case:
    def __init__(self, data):
        self.data = data
        self.id = data.get("id", "")
        self.area_id = data["area"]
        self.area = areas.AREAS[self.area_id]
        self.rooms = tuple(self.area["rooms"])
        self.near = areas.neighbours(self.area_id)
        self.paths = data["paths"]
        self.actors = tuple(self.paths)
        self.causes = self.actors + (("draught",) if data.get("draught") else ())
        self.unknown = tuple(data.get("unknown", ()))
        self.events = data["events"]
        self.link = data.get("link", "")
        blind = data.get("blind", ())
        down = data.get("down", {})
        self.cameras = []
        for n, (name, sees, shows) in enumerate(self.area["cameras"], 1):
            things = set(shows) | {o for o, spec in self.area["objects"].items() if spec[0] in sees}
            self.cameras.append({"n": n, "name": name, "sees": () if n in blind else tuple(sees), "shows": things,
                                 "partial": n in blind, "down": frozenset(down.get(str(n), ()))})

    # ---- names ----
    def room_name(self, room):
        return self.area["rooms"][room][0]

    def obj(self, obj_id):
        room, name, old, new, need = self.area["objects"][obj_id]
        return {"id": obj_id, "room": room, "name": name, "old": old, "new": new, "need": need}

    def event_room(self, i):
        return self.area["objects"][self.events[i]["obj"]][0]

    def banned(self, who):
        return tuple(self.area["bans"].get(who, ()))

    def known_start(self, who):
        return None if who in self.unknown else self.paths[who][0]

    # ---- what a camera shows ----
    def camera(self, n):
        return self.cameras[n - 1]

    def state_of(self, obj_id, t):
        """'new' once an event of the case has changed the thing, else 'old'."""
        for event in self.events:
            if event["obj"] == obj_id and t >= event["k"]:
                return "new"
        return "old"

    def shown_things(self, camera):
        """The things of this case that this camera can show."""
        return [e["obj"] for e in self.events if e["obj"] in camera["shows"]]

    def people_in(self, room, t):
        return [who for who in self.actors if self.paths[who][t - 1] == room]

    def covered(self, cams, t):
        """Rooms whose people are on screen at frame t with these cameras."""
        out = set()
        for n in cams:
            camera = self.camera(n)
            if t not in camera["down"]:
                out.update(camera["sees"])
        return out

    def camera_on(self, room, t, cams):
        """The first of these cameras showing the people of `room` at frame t, or None."""
        for n in cams:
            camera = self.camera(n)
            if t not in camera["down"] and room in camera["sees"]:
                return n
        return None


ALL_CAMERAS = tuple(range(1, 9))
