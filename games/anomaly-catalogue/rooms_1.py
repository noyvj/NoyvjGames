"""Anomaly Catalogue -- floor 1, the Lobby."""

from scene import changed, gone, light, moved, new, o, odd, odd_new, room, sound

ROOMS = (
    room("r01", "Front Desk", 1, [
        o("clock", "clock", 0, "w"), o("picture", "picture", 1, "w"), o("sign", "sign", 4, "w", lit=True), o("lamp", "ceilinglamp", 2, "c", lit=True),
        o("door", "door", 5, "d"), o("desk", "table", 2.5, "f"), o("bell", "bell", 2, "s", on="desk"), o("book", "book", 3, "s", on="desk"),
        o("plant", "plant", 0, "f"), o("chair", "chair", 4, "f"),
    ], (
        gone("clock", "The clock is not on the wall. It left no nail hole."),
        changed("plant", "Yesterday it had leaves. Nobody has swept any up.", variant="bare"),
        sound(o("knock", "noise", 3, "w"), "Two polite taps from inside the wall. Then nothing."),
    )),
    room("r02", "Waiting Bench", 1, [
        o("coat", "coat", 0, "w"), o("picture", "picture", 1, "w", "boat"), o("window", "window", 3, "w"), o("clock", "clock", 5, "w", "three"),
        o("lamp", "ceilinglamp", 3, "c", lit=True), o("bench", "bench", 1.5, "f"), o("bin", "bin", 4, "f"),
    ], (
        moved("bin", "The bin has walked one place along. The floor shows no scrape.", col=5),
        light("lamp", "The lamp is off. Its switch is not.", False),
        odd_new(o("shade", "shadow", 3, "f", "lone"), "Something is casting a shadow here. There is no something."),
    )),
    room("r03", "Lift Lobby", 1, [
        o("vent", "vent", 0, "c"), o("lamp", "ceilinglamp", 4, "c", lit=True), o("door1", "door", 1, "d"), o("door2", "door", 3, "d"),
        o("switch", "switches", 0, "w"), o("sign", "sign", 2, "w", lit=True), o("ext", "extinguisher", 5, "w"), o("bucket", "bucket", 2, "f"),
        o("chair", "chair", 5, "f"),
    ], (
        changed("sign", "The arrow now points back the way you came. The lift did not move.", variant="left"),
        new(o("shoes", "shoes", 0, "f"), "A pair of shoes, neatly together. Size unrecorded."),
        odd("bucket", "The bucket is not touching anything. It is not in any hurry.", lift=-72),
        changed("door1", "The handle is missing. There is no mark where it was.", variant="nohandle"),
    )),
    room("r04", "Visitor Office", 1, [
        o("window", "window", 0, "w"), o("picture", "picture", 3, "w", "circle"), o("shelf", "shelf", 4, "w"), o("lamp", "ceilinglamp", 1, "c"),
        o("desk", "table", 1.5, "f"), o("mug", "mug", 1, "s", on="desk"), o("phone", "radio", 2, "s", on="desk"), o("locker", "locker", 5, "d"),
        o("chair", "chair", 4, "f"),
    ], (
        changed("mug", "The handle is on the other side. Nobody here is left-handed.", flip=True),
        gone("shelf", "The shelf is gone, books and all. The wall is perfectly clean."),
        light("window", "Daylight, outside a window that faces solid rock.", True),
        moved("chair", "The chair has moved along the wall of its own accord.", col=3),
    )),
)
