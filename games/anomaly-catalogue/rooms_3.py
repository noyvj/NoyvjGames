"""Anomaly Catalogue -- floor 3, the Control floor."""

from scene import changed, gone, light, moved, o, odd, odd_new, room, sound

ROOMS = (
    room("r09", "Monitor Wall", 3, [
        o("cam", "camera", 0, "c"), o("lamp", "bulb", 5, "c", lit=True), o("screen1", "screen", 1, "w", lit=True),
        o("screen2", "screen", 2, "w", lit=True), o("screen3", "screen", 3, "w", lit=True), o("screen4", "screen", 4, "w", lit=True),
        o("desk", "console", 2.5, "f", lit=True), o("chair1", "chair", 0, "f"), o("chair2", "chair", 5, "f", flip=True),
    ], (
        light("screen2", "One screen is black. Its cable is plugged in.", False),
        changed("screen4", "This screen shows bars nobody asked for.", variant="graph"),
        gone("lamp", "The bulb and its cord are gone. The ceiling has healed."),
        changed("cam", "The camera has turned to watch the other wall.", variant="away"),
    )),
    room("r10", "Switch Room", 3, [
        o("lamp", "bulb", 2, "c", lit=True), o("cab1", "locker", 0, "d"), o("cab2", "locker", 1, "d"), o("switch", "switches", 3, "w"),
        o("valve", "valve", 4, "w"), o("phone", "phone", 5, "w"), o("stool", "stool", 3, "f"), o("crate", "crate", 5, "f"),
    ], (
        changed("switch", "The middle switch is down. Nothing seems to mind.", variant="onedown"),
        moved("valve", "The wheel has moved along the wall, pipe or no pipe.", col=2),
        changed("phone", "The handset is off the hook. Nobody is holding it.", variant="offhook"),
        odd("crate", "The crate is resting on air. It looks comfortable.", lift=-72),
    )),
    room("r11", "Radio Desk", 3, [
        o("map", "board", 1, "w"), o("clock", "clock", 3, "w"), o("speaker", "vent", 5, "w", "upright"), o("lamp", "ceilinglamp", 2, "c", lit=True),
        o("desk", "table", 2.5, "f"), o("radio", "radio", 2, "s", on="desk"), o("phones", "headphones", 3, "s", on="desk"),
        o("bin", "bin", 0, "f"), o("chair", "chair", 5, "f"),
    ], (
        gone("phones", "The headphones are gone. The desk still remembers their shape."),
        changed("clock", "The hands are gone. The clock continues anyway.", variant="nohands"),
        light("radio", "The radio is on. It was never wired in.", True),
        moved("bin", "The bin has swapped sides of the room.", col=4),
        sound(o("hum", "noise", 0, "w", "hum"), "A steady hum, lower than the lamp can manage."),
    )),
    room("r12", "Archive", 3, [
        o("cab1", "cabinet", 0, "d"), o("cab2", "cabinet", 1, "d"), o("cab3", "cabinet", 2, "d"), o("shelf", "shelf", 4, "w"),
        o("sign", "sign", 5, "w", lit=True), o("lamp", "ceilinglamp", 3, "c", lit=True), o("crate", "crate", 1, "f"),
        o("ladder", "ladder", 3, "f"), o("box", "box", 5, "f"),
    ], (
        changed("cab2", "One drawer is out. It was not opened by anyone on the list.", variant="open"),
        gone("ladder", "The step ladder is gone. The top shelf is now unreachable."),
        odd_new(o("shade", "shadow", 4, "f", "lone"), "A shadow with nobody and nothing above it."),
        changed("shelf", "The books are leaning, all the same way, against no one.", variant="lean"),
    )),
)
