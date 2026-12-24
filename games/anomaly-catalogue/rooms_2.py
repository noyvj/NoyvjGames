"""Anomaly Catalogue -- floor 2, the Canteen."""

from scene import changed, gone, light, moved, new, o, odd, room, sound

ROOMS = (
    room("r05", "Serving Counter", 2, [
        o("vent", "vent", 0, "c"), o("lamp1", "ceilinglamp", 1, "c", lit=True), o("lamp2", "ceilinglamp", 4, "c", lit=True),
        o("board", "board", 2.5, "w", w=96, h=46), o("clock", "clock", 5, "w"), o("counter", "counter", 2.5, "f"),
        o("tray", "tray", 1, "s", on="counter"), o("bowl", "bowl", 2, "s", on="counter"), o("kettle", "kettle", 3, "s", on="counter"),
        o("bottle", "bottle", 4, "s", on="counter"),
    ], (
        gone("bottle", "A bottle is missing from the end of the counter. No ring is left."),
        changed("kettle", "The spout faces the other way. It is still warm.", flip=True),
        light("lamp2", "One lamp is out. The other one is pretending not to notice.", False),
        sound(o("hum", "noise", 0, "w", "hum"), "A low hum from the far end of the wall, with nothing there to make it."),
    )),
    room("r06", "Long Table", 2, [
        o("window1", "window", 1, "w"), o("poster", "picture", 2.5, "w"), o("clock", "clock", 3.5, "w"), o("window2", "window", 5, "w"),
        o("lamp", "ceilinglamp", 2.5, "c", lit=True), o("table", "table", 2.5, "f"), o("chair1", "chair", 0, "f"), o("chair2", "chair", 5, "f", flip=True),
        o("mug", "mug", 2, "s", on="table"),
    ], (
        new(o("bowl", "bowl", 3, "s", "spoon", on="table"), "One more bowl than at supper. The spoon is ready."),
        odd("chair1", "A chair is waiting in the air, about waist height.", lift=-72),
        changed("poster", "The picture is crooked. Straightening it is not your job.", variant="hill-tilted"),
        changed("chair2", "This chair has turned its back on the table.", flip=False),
    )),
    room("r07", "Dish Room", 2, [
        o("rack", "shelf", 4, "w"), o("towel", "coat", 5, "w"), o("lamp", "ceilinglamp", 2, "c", lit=True), o("vent", "vent", 4, "c"),
        o("pipe", "pipe", 0, "w"), o("sink", "sink", 1.5, "f"), o("drip", "drip", 2.5, "w"), o("bucket", "bucket", 4, "f"),
        o("mop", "mop", 5, "f"),
    ], (
        odd("drip", "The drips are going up. They are in no hurry about it.", variant="up"),
        gone("towel", "The hook is empty. The floor below it is dry."),
        moved("mop", "The mop has gone to stand at the other end of the room.", col=0),
        changed("rack", "Six books yesterday, five today. One is owed.", variant="gap"),
    )),
    room("r08", "Staff Corner", 2, [
        o("fridge", "fridge", 0, "d"), o("board", "board", 2, "w"), o("clock", "clock", 3, "w"), o("lamp", "ceilinglamp", 3, "c", lit=True),
        o("table", "table", 2.5, "f"), o("kettle", "kettle", 2, "s", on="table"), o("tin", "box", 3, "s", on="table"), o("stool", "stool", 4, "f"),
    ], (
        changed("fridge", "The fridge is open. The light inside is off, which is stranger.", variant="open"),
        changed("board", "One note is gone from the board. The pin is still in the air of it.", variant="fewer"),
        odd("stool", "The stool is standing on nothing at all.", lift=-72),
        sound(o("ring", "noise", 5, "w", "ring"), "A telephone rings in a corner that has no telephone."),
    )),
)
