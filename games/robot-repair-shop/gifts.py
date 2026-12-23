"""The gift each repaired robot brings when it comes back. Gifts are keepsakes (something for the shelf or a note) and a few tools; never a
currency. Keyed by robot id, in the shop's order."""

TOOLS = {
    "chalk": "Chalk Notes",
    "stethoscope": "Stethoscope",
    "twin": "Twin Probe",
}
TOOL_TEXT = {
    "chalk": "A stick of chalk for the bench: your probes are now kept as notes under each patch bay, port by port.",
    "stethoscope": "Listen at one port to hear which movement it drives, once per robot, without pressing anything.",
    "twin": "Press two commands at once and see both movements (not which made which). It still counts as one probe.",
}
KINDS = ("tool", "shelf", "note")


def _shelf(name, text):
    return {"kind": "shelf", "name": name, "text": text, "tool": ""}


def _note(name, text):
    return {"kind": "note", "name": name, "text": text, "tool": ""}


def _tool(tool):
    return {"kind": "tool", "name": TOOLS[tool], "text": TOOL_TEXT[tool], "tool": tool}


GIFTS = {
    "pip": _shelf("Teacup with a chip", "Pip washed it first. Twice."),
    "button": _tool("chalk"),
    "moth": _shelf("Jar of dead bulbs", "Moth could not throw them away, and now neither can you."),
    "tansy": _shelf("Tomato seedling", "Tansy says it likes being talked to, and will not say by whom."),
    "crumb": _tool("stethoscope"),
    "wick": _note("A note from the porch", "'You said good night back. Nobody had for a while.'"),
    "bramble": _shelf("Basket of blackberries", "Slightly crushed. The thought is intact."),
    "sprocket": _shelf("Pocket watch with one hand", "It is still right about the hour, give or take."),
    "juniper": _tool("twin"),
    "dumpling": _note("A recipe card", "'Stir until it stops being sad. Then add salt.'"),
    "nettle": _shelf("Very small flag", "Nettle guards the shelf with it. Do not mention the winking."),
    "thimble": _shelf("Spool of red thread", "For the next thing that needs holding together."),
    "marlow": _shelf("Brass compass", "Points north, mostly. Marlow checked with a salute."),
    "fennel": _note("A pressed leaf", "'Left side of the path, by the gate. I counted.'"),
    "copper": _shelf("Tiny lantern", "Lights exactly one corner of the workshop, evenly."),
    "pudding": _shelf("Knitted blanket square", "Pudding practised on a lot of squares to get this one."),
    "odette": _note("A dance card", "Every line says your name, written very carefully."),
    "rivet": _shelf("Welder's thimble", "It belonged to the person who taught Rivet. It is staying with you."),
    "hazel": _note("A bookmark", "'Page 212. It was worth finishing.'"),
    "smudge": _shelf("Bottle of blue ink", "The label says BLUE. The ink says otherwise."),
    "kettle": _shelf("Whistle from a kettle lid", "It plays one note, and Kettle is very proud of it."),
    "lumen": _shelf("Glass lens", "A spare eye. Lumen says it has seen enough with it."),
    "barnaby": _note("A luggage tag", "'No one came for it. You can have it, and I will carry other things.'"),
    "sorrel": _note("A forecast", "'Fair, with a chance of company.'"),
}


def gift_for(robot_id):
    return GIFTS[robot_id]


def tool_robot(tool):
    return next(rid for rid, g in GIFTS.items() if g["tool"] == tool)
