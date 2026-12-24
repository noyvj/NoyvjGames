"""Anomaly Catalogue -- floor 5, the Greenhouse."""

from scene import changed, gone, light, moved, new, o, odd, room, sound

ROOMS = (
    room("r17", "Seedbeds", 5, [
        o("lamp1", "ceilinglamp", 1, "c", lit=True), o("lamp2", "ceilinglamp", 4, "c", lit=True), o("window1", "window", 0, "w", "bars", True),
        o("gauge", "gauge", 2, "w"), o("window2", "window", 5, "w", "bars", True), o("trough1", "planter", 1, "f"), o("trough2", "planter", 4, "f"),
        o("seed1", "seedling", 0.6, "s", on="trough1"), o("seed2", "seedling", 1.4, "s", on="trough1"), o("seed3", "seedling", 4, "s", on="trough2"),
        o("can", "can", 2.5, "f"),
    ], (
        gone("can", "The watering can is not where it was left."),
        changed("seed3", "One seedling has flowered overnight. It was planted this morning.", variant="flower"),
        light("lamp2", "The grow lamp is off. The plants have not complained.", False),
        moved("gauge", "The gauge has crept along the wall.", col=3),
    )),
    room("r18", "Hanging Row", 5, [
        o("pot1", "hanging", 0, "c"), o("pot2", "hanging", 2, "c"), o("pot3", "hanging", 4, "c"), o("shelf", "shelf", 1, "w"),
        o("sign", "sign", 3, "w", lit=True), o("table", "table", 2.5, "f"), o("seed1", "seedling", 2, "s", on="table"),
        o("seed2", "seedling", 3, "s", on="table"), o("bucket", "bucket", 0, "f"), o("stool", "stool", 5, "f"),
    ], (
        odd("pot2", "This planter is not hanging from anything.", variant="nocord"),
        new(o("pot4", "hanging", 5, "c", "trailing"), "A fourth planter. There are only three hooks."),
        moved("sign", "The exit sign has moved to point from a different wall.", col=5),
        gone("seed2", "One seedling pot is missing. Its soil is not on the table."),
        sound(o("hum", "noise", 4, "w", "hum"), "A hum from the foliage, where nothing has a motor."),
    )),
    room("r19", "Pump Corner", 5, [
        o("lamp", "bulb", 4, "c", lit=True), o("pipe1", "pipe", 1, "w"), o("pipe2", "pipe", 2, "w"), o("valve", "valve", 3, "w"),
        o("gauge", "gauge", 5, "w"), o("pump", "pump", 1.5, "f"), o("barrel", "barrel", 4, "f"), o("mop", "mop", 3, "f"),
    ], (
        odd("pipe2", "The middle of the pipe is missing. The water crosses the gap anyway.", variant="gap"),
        changed("gauge", "The needle is high, and no one has opened a valve.", variant="high"),
        odd("barrel", "The barrel is floating. It is, on inspection, full.", lift=-72),
        sound(o("plip", "noise", 0, "w", "plip"), "Dripping behind the wall, where there is only rock."),
        light("lamp", "The bulb is out and the pump carries on.", False),
    )),
    room("r20", "Orchard Bay", 5, [
        o("window", "window", 1, "w", "bars"), o("shelf", "shelf", 3, "w"), o("lamp", "ceilinglamp", 2, "c", lit=True),
        o("tree1", "plant", 0, "f", h=84, w=50), o("tree2", "plant", 1.1, "f", "fruit", h=84, w=50), o("tree3", "plant", 5, "f", h=84, w=50),
        o("bench", "bench", 2.8, "f", w=80), o("lantern", "lantern", 4, "w", lit=True),
    ], (
        changed("tree1", "One tree has dropped every leaf, and not one is on the floor.", variant="bare"),
        moved("bench", "The bench has turned up one space along.", col=3.8),
        new(o("ladder", "ladder", 2, "d", h=92), "A ladder against the wall, reaching nothing."),
        light("lantern", "The lantern is out, though no draught reaches this room.", False),
        changed("tree2", "The fruit are gone. There are no cores.", variant="leafy"),
    )),
)
