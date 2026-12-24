"""Anomaly Catalogue -- floor 4, the Dormitory."""

from scene import changed, gone, light, moved, new, o, odd, room, sound

ROOMS = (
    room("r13", "Bunk Room", 4, [
        o("coat", "coat", 0, "w"), o("picture", "picture", 2, "w", "moon"), o("window", "window", 4, "w"), o("lamp", "ceilinglamp", 2, "c", lit=True),
        o("bed1", "bed", 1, "f"), o("bed2", "bed", 4, "f", flip=True), o("shoes", "shoes", 2.5, "f"),
    ], (
        changed("bed1", "The bed has been slept in. The bunk list says it is empty.", variant="rumpled"),
        gone("shoes", "The shoes are gone. No footsteps were heard."),
        light("window", "A bright day in a window two hundred metres under the hill.", True),
        moved("picture", "The moon picture has gone to hang by the other bed.", col=3),
    )),
    room("r14", "Washroom", 4, [
        o("lamp", "ceilinglamp", 2.5, "c", lit=True), o("vent", "vent", 0, "c"), o("mirror1", "mirror", 1, "w"), o("towel", "coat", 0, "w"),
        o("mirror2", "mirror", 4, "w"), o("sink1", "sink", 1, "f"), o("sink2", "sink", 4, "f"),
    ], (
        odd("mirror2", "The mirror shows a chair. The room has no chair.", variant="other"),
        gone("towel", "The towel is not on its hook. The hook looks relieved."),
        sound(o("plip", "noise", 2.5, "w", "plip"), "A tap drips where there is no tap."),
        light("lamp", "The lamp is dark and the room is still perfectly lit.", False),
        new(o("can", "can", 2.5, "f"), "A watering can in the washroom. There are no plants."),
    )),
    room("r15", "Common Room", 4, [
        o("picture1", "picture", 0, "w"), o("clock", "clock", 2, "w"), o("window", "window", 4, "w", "bars"), o("shelf", "shelf", 5, "w"),
        o("lamp", "bulb", 3, "c", lit=True), o("sofa", "sofa", 1.5, "f"), o("lampf", "floorlamp", 4, "f", lit=True), o("stool", "stool", 5, "f"),
    ], (
        light("lampf", "The standing lamp is off. It is still warm.", False),
        changed("picture1", "The hills have been replaced by a boat. There is no sea near here.", variant="boat"),
        new(o("cushion", "cushion", 1, "s", on="sofa"), "A cushion that nobody issued."),
        changed("window", "The window has gone back to a plain cross. It was barred.", variant=None),
    )),
    room("r16", "Night Desk", 4, [
        o("door", "door", 0, "d"), o("keys", "keys", 1, "w"), o("phone", "phone", 4, "w"), o("switch", "switches", 5, "w"),
        o("lamp", "bulb", 3, "c", lit=True), o("desk", "table", 2.5, "f"), o("lantern", "lantern", 2, "s", lit=True, on="desk"),
        o("papers", "papers", 3, "s", on="desk"), o("chair", "chair", 4, "f"),
    ], (
        changed("keys", "One key is missing from the board. So is its label.", variant="onegone"),
        odd("lantern", "The lantern is hovering a hand above the desk, still lit.", lift=-30),
        changed("door", "The door has opened. It was locked from this side.", variant="open"),
        sound(o("tick", "noise", 3, "w", "tick"), "Ticking, although there is no clock in this room."),
        gone("phone", "The telephone has left the wall. Two screw holes remain."),
    )),
)
