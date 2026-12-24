"""Robot Repair Shop -- the "About" page: what the game is, how it works, the real ideas behind the patch bay (each source named on screen with the
date it was read) and what the game will never do.

The workshop, the robots and their parts are invented. Every fact below was read live from the named page on the date given and is reworded here,
never copied. A fact with no source would be left out."""

DATE_READ = "2026-12-24"

FRAMING = ("Robot Repair Shop is a story and a puzzle, not an electronics course. Sparrow Row Workshop, its robots and their parts are invented; "
           "the inverter, bypass and delay buffer are simplified into one-button cures. The ideas of patching one thing to another and tracing a "
           "fault are real, and these are some places they come from.")

FACTS = (
    {
        "id": "patch-panel", "heading": "Patch bays",
        "fact": "A patch panel is a unit with many sockets, used to route, test and monitor circuits by moving short cables instead of the equipment. "
                "The idea comes from telephone exchanges and radio studios, and is still used in studios and computer networks.",
        "tie_in": "Your patch bay is the same idea on a robot-sized scale: move the cable, not the robot.",
        "source": {"title": "Patch panel", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Patch_panel"},
    },
    {
        "id": "signal-chain", "heading": "Signal chains",
        "fact": "A signal chain is a series of parts where each takes its input from the one before, so a signal passes through them in order.",
        "tie_in": "The Chains shelf is two robots wired that way: what the front half does is what the back half hears.",
        "source": {"title": "Signal chain", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Signal_chain"},
    },
    {
        "id": "elimination", "heading": "Finding a fault",
        "fact": "Troubleshooting often works by elimination: guess what could be wrong, then run a test that rules some of it out, until one "
                "explanation is left.",
        "tie_in": "Every press is a test. After enough of them only one wiring is possible, and the last wire can be worked out without pressing it.",
        "source": {"title": "Troubleshooting", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Troubleshooting"},
    },
)

PLEDGE = (
    "No timer, no energy, no waiting and no clock: a robot sits on the bench as long as you like.",
    "Nothing is lost. A mended robot stays mended, a gift waits at the door until you let it in, and taking a robot apart again costs nothing.",
    "No randomness: every robot has been checked to have exactly one right wiring, and the same press always does the same thing.",
    "Hints are free and only come when you ask.",
    "No audio files and no sound unless you turn it on (the few soft chimes are made in your browser and are off by default). No ads inside the game, no purchases, and no leaderboards. Every state is also written in words, never colour alone.",
)

HOW = (
    "Press a command (a probe): watch what moves and read it in words. Probing is free and unlimited.",
    "Move the cables so every command does what the Wanted card says. Click or drag a cable and then a port, press the port's number, or use the lists under the patch bay.",
    "Some ports are broken: they swap sides, never fire or fire twice. The parts bin holds the exact cure for each, and the cure goes into the port.",
    "Run the Test Rig when you think it is right. All Right means fixed.",
    "Each mended robot joins the Friends shelf and comes back after your next repair with a gift.",
    "A few-probes tag means you needed no more presses than the wiring can be worked out with, ran the Test Rig successfully first time and asked for no hint beyond a nudge.",
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "facts": [dict(f) for f in FACTS], "inspiration": [],
            "pledge_heading": "What this game will never do", "pledge": list(PLEDGE), "how_heading": "How it works", "how": list(HOW)}
