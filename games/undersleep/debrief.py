"""The words for a finished day. Gentle and short; a margin note from the body clock, never a lecture."""

import curve
from blocks import BLOCKS, clock, lasting

NOTES = {
    1: ("A soft, slow sort of day. Those are allowed.", "Not every day needs a ribbon. This one had a blanket.",
        "The kettle did most of the work today, and did it well."),
    2: ("A good, ordinary day, which is the best kind.", "Things happened roughly when they wanted to. Lovely.",
        "The day fitted like a jumper that is only slightly too big."),
    3: ("Everything clicked. Somebody should frame this one.", "The body clock is humming to itself.",
        "A day with no sharp corners. Well made."),
}


def lines(name, report):
    out = []
    note = NOTES[report["stars"]]
    out.append(note[(report["day"] + report["score"]) % len(note)])
    if not report["slept"]:
        out.append("%s stayed up all night. Impressive. The pillow is a little hurt." % name)
    elif report["sleep"] < 390:
        out.append("A short night: %s of sleep. Tomorrow's battery starts a little lower." % lasting(report["sleep"]))
    else:
        out.append("%s of sleep, and the pillow has no complaints." % lasting(report["sleep"]))
    if "best" in report:
        kind, start, fit = report["best"]
        if fit >= 65 and kind == "sleep":
            out.append("Sleep at %s found the quiet part of the night." % clock(start))
        elif fit >= 65:
            out.append("%s at %s landed right on a bright patch of the day." % (BLOCKS[kind]["label"], clock(start)))
    if "worst" in report:
        kind, start, fit = report["worst"]
        if fit < 45 and kind == "sleep":
            out.append("Sleep at %s was trying to nod off while the clock was wide awake." % clock(start))
        elif fit < 45:
            out.append("%s at %s was swimming upstream. Another hour might suit it better." % (BLOCKS[kind]["label"], clock(start)))
    if report["rhythm"] > 0:
        out.append("The routine held, so tomorrow's peaks stand a bit taller.")
    elif report["rhythm"] < -6:
        out.append("Today wandered off the usual times. The clock noticed, kindly.")
    if abs(report["shift"]) >= 10:
        out.append("The body clock drifted %d minutes %s." % (abs(report["shift"]), "later" if report["shift"] > 0 else "earlier"))
    if report["rough"]:
        out.append("A rough one: the work paid half. There is a blanket fort with your name on it.")
    if report["multiplier"] > 1.0:
        out.append("Steady rhythm bonus: x%.2f." % report["multiplier"])
    return out


def clock_words(shift):
    """Where the body clock currently sits, in words."""
    wake = curve.wrap(curve.REFERENCE_WAKE + shift)
    return "Your clock expects to wake around %s." % clock(wake)
