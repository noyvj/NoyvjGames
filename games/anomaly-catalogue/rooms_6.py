"""Anomaly Catalogue -- floor 6, the Sublevel."""

from scene import changed, gone, light, moved, new, o, odd, odd_new, room, sound

ROOMS = (
    room("r21", "Stairwell", 6, [
        o("lamp", "bulb", 1, "c", lit=True), o("sign", "sign", 0, "w", lit=True), o("stairs", "stairs", 2.5, "d"),
        o("ext", "extinguisher", 4, "w"), o("vent", "vent", 4, "c"), o("bucket", "bucket", 0, "f"), o("crate", "crate", 4, "f"),
    ], (
        light("sign", "The exit sign is dark. The exit is presumably still there.", False),
        new(o("door", "door", 5, "d", "numbered"), "A door with a number on it. This level stops at eight."),
        odd("bucket", "The bucket is standing in the air beside the stairs.", lift=-72),
        gone("ext", "The extinguisher is missing from its bracket."),
        sound(o("tap", "noise", 2.5, "f", "tap"), "Three slow taps from under the floor."),
    )),
    room("r22", "Boiler Room", 6, [
        o("boiler", "boiler", 2.5, "d"), o("pipe1", "pipe", 0, "w"), o("gauge", "gauge", 4, "w"), o("valve", "valve", 5, "w"),
        o("lamp", "bulb", 0, "c", lit=True), o("chair", "chair", 1, "f"), o("crate", "crate", 4, "f"),
    ], (
        changed("boiler", "The hatch is open and the inside is cold.", variant="open"),
        gone("valve", "The valve wheel is gone. The stem has been polished."),
        changed("chair", "The chair has turned to face the boiler.", flip=True),
        odd_new(o("shade", "shadow", 5, "f", "lone"), "A shadow that goes with nothing in the room."),
        moved("gauge", "The pressure gauge is now where no pipe runs.", col=1, lift=0),
    )),
    room("r23", "Specimen Store", 6, [
        o("door", "door", 0, "d"), o("jars1", "jars", 1, "w"), o("jars2", "jars", 3, "w"), o("jars3", "jars", 4, "w"),
        o("locker", "locker", 5, "d"), o("lamp", "bulb", 2, "c", lit=True), o("table", "table", 2.5, "f"), o("tray", "tray", 2, "s", on="table"),
        o("crate", "crate", 4, "f"),
    ], (
        odd("jars2", "One jar is upside down, lid off the bottom, and nothing has spilled.", variant="upside"),
        changed("locker", "The locker is open. It holds nothing, neatly.", variant="open"),
        light("lamp", "The bulb is off. Every jar is still catching light.", False),
        sound(o("hum", "noise", 2, "w", "hum"), "A hum that is coming from the jars."),
        new(o("box", "box", 3, "s", "open", on="table"), "An open box on the table, with nothing in it to take."),
    )),
    room("r24", "Station Ninefold", 6, [
        o("lamp", "ceilinglamp", 1, "c", lit=True), o("clock", "clock", 1.9, "w"), o("window", "window", 3, "w"), o("mirror", "mirror", 4, "w"),
        o("picture", "picture", 5, "w", "circle"), o("door", "door", 0, "d"), o("desk", "table", 2.5, "f"), o("bell", "bell", 2, "s", on="desk"),
        o("mug", "mug", 3, "s", "steam", on="desk"), o("chair", "chair", 5, "f"),
    ], (
        changed("clock", "The clock has three hands, and none of them agree.", variant="threehands"),
        gone("door", "The way you came in is gone. There is still a floor."),
        light("window", "The window is bright. It is the middle of the night.", True),
        odd("mirror", "The mirror shows a chair standing somewhere else entirely.", variant="other"),
        odd("chair", "The survey chair is in the air, waiting for you to sit down.", lift=-72),
        sound(o("ring", "noise", 0, "f", "ring"), "The station bell rings once, from the floor by the door."),
    )),
)
